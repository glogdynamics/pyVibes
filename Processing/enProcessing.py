import numpy as np
import genericProcessing
from scipy.signal import lfilter, butter


def rideCharacteristicRms(dataSeries: np.array,
                          dataDistance: np.array,
                          appState,
                       latColumnIdx: int = channelConfig.latitude,
                       longColumnIdx: int = channelConfig.longitude,
                       recordFrequency: int = 1200,
                       resampleFactor: float or int = 3,
                       lowerBand = 0.4,
                       upperBand = 10,
                       rmsWindow = 100
                       ) -> np.array:
    """Measured in vehicle body in vertical(Z) and horizontal(Y) direction
    """


    print("Resampling start!")
    # Resample
    dataResampled = genericProcessing.matlab_resample(dataSeries, 1, resampleFactor)

    # Subtract mean values from vibrations
    dataResampled = dataResampled - np.mean(dataResampled,  axis=0)

    print("Bandpass filtering start!")
    # Prepare filter
    [Bp04, Ap10] = butter(2,
                          Wn=[lowerBand, upperBand],
                          btype="bandpass",
                          fs=recordFrequency,
                          output='ba')
    # Filter data - only vibes!
    dataFiltered = lfilter(Bp04, Ap10, dataResampled, axis=0)

    # Remove first and last 100 rows due to filter mess
    dataResampled = np.delete(dataResampled, slice(0, 100, 1), axis=0)
    dataResampled = np.delete(dataResampled, slice(len(dataResampled[:,0])-100, len(dataResampled[:,0]), 1), axis=0)

    print("Moving average start!")
    # Moving average along distance
    columns = len(dataResampled[0]) -1
    dataProcessed = genericProcessing.sliding_rms_by_distance(dataResampled, columns, signal_cols, rmsWindow)

    print(f"\n✅ Przeprocesowano dane.\n")

    return dataProcessed