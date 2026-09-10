"""CSV adapters for Simcenter and legacy decimal-comma exports."""
import csv
from pathlib import Path
import numpy as np
from .exportSampling import prepare, number


def findCSV(root, exclude=None):
    excluded = Path(exclude).resolve() if exclude else None
    return [p for p in sorted(Path(root).rglob('*.csv')) if p.resolve() != excluded]


def loadCSV(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        first = stream.readline().lstrip('# ').strip()
        delimiter = ';' if ';' in first else ','
        headers = next(csv.reader([first], delimiter=delimiter))
        rows = list(csv.reader(stream, delimiter=delimiter))
    rows = [r for r in rows if r and any(c.strip() for c in r)]
    if not rows:
        raise ValueError(f'No data rows in {path}.')
    data = np.asarray([[float(c.strip().replace(',', '.')) if c.strip() else np.nan for c in r] for r in rows])
    if len(headers) == data.shape[1] - 1:
        headers.insert(0, 'Time [s]')
    if len(headers) != data.shape[1]:
        raise ValueError(f'Header/column count mismatch in {path}.')
    return data, headers


def exporter(dataSet, headers, directory, name, colDelimiter=';', frequency=None, decimals=None):
    data = np.asarray(dataSet)
    if data.ndim != 2 or len(data) == 0 or data.shape[1] != len(headers):
        raise ValueError('Nonempty matrix and one header per column required.')
    target = Path(directory) / name
    data = prepare(data, headers, frequency)
    number(0, decimals)
    with target.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter=colDelimiter)
        writer.writerow(headers)
        for row in data:
            writer.writerow([number(v, decimals).replace('.', ',') if colDelimiter == ';'
                             else number(v, decimals) for v in row])
    return target


def mergeFiles(paths, output):
    measurements = [loadCSV(path) for path in paths]
    if not measurements:
        raise ValueError('No CSV files to merge.')
    headers = measurements[0][1]
    if any(h != headers for _, h in measurements):
        raise ValueError('CSV files must have identical columns in the same order.')
    output = Path(output)
    return exporter(np.vstack([d for d, _ in measurements]), headers, output.parent, output.name)


def exportCombined(measurements, output, frequency=None, decimals=None):
    """Stream measurements into one table, aligning channels by exact header."""
    number(0, decimals)
    measurements = [(source, prepare(data, names, frequency), names) for source, data, names in measurements]
    headers = []
    for source, data, names in measurements:
        if data.ndim != 2 or data.shape[1] != len(names):
            raise ValueError(f'Header/column count mismatch: {source}')
        if len(set(names)) != len(names) or any(not name.strip() for name in names):
            raise ValueError(f'Channel names must be nonempty and unique: {source}')
        for name in names:
            if name not in headers:
                headers.append(name)
    if not headers:
        raise ValueError('Load measurement data first.')
    if 'Distance [m]' in headers:
        for source, data, names in measurements:
            if not len(data):
                continue
            if 'Distance [m]' not in names:
                raise ValueError(f'Cannot continue cumulative distance: no distance channel in {source}.')
            distance = data[:, names.index('Distance [m]')]
            if not np.isfinite(distance).all() or np.any(np.diff(distance) < 0):
                raise ValueError(f'Distance must be finite and nondecreasing in {source}.')
    source_header = 'Source file'
    while source_header in headers:
        source_header += ' (metadata)'
    output = Path(output)
    if any(output.resolve() == Path(source).resolve() for source, _, _ in measurements):
        raise ValueError('Output must not overwrite a measurement source.')
    with output.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, delimiter=';')
        writer.writerow(headers + [source_header])
        last_distance = None
        for source, data, names in measurements:
            positions = {name: i for i, name in enumerate(names)}
            columns = [positions.get(name) for name in headers]
            distance_column = positions.get('Distance [m]')
            offset = 0.0
            if len(data) and distance_column is not None and last_distance is not None:
                offset = last_distance - data[0, distance_column]
            for row in data:
                writer.writerow([number(row[i] + offset if i == distance_column else row[i], decimals).replace('.', ',') if i is not None else ''
                                 for i in columns] + [str(source)])
            if len(data) and distance_column is not None:
                last_distance = data[-1, distance_column] + offset
    return output
