"""Read LDSF directly through Simcenter's .NET library; no intermediate files."""
import os
from pathlib import Path
import sys
import re

import numpy as np

SIMCENTER_BIN = Path(r'C:\Program Files\Simcenter\Data Tools 2406 (64-Bit)\bin')
_dll_directory = None


def findLDSF(root):
    """Walk folders in natural numeric order, pruning entire tst subtrees."""
    root = Path(root)
    if root.name.casefold().startswith('tst'):
        return []

    def order(name):
        parts = tuple((1, int(part)) if part.isdigit() else (0, part.casefold())
                      for part in re.split(r'(\d+)', name))
        return parts, name.casefold(), name

    files = []
    def on_error(error):
        raise error

    for folder, directories, names in os.walk(root, onerror=on_error):
        directories[:] = sorted((name for name in directories if not name.casefold().startswith('tst')), key=order)
        files.extend(Path(folder) / name for name in sorted(names, key=order)
                     if Path(name).suffix.casefold() == '.ldsf')
    return files


def _sdk():
    global _dll_directory
    library = SIMCENTER_BIN / 'LDSFManaged_v1.dll'
    if not library.is_file():
        raise FileNotFoundError(f'Simcenter library missing: {library}')
    try:
        import clr
    except ImportError as error:
        raise RuntimeError(
            f'Cannot import pythonnet in {sys.executable}: {error}\n'
            'Start this project using run.cmd (its .venv environment), or install dependencies '
            f'for this interpreter in PowerShell: & "{sys.executable}" -m pip install pythonnet'
        ) from error
    if _dll_directory is None:
        _dll_directory = os.add_dll_directory(str(SIMCENTER_BIN))
        sys.path.append(str(SIMCENTER_BIN))
    clr.AddReference(str(library))
    from LDSFNET import FileReader
    from System import Array, Double, UInt64
    return FileReader, Array, Double, UInt64


def _values(channel, count, Array, Double, UInt64):
    result = np.empty(count, dtype=float)
    unit = channel.GetUnit()
    for start in range(0, count, 65536):
        size = min(65536, count - start)
        buffer = Array.CreateInstance(Double, size)
        read, _ = channel.GetValues(UInt64(start), unit, buffer)
        if read != size:
            raise ValueError(f'Incomplete LDSF channel: expected {size} values, got {read}.')
        result[start:start + size] = np.asarray(buffer)
    return result


def _times(channel, count, Array, Double, UInt64):
    if not channel.IsEquidistant():
        return _values(channel, count, Array, Double, UInt64)
    unit = channel.GetUnit()
    start = unit.ToUnit(channel.GetStart().ToDouble())
    increment = unit.ToUnit(channel.GetIncrement().ToDouble()) - unit.ToUnit(0.0)
    if increment <= 0:
        raise ValueError('LDSF time increment must be positive.')
    return start + np.arange(count) * increment


def _name(channel):
    return str(channel.GetPrimaryId() or channel.GetChannelName() or channel.GetUniqueChannelName())


def loadLDSF(path):
    """Return (matrix, headers): time, GNSS channels, then other channels.

    The fastest domain supplies the time axis. Slower domains are linearly
    interpolated, with endpoint values held outside their recorded range.
    Original channel units are preserved, including g for accelerometers.
    """
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    FileReader, Array, Double, UInt64 = _sdk()
    reader = FileReader(str(path), False)
    try:
        domains = []
        for domain in reader.GetDataDomains():
            channels = [c for c in domain.GetDataChannels() if c.IsNumeric() and c.GetNumberOfValues() > 0]
            if not channels:
                continue
            count = min(int(c.GetNumberOfValues()) for c in channels)
            time = _times(domain.GetXAxisReference(), count, Array, Double, UInt64)
            if len(time) < 2 or not np.all(np.isfinite(time)) or np.any(np.diff(time) <= 0):
                raise ValueError('LDSF requires a strictly increasing time axis with at least two samples.')
            domains.append((time, channels))
        if not domains:
            raise ValueError('LDSF file contains no numeric measurement channels.')
        reference, _ = min(domains, key=lambda d: np.median(np.diff(d[0])))
        entries = [(channel, time) for time, channels in domains for channel in channels]
        # GNSS first retains the layout used by existing MAT measurements.
        entries.sort(key=lambda entry: not _name(entry[0]).lower().startswith('gnss:'))
        data = np.empty((len(reference), len(entries) + 1), dtype=float)
        data[:, 0] = reference
        headers = ['Time [s]']
        for index, (channel, time) in enumerate(entries, 1):
            values = _values(channel, len(time), Array, Double, UInt64)
            if time is reference:
                data[:, index] = values
            else:
                data[:, index] = np.interp(reference, time, values)
            headers.append(f'{_name(channel)} [{channel.GetUnit().GetLabel()}]')
        return data, headers
    finally:
        reader.close()
        reader.Dispose()


def ldsf2csv(root):
    """Optional explicit export, using the same direct reader."""
    from .csvParser import exporter
    outputs = []
    for path in findLDSF(root):
        data, headers = loadLDSF(path)
        outputs.append(exporter(data, headers, path.parent, path.with_suffix('.csv').name))
    return outputs
