"""Compatibility adapters for former processing commands."""
from Processing.genericProcessing import (
    matlab_resample, compute_distance, haversine, interpolate_nans, sliding_rms_by_distance,
)
from scipy.signal import butter


def rideCharacteristicRms(appState, **parameters):
    return appState.rideCharacteristicRms(**parameters)


def rideCharacteristicMAX(appState, **parameters):
    return appState.rideCharacteristicMAX(**parameters)


def runningSafetyBoogie(appState, **parameters):
    return appState.runningSafetyBoogie(**parameters)


def runningSafetyBody(appState, **parameters):
    return appState.runningSafetyBody(**parameters)


def runningSafetyBodyY(appState, **parameters):
    return appState.runningSafetyBodyY(**parameters)


def runningSafetyBodyZ(appState, **parameters):
    return appState.runningSafetyBodyZ(**parameters)


def compute_sliding_rms_from_gps(signal, distanceColumnNo, window_m=25.0, min_samples=2):
    import channelConfig
    return sliding_rms_by_distance(signal, distanceColumnNo, list(channelConfig.signals), window_m, min_samples)


def rmsByDist(signal, distanceColumnNo, rmsDistance, min_samples=2):
    return compute_sliding_rms_from_gps(signal, distanceColumnNo, rmsDistance, min_samples)
