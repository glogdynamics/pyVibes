"""Array-only processing. Defaults and filter order preserve the legacy pipeline.

recordFrequency remains the frequency passed to filter design, as in the old
implementation. Changing its interpretation is a separate numerical change.
"""
import numpy as np
import channelConfig
from scipy.signal import butter, lfilter
from .genericProcessing import matlab_resample, interpolate_nans, sliding_rms_by_distance


def _process(data, distance, recordFrequency, resampleFactor, filters, rmsWindow=None, signalColumn=None, scale=9.81):
    data = np.asarray(data, dtype=float)
    if data.ndim != 2 or len(data) < 2:
        raise ValueError('Expected a measurement matrix with time in column zero.')
    if resampleFactor < 1 or int(resampleFactor) != resampleFactor:
        raise ValueError('Resample factor must be a positive integer.')
    factor = int(resampleFactor)
    if int(np.ceil(len(data) / factor)) < 202:
        raise ValueError('Too few samples after resampling and trimming 100 samples at each end.')
    columns = list(channelConfig.signals) if signalColumn is None else [signalColumn]
    if not columns or any(c < 0 or c >= data.shape[1] for c in columns):
        raise ValueError('Channel configuration does not match the measurement columns.')
    distance = np.asarray(distance, dtype=float)
    if distance.shape != (len(data),) or not np.isfinite(distance).all() or np.any(np.diff(distance) < 0):
        raise ValueError('Distance must have one finite, nondecreasing value per sample.')
    if not np.isfinite(data[:, 0]).all() or np.any(np.diff(data[:, 0]) <= 0):
        raise ValueError('Time must increase.')
    needed = sorted(set([0] + columns))
    prepared = data.copy()
    prepared[:, needed] = interpolate_nans(data[:, needed])
    result = matlab_resample(prepared, 1, factor)
    result[:, columns] = (result[:, columns] - np.mean(result[:, columns], axis=0)) * scale
    for kind, cutoff in filters:
        b, a = butter(2, cutoff, btype=kind, fs=recordFrequency)
        result[:, columns] = lfilter(b, a, result[:, columns], axis=0)
    result = result[100:-100].copy()
    time_increment = result[1, 0] - result[0, 0]
    if time_increment <= 0:
        raise ValueError('Time must increase.')
    distance = np.interp(result[:, 0], data[:, 0], distance)
    result = np.column_stack((result, distance))
    if rmsWindow is not None:
        if rmsWindow <= 0:
            raise ValueError('RMS distance window must be positive.')
        result = sliding_rms_by_distance(result, -1, columns, rmsWindow)
    return result


def rideCharacteristicRms(data, distance,
                          recordFrequency=1200, resampleFactor=3, lowerBand=0.4, upperBand=10, rmsWindow=100, signalColumn=None, scale=9.81):
    return _process(data, distance, recordFrequency, resampleFactor,
                    [('bandpass', [lowerBand, upperBand])], rmsWindow, signalColumn, scale)


def rideCharacteristicMAX(data, distance,
                          recordFrequency=1200, resampleFactor=3, lowerBand=0.4, upperBand=10, signalColumn=None, scale=9.81):
    return _process(data, distance, recordFrequency, resampleFactor,
                    [('bandpass', [lowerBand, upperBand])], signalColumn=signalColumn, scale=scale)


def runningSafetyBoogie(data, distance,
                        recordFrequency=1200, resampleFactor=3, lowPass=10, signalColumn=None, scale=9.81):
    return _process(data, distance, recordFrequency, resampleFactor,
                    [('lowpass', lowPass)], signalColumn=signalColumn, scale=scale)


def runningSafetyBody(data, distance,
                      recordFrequency=1200, resampleFactor=3, lowPass=6, lowerBand=0.4, upperBand=4, signalColumn=None, scale=9.81):
    # Preserve the legacy cascade on configured signal columns.
    return _process(data, distance, recordFrequency, resampleFactor,
                    [('lowpass', lowPass), ('bandpass', [lowerBand, upperBand])], signalColumn=signalColumn, scale=scale)


def runningSafetyBodyY(data, distance,
                       recordFrequency=1200, resampleFactor=3, lowPass=6, signalColumn=None, scale=9.81):
    """Vehicle body lateral acceleration: low-pass filter only."""
    return _process(data, distance, recordFrequency, resampleFactor,
                    [('lowpass', lowPass)], signalColumn=signalColumn, scale=scale)


def runningSafetyBodyZ(data, distance,
                       recordFrequency=1200, resampleFactor=3, lowerBand=0.4, upperBand=4,
                       signalColumn=None, scale=9.81):
    """Vehicle body vertical acceleration: band-pass filter only."""
    return _process(data, distance, recordFrequency, resampleFactor,
                    [('bandpass', [lowerBand, upperBand])], signalColumn=signalColumn, scale=scale)
