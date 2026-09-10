"""Project paths and portable, pickle-free session persistence."""
import json
from pathlib import Path
import numpy as np
import os
import tempfile


def chooseDir(path):
    path = Path(path).expanduser().resolve()
    if not path.is_dir():
        raise ValueError(f'Directory does not exist: {path}')
    return path


def saveSession(state, path):
    metadata = {k: v for k, v in vars(state).items() if k not in ('dataRaw', 'dataPostPro')}
    metadata.update(version=2, rawCount=len(state.dataRaw), processedCount=len(state.dataPostPro))
    arrays = {f'raw_{i}': d for i, d in enumerate(state.dataRaw)}
    layouts = []
    for i, data in enumerate(state.dataPostPro):
        source = state.postProSources[i]
        raw_index = state.dataSources.index(source) if source in state.dataSources else None
        layout = []
        for column, header in enumerate(state.postProHeaders[i]):
            reference = None
            if raw_index is not None:
                raw = state.dataRaw[raw_index]
                names = state.dataHeaders[raw_index]
                if len(raw) == len(data) and raw.dtype == data.dtype and names.count(header) == 1:
                    candidate = names.index(header)
                    # Compare in blocks: no full-size comparison mask or extra matrix.
                    if all(np.array_equal(data[start:start+65536, column],
                                          raw[start:start+65536, candidate], equal_nan=True)
                           for start in range(0, len(data), 65536)):
                        reference = [raw_index, candidate]
            if reference is not None:
                layout.append({'raw': reference})
            else:
                key = f'processed_{i}_column_{column}'
                arrays[key] = data[:, column]
                layout.append({'array': key})
        layouts.append(layout)
    metadata['processedLayouts'] = layouts
    path = Path(path).expanduser().resolve()
    if not path.suffix:
        path = path.with_suffix('.npz')
    if any(path == Path(source).resolve() for source in state.dataSources):
        raise ValueError('Session path must not overwrite a measurement source.')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.npz', delete=False) as stream:
            temporary = Path(stream.name)
            np.savez_compressed(stream, metadata=json.dumps(metadata), **arrays)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return path


def loadSession(path):
    from core.state import AppState
    restored = AppState()
    with np.load(path, allow_pickle=False) as archive:
        metadata = json.loads(str(archive['metadata']))
        version = metadata.pop('version')
        if version not in (1, 2):
            raise ValueError('Unsupported session version.')
        restored.dataRaw = [archive[f'raw_{i}'] for i in range(metadata.pop('rawCount'))]
        count = metadata.pop('processedCount')
        if version == 1:
            restored.dataPostPro = [archive[f'processed_{i}'] for i in range(count)]
        else:
            from core.arrays import stack_result
            layouts = metadata.pop('processedLayouts')
            if len(layouts) != count:
                raise ValueError('Inconsistent session layouts.')
            for layout in layouts:
                columns = []
                for item in layout:
                    if 'raw' in item:
                        raw_index, column = item['raw']
                        columns.append(restored.dataRaw[raw_index][:, column])
                    else:
                        columns.append(archive[item['array']])
                restored.dataPostPro.append(stack_result(columns))
        for key in ('projectDir', 'dataSegmentsDir', 'dataHeaders', 'dataSources',
                    'postProHeaders', 'postProSources', 'postProLogicUsed'):
            setattr(restored, key, metadata[key])
        settings = metadata.get('uiSettings', restored.uiSettings)
        if not isinstance(settings, dict) or not isinstance(settings.get('map'), dict) or not isinstance(settings.get('export'), dict):
            raise ValueError('Invalid session settings.')
        restored.uiSettings = settings
    for data, headers, sources in ((restored.dataRaw, restored.dataHeaders, restored.dataSources),
                                   (restored.dataPostPro, restored.postProHeaders, restored.postProSources)):
        if len(data) != len(headers) or len(data) != len(sources):
            raise ValueError('Inconsistent session metadata.')
        if any(d.ndim != 2 or d.shape[1] != len(h) for d, h in zip(data, headers)):
            raise ValueError('Inconsistent session columns.')
    if len(restored.dataPostPro) != len(restored.postProLogicUsed):
        raise ValueError('Inconsistent processing metadata.')
    return restored
