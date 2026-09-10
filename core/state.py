"""Application state and orchestration; no user-interface dependencies."""
from pathlib import Path
import numpy as np
from dataInOut import csvParser, directory, ldsfProcessing
from .arrays import stack_result


class AppState:
    def __init__(self):
        self.projectDir = ''
        self.dataSegmentsDir = []
        self.dataRaw = []
        self.dataHeaders = []
        self.dataSources = []
        self.dataPostPro = []
        self.postProHeaders = []
        self.postProSources = []
        self.postProLogicUsed = []
        self.uiSettings = {'map': {}, 'export': {'frequency': None, 'decimals': 9}}

    def chooseDir(self, path):
        self.projectDir = str(directory.chooseDir(path))
        return self.projectDir

    def _project(self):
        if not self.projectDir:
            raise ValueError('Choose a project directory first.')
        return directory.chooseDir(self.projectDir)

    def saveSession(self, path=None):
        return directory.saveSession(self, path or self._project() / 'session.npz')

    def loadSession(self, path=None):
        restored = directory.loadSession(path or (Path(self.projectDir) if self.projectDir else Path.cwd()) / 'session.npz')
        self.__dict__.update(restored.__dict__)

    def showData(self):
        return [dict(source=s, shape=self.measurementData(i)[0].shape,
                     headers=list(self.measurementData(i)[1]))
                for i, s in enumerate(self.dataSources)]

    def _math_index(self, measurement):
        source = self.dataSources[measurement]
        return next((i for i, pair in enumerate(zip(self.postProSources, self.postProLogicUsed))
                     if pair == (source, 'MathChannels')), None)

    def measurementData(self, measurement):
        if not 0 <= measurement < len(self.dataRaw):
            raise ValueError('Invalid measurement index.')
        index = self._math_index(measurement)
        if index is None:
            return self.dataRaw[measurement], self.dataHeaders[measurement]
        return self.dataPostPro[index], self.postProHeaders[index]

    @staticmethod
    def _distance(data, headers):
        if 'Distance [m]' not in headers:
            raise ValueError('No distance channel. Load LDSF with Calculate distance enabled before processing.')
        return data[:, headers.index('Distance [m]')]

    def addMathChannels(self, function, signalColumn, channelName=None, **parameters):
        """Apply one operation to every measurement, committing only on success."""
        import copy
        if not self.dataRaw:
            raise ValueError('Load measurement data first.')
        _, first_headers = self.measurementData(0)
        if not 0 < signalColumn < len(first_headers):
            raise ValueError('Choose a signal column other than time.')
        source_name = first_headers[signalColumn]
        columns, used_names = [], set()
        for index, source in enumerate(self.dataSources):
            data, headers = self.measurementData(index)
            if headers.count(source_name) != 1:
                raise ValueError(f'Input channel {source_name!r} is missing or ambiguous in {source}.')
            self._distance(data, headers)
            columns.append(headers.index(source_name))
            used_names.update(headers)
        name = channelName.strip() if channelName is not None else f'{source_name} | {function.__name__}'
        if not name:
            raise ValueError('Channel name cannot be empty.')
        if channelName is None and parameters.get('scale', 9.81) == 9.81:
            name = name.replace('[g]', '[m/s^2]')
        base, suffix = name, 2
        while name in used_names:
            name = f'{base} ({suffix})'
            suffix += 1
        staged = copy.copy(self)
        fields = ('dataPostPro', 'postProHeaders', 'postProSources', 'postProLogicUsed')
        for field in fields:
            setattr(staged, field, list(getattr(self, field)))
        for index, column in enumerate(columns):
            try:
                staged.addMathChannel(index, function, column, channelName=name, **parameters)
            except Exception as error:
                raise ValueError(f'Processing failed in {self.dataSources[index]}: {error}') from error
        for field in fields:
            setattr(self, field, getattr(staged, field))
        return name

    def addMathChannel(self, measurement, function, signalColumn, channelName=None, **parameters):
        data, headers = self.measurementData(measurement)
        if not 0 < signalColumn < data.shape[1]:
            raise ValueError('Choose a signal column other than time (column 0).')
        distance = self._distance(data, headers)
        from Processing import enProcessing
        builtins = (enProcessing.rideCharacteristicRms, enProcessing.rideCharacteristicMAX,
                    enProcessing.runningSafetyBoogie, enProcessing.runningSafetyBody,
                    enProcessing.runningSafetyBodyY, enProcessing.runningSafetyBodyZ)
        # Built-in operations only need time, the selected signal and distance.
        # Keep the full-matrix contract for user-provided processing functions.
        result_column = signalColumn
        if function in builtins:
            result = function(data[:, [0, signalColumn]], distance=distance, signalColumn=1, **parameters)
            result_column = 1
        else:
            result = function(data, distance=distance, signalColumn=signalColumn, **parameters)
        # Resampling/trimming changes the result's time axis. Align only its valid
        # interval; outside it the new channel has NaNs, not invented edge values.
        values = np.interp(data[:, 0], result[:, 0], result[:, result_column], left=np.nan, right=np.nan)
        name = f'{headers[signalColumn]} | {function.__name__}'
        scale = parameters.get('scale', 9.81)
        if scale == 9.81:
            name = name.replace('[g]', '[m/s^2]')
        if channelName is not None:
            name = channelName.strip()
            if not name:
                raise ValueError('Channel name cannot be empty.')
        base = name
        suffix = 2
        while name in headers:
            name = f'{base} ({suffix})'
            suffix += 1
        index = self._math_index(measurement)
        if index is None:
            if headers[-1] == 'Distance [m]':
                combined = stack_result((data[:, :-1], values, data[:, -1]))
                new_headers = list(headers[:-1]) + [name, headers[-1]]
            else:
                distance = np.interp(data[:, 0], result[:, 0], result[:, -1])
                combined = stack_result((data, values, distance))
                new_headers = list(headers) + [name, 'Distance [m]']
            self.dataPostPro.append(combined)
            self.postProHeaders.append(new_headers)
            self.postProSources.append(self.dataSources[measurement])
            self.postProLogicUsed.append('MathChannels')
        else:
            # Keep distance last for map export; existing signal indices stay fixed.
            self.dataPostPro[index] = stack_result((data[:, :-1], values, data[:, -1]))
            self.postProHeaders[index] = list(headers[:-1]) + [name, headers[-1]]
        return name

    def ldsf2csv(self):
        return ldsfProcessing.ldsf2csv(self._project())

    def loadLDSF(self, path, calculateDistance=True, resolveGps=None):
        from Processing.distance import findGpsColumns, addDistance
        path = Path(path).expanduser().resolve()
        if path.is_dir():
            files = ldsfProcessing.findLDSF(path)
            if not files:
                raise ValueError(f'No LDSF files found in directory: {path} (folders starting with tst are excluded).')
        elif path.is_file() and path.suffix.lower() == '.ldsf':
            files = [path]
        elif not path.exists():
            raise FileNotFoundError(f'File or directory does not exist: {path}')
        else:
            raise ValueError(f'Choose an LDSF file or a directory containing LDSF files: {path}')
        measurements = [(file, *ldsfProcessing.loadLDSF(file))
                        for file in files if str(file) not in self.dataSources]
        if calculateDistance:
            prepared = []
            for file, data, headers in measurements:
                latitude, longitude = findGpsColumns(headers)
                if latitude is None or longitude is None:
                    if resolveGps is None:
                        raise ValueError(f'Cannot identify latitude/longitude in {file.name}. Provide resolveGps or disable calculateDistance.')
                    latitude, longitude = resolveGps(file, headers, latitude, longitude)
                data, headers = addDistance(data, headers, latitude, longitude)
                prepared.append((file, data, headers))
            measurements = prepared
        self._add_measurements(measurements)
        self.projectDir = str(path if path.is_dir() else path.parent)
        return f'Loaded {len(measurements)} LDSF file(s); already loaded: {len(files) - len(measurements)}.'

    def mergeFiles(self, paths=None, output=None):
        project = self._project()
        output = Path(output) if output else project / 'MergedRawData.csv'
        paths = paths if paths is not None else csvParser.findCSV(project, exclude=output)
        return csvParser.mergeFiles(paths, output)

    def _add_measurements(self, measurements):
        for source, data, headers in measurements:
            if str(source) not in self.dataSources:
                self.dataSources.append(str(source))
                self.dataRaw.append(data)
                self.dataHeaders.append(list(headers))

    def loadCSV(self, paths=None):
        paths = paths if paths is not None else csvParser.findCSV(self._project())
        measurements = [(str(path), *csvParser.loadCSV(path)) for path in paths]
        if not measurements:
            raise ValueError('No CSV files found.')
        self._add_measurements(measurements)
        return len(measurements)

    def add_directory(self, path):
        files = sorted(directory.chooseDir(path).glob('*.mat'))
        if not files:
            raise ValueError('No MAT files found in this directory.')
        for file in files:
            if str(file) not in self.dataSegmentsDir:
                self.dataSegmentsDir.append(str(file))
        return list(self.dataSegmentsDir)

    def list_directories(self):
        return list(self.dataSegmentsDir)

    def remove_directories(self):
        self.dataSegmentsDir.clear()

    def loadSignals(self):
        from dataInOut.matParser import loadSignals
        if not self.dataSegmentsDir:
            raise ValueError('Add a MAT directory first.')
        self._add_measurements([(path, *loadSignals(path)) for path in self.dataSegmentsDir])

    def _process(self, name, function, **parameters):
        import channelConfig
        if not self.dataRaw:
            raise ValueError('Load measurement data first.')
        results = [np.delete(function(data, distance=self._distance(data, headers), **parameters),
                             headers.index('Distance [m]'), axis=1)
                   for data, headers in zip(self.dataRaw, self.dataHeaders)]
        for source, headers, result in zip(self.dataSources, self.dataHeaders, results):
            result_headers = [h.replace('[g]', '[m/s^2]') if i in channelConfig.signals else h
                              for i, h in enumerate(headers) if h != 'Distance [m]'] + ['Distance [m]']
            key = next((i for i, pair in enumerate(zip(self.postProSources, self.postProLogicUsed))
                        if pair == (source, name)), None)
            if key is None:
                self.postProSources.append(source)
                self.postProLogicUsed.append(name)
                self.postProHeaders.append(result_headers)
                self.dataPostPro.append(result)
            else:
                self.dataPostPro[key] = result
                self.postProHeaders[key] = result_headers
        return len(results)

    def rideCharacteristicRms(self, **parameters):
        from Processing.enProcessing import rideCharacteristicRms
        return self._process('RideCharacteristicRMS', rideCharacteristicRms, **parameters)

    def rideCharacteristicMAX(self, **parameters):
        from Processing.enProcessing import rideCharacteristicMAX
        return self._process('RideCharacteristicMAX', rideCharacteristicMAX, **parameters)

    def runningSafetyBoogie(self, **parameters):
        from Processing.enProcessing import runningSafetyBoogie
        return self._process('RunningSafetyBoogie', runningSafetyBoogie, **parameters)

    def runningSafetyBody(self, **parameters):
        from Processing.enProcessing import runningSafetyBody
        return self._process('RunningSafetyBody', runningSafetyBody, **parameters)

    def runningSafetyBodyY(self, **parameters):
        from Processing.enProcessing import runningSafetyBodyY
        return self._process('RunningSafetyBodyY', runningSafetyBodyY, **parameters)

    def runningSafetyBodyZ(self, **parameters):
        from Processing.enProcessing import runningSafetyBodyZ
        return self._process('RunningSafetyBodyZ', runningSafetyBodyZ, **parameters)

    def _datasets(self, processed):
        if processed:
            rows = list(zip(self.postProSources, self.dataPostPro, self.postProHeaders, self.postProLogicUsed))
        else:
            rows = [(s, d, h, 'RawData') for s, d, h in zip(self.dataSources, self.dataRaw, self.dataHeaders)]
        if not rows:
            raise ValueError('No data available for this operation.')
        return rows

    def exportSignals(self, processed=True, frequency=None, decimals=None):
        outputs = []
        for source, data, headers, method in self._datasets(processed):
            source = Path(source)
            target = source.with_name(f'{source.stem}_{method}.csv')
            outputs.append(csvParser.exporter(data, headers, target.parent, target.name, frequency=frequency, decimals=decimals))
        return outputs

    def exportOriginalSignals(self, **options):
        return self.exportSignals(processed=False, **options)

    def exportCombined(self, output=None, frequency=None, decimals=None):
        measurements = [(source, *self.measurementData(i)) for i, source in enumerate(self.dataSources)]
        return csvParser.exportCombined(measurements, output or self._project() / 'Combined.csv', frequency=frequency, decimals=decimals)

    def exportSignals2mapper(self, processed=True, **parameters):
        from dataInOut.maps import export_measurements
        return export_measurements(self._datasets(processed), processed=processed, **parameters)

    def exportOriginalSignals2mapper(self, **parameters):
        return self.exportSignals2mapper(processed=False, **parameters)
