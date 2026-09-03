from core.registry import register
import numpy as np
from scipy.signal import butter as sp_butter
from scipy.signal import upfirdn, lfilter, firwin
from typing import Sequence
import channelConfig as channelConfig
import copy


@register("Ride Characteristics w/ RMS")
def rideCharacteristicRms(appState,
                       latColumnIdx: int = channelConfig.latitude,
                       longColumnIdx: int = channelConfig.longitude,
                       recordFrequency: int = 1200,
                       resampleFactor: float or int = 3,
                       lowerBand = 0.4,
                       upperBand = 10,
                       rmsWindow = 100
                       ) -> None:
    """Measured in vehicle body in vertical(Z) and horizontal(Y) direction
    """

    for dtaIdx in range(len(appState.dataRaw)):

        data = appState.dataRaw[dtaIdx]

        print("Resampling start!")

        # Need to fill nan's
        gpsUpFreq = interpolate_nans(data)

        # Resample
        dataResampled = matlab_resample(gpsUpFreq, 1, resampleFactor)

        # Subtract mean values from vibrations
        dataResampled[:,channelConfig.signals] = (dataResampled[:,channelConfig.signals] - np.mean(dataResampled[:,channelConfig.signals],  axis=0)) * 9.81

        # Insert time header
        appState.dataHeaders[dtaIdx].insert(0, 'Time [s]')

        print("Bandpass filtering start!")
        # Prepare filter
        [Bp04, Ap10] = butter(2,
                              Wn=[lowerBand, upperBand],
                              btype="bandpass",
                              fs=recordFrequency,
                              output='ba')
        # Filter data - only vibes!
        dataFiltered = lfilter(Bp04, Ap10, dataResampled, axis=0)
        # Replace filtered data in original matrix
        dataResampled[:,channelConfig.signals] = copy.deepcopy(dataFiltered[:,channelConfig.signals])
        # Remove first and last 100 rows due to filter mess
        dataResampled = np.delete(dataResampled, slice(0, 100, 1), axis=0)
        dataResampled = np.delete(dataResampled, slice(len(dataResampled[:,0])-100, len(dataResampled[:,0]), 1), axis=0)

        print("Moving average start!")
        # Add column with distance
        timeIncrement = dataResampled[1][0] -dataResampled[0][0]
        new_col = compute_distance(dataResampled[:, latColumnIdx:longColumnIdx+1], timeIncrement)
        new_col = np.reshape(new_col, [-1, 1])
        appState.dataHeaders[dtaIdx].append('Distance [m]')
        # Insert it as last column
        dataResampled = np.hstack((dataResampled, new_col))

        # Moving average along distance
        columns = len(dataResampled[0]) -1
        signal_cols = list(channelConfig.signals)
        dataResampledRMS = sliding_rms_by_distance(dataResampled, columns, signal_cols, rmsWindow)

        # Add processed data into program controller
        appState.dataPostPro.append(dataResampledRMS)
        appState.postProLogicUsed.append("RideCharacteristicRMS")

        print(f"\n✅ Przeprocesowano dane.\n")


@register("Ride Characteristics MAX")
def rideCharacteristicMAX(appState,
                       latColumnIdx: int = channelConfig.latitude,
                       longColumnIdx: int = channelConfig.longitude,
                       recordFrequency: int = 1200,
                       resampleFactor: float or int = 3,
                       lowerBand = 0.4,
                       upperBand = 10,
                       ) -> None:
    """Measured in vehicle body in vertical(Z) and horizontal(Y) direction
    """

    for dtaIdx in range(len(appState.dataRaw)):

        data = appState.dataRaw[dtaIdx]

        print("Resampling start!")
        # Need to fill nan's
        gpsUpFreq = interpolate_nans(data)
        # Resample
        dataResampled = matlab_resample(gpsUpFreq, 1, resampleFactor)
        # Subtract mean values from vibrations
        dataResampled[:,channelConfig.signals] = (dataResampled[:,channelConfig.signals] - np.mean(dataResampled[:,channelConfig.signals],  axis=0)) * 9.81
        # Insert time header
        appState.dataHeaders[dtaIdx].insert(0, 'Time [s]')

        print("Bandpass filtering start!")
        # Prepare filter
        [Bp04, Ap10] = butter(2,
                              Wn=[lowerBand, upperBand],
                              btype="bandpass",
                              fs=recordFrequency,
                              output='ba')
        # Filter data - only vibes!
        dataFiltered = lfilter(Bp04, Ap10, dataResampled, axis=0)
        # Replace filtered data in original matrix
        dataResampled[:,channelConfig.signals] = dataFiltered[:,channelConfig.signals]
        # Remove first and last 100 rows due to filter mess
        dataResampled = np.delete(dataResampled, slice(0, 100, 1), axis=0)
        dataResampled = np.delete(dataResampled, slice(len(dataResampled[:,0])-100, len(dataResampled[:,0]), 1), axis=0)

        # Add column with distance
        timeIncrement = dataResampled[1][0] -dataResampled[0][0]
        new_col = compute_distance(dataResampled[:, latColumnIdx:longColumnIdx+1], timeIncrement)
        new_col = np.reshape(new_col, [-1, 1])
        appState.dataHeaders[dtaIdx].append('Distance [m]')
        # Insert it as last column
        dataResampled = np.hstack((dataResampled, new_col))

        # Add processed data into program controller
        appState.dataPostPro.append(dataResampled)
        appState.postProLogicUsed.append("RideCharacteristicMAX")

        print(f"\n✅ Przeprocesowano dane.\n")


@register("Running Safety Boogie")
def runningSafetyBoogie(appState,
                  latColumnIdx: int = channelConfig.latitude,
                  longColumnIdx: int = channelConfig.longitude,
                  recordFrequency: int = 1200,
                  resampleFactor: float or int = 3,
                  lowPass: float or int  = 10,
                  ) -> None:
    """Proceed data postprocessing to evaluate Running Safety(focus on Y_boogie_wheelset)
    """
    for dtaIdx in range(len(appState.dataRaw)):

        data = appState.dataRaw[dtaIdx]

        print("Resampling start!")
        # Need to fill nan's
        gpsUpFreq = interpolate_nans(data)
        # Resample
        dataResampled = matlab_resample(gpsUpFreq, 1, resampleFactor)
        # Subtract mean values from vibrations
        dataResampled[:,channelConfig.signals] = (dataResampled[:,channelConfig.signals] - np.mean(dataResampled[:,channelConfig.signals], axis=0)) * 9.81
        # Insert time header
        appState.dataHeaders[dtaIdx].insert(0, 'Time [s]')

        print("Lowpass filtering start!")
        # Prepare filter
        [Bp04, Ap10] = butter(2,
                              Wn =lowPass,
                              btype="lowpass",
                              fs=recordFrequency,
                              output='ba')
        # Filter data - only vibes!
        dataFiltered = lfilter(Bp04, Ap10, dataResampled, axis=0)
        # Replace filtered data in original matrix
        dataResampled[:,channelConfig.signals] = dataFiltered[:,channelConfig.signals]
        # Remove first and last 100 rows due to filter mess
        dataResampled = np.delete(dataResampled, slice(0, 100, 1), axis=0)
        dataResampled = np.delete(dataResampled, slice(len(dataResampled[:,0])-100, len(dataResampled[:,0]), 1), axis=0)

        # Add column with distance
        timeIncrement = dataResampled[1][0] -dataResampled[0][0]
        new_col = compute_distance(dataResampled[:, latColumnIdx:longColumnIdx+1], timeIncrement)
        new_col = np.reshape(new_col, [-1, 1])
        appState.dataHeaders[dtaIdx].append('Distance [m]')
        # Insert it as last column
        dataResampled = np.hstack((dataResampled, new_col))

        # Add processed data into program controller
        appState.dataPostPro.append(dataResampled)
        appState.postProLogicUsed.append("RunningSafetyBoogie")

        print(f"\n✅ Przeprocesowano dane.\n")



@register("Running Safety Body")
def runningSafetyBody(appState,
                  latColumnIdx: int = channelConfig.latitude,
                  longColumnIdx: int = channelConfig.longitude,
                  recordFrequency: int = 1200,
                  resampleFactor: float or int = 3,
                  lowPass: float or int  = 6,
                  lowerBand=0.4,
                  upperBand=4,
                  ) -> None:
    """Proceed data postprocessing to evaluate Running Safety(focus on Y_boogie_wheelset)
    """
    for dtaIdx in range(len(appState.dataRaw)):

        data = appState.dataRaw[dtaIdx]

        print("Resampling start!")
        # Need to fill nan's
        gpsUpFreq = interpolate_nans(data)
        # Resample
        dataResampled = matlab_resample(gpsUpFreq, 1, resampleFactor)
        # Subtract mean values from vibrations
        dataResampled[:,channelConfig.signals] = (dataResampled[:,channelConfig.signals] - np.mean(dataResampled[:,channelConfig.signals], axis=0)) * 9.81
        # Insert time header
        appState.dataHeaders[dtaIdx].insert(0, 'Time [s]')

        print("Lowpass filtering start for Y!")
        # Prepare filter
        [Bp04, Ap10] = butter(2,
                              Wn =lowPass,
                              btype="lowpass",
                              fs=recordFrequency,
                              output='ba')
        # Filter data - only vibes!
        dataFiltered = lfilter(Bp04, Ap10, dataResampled, axis=0)
        # Replace filtered data in original matrix
        dataResampled[:,channelConfig.signals] = dataFiltered[:,channelConfig.signals]

        print("Bandpass filtering start for Z!")
        # Prepare filter
        [Bp04, Ap10] = butter(2,
                              Wn=[lowerBand, upperBand],
                              btype="bandpass",
                              fs=recordFrequency,
                              output='ba')
        # Filter data - only vibes!
        dataFiltered = lfilter(Bp04, Ap10, dataResampled, axis=0)
        # Replace filtered data in original matrix
        dataResampled[:,channelConfig.signals] = dataFiltered[:,channelConfig.signals]

        # Remove first and last 100 rows due to filter mess
        dataResampled = np.delete(dataResampled, slice(0, 100, 1), axis=0)
        dataResampled = np.delete(dataResampled, slice(len(dataResampled[:,0])-100, len(dataResampled[:,0]), 1), axis=0)

        # Add column with distance
        timeIncrement = dataResampled[1][0] -dataResampled[0][0]
        new_col = compute_distance(dataResampled[:, latColumnIdx:longColumnIdx+1], timeIncrement)
        new_col = np.reshape(new_col, [-1, 1])
        appState.dataHeaders[dtaIdx].append('Distance [m]')
        # Insert it as last column
        dataResampled = np.hstack((dataResampled, new_col))

        # Add processed data into program controller
        appState.dataPostPro.append(dataResampled)
        appState.postProLogicUsed.append("RunningSafetyBody")

        print(f"\n✅ Przeprocesowano dane.\n")



def matlab_resample(matrix, resample_rate, orig_sample_rate):
    """
    Resample a signal by a rational factor (p/q) to match MATLAB's `resample` function.

    Parameters:
        matrix (array-like): Input signal.
        p (int): Upsampling factor.
        q (int): Downsampling factor.

    Returns:
        array-like: Resampled signal.
    """
    import numpy as np
    from scipy.signal import resample_poly
    from math import gcd

    factor_gcd = gcd(resample_rate, orig_sample_rate)
    p = resample_rate // factor_gcd
    q = orig_sample_rate // factor_gcd

    resampled_cols = []
    # Resamplujemy każdą kolumnę poza czasem osobno
    for i in range(1, matrix.shape[1]):
        y = resample_poly(matrix[:,i], p, q, window=('kaiser', 5.0))
        # resample_poly(gpsUpFreq[:, 15], 1, 3, window=('kaiser', 5.0), padtype='line')
        output_length = int(np.ceil(len(matrix[:,i]) * p / q))
        y = y[:output_length]
        resampled_cols.append(y)

    # Resample czasu liniowo
    t_new = np.linspace(matrix[0,0], matrix[-1,0], len(resampled_cols[0]))

    # Połącz w jedną macierz
    resampled_matrix = np.column_stack([t_new] + resampled_cols)
    return resampled_matrix


def butter(N, Wn, btype='low', analog=False, output='ba', fs=None):
    """
    Design a Butterworth filter, compatible with MATLAB/Octave butter().

    Parameters
    ----------
    N : int
        Order of the filter.
    Wn : float or list of float
        Critical frequency or frequencies.
        - If fs is None: normalized from 0 to 1, where 1 is the Nyquist frequency (half of sampling rate).
        - If fs is given: frequencies are in Hz and normalized internally.
    btype : {'low', 'high', 'bandpass', 'bandstop'}, optional
        Type of filter. Default is 'low'.
    analog : bool, optional
        If True, return an analog filter. Default is False.
    output : {'ba', 'zpk', 'sos'}, optional
        Type of output: transfer function ('ba'), zero-pole-gain ('zpk'), or second-order sections ('sos').
    fs : float, optional
        Sampling frequency of the digital system.

    Returns
    -------
    b, a : ndarray
        Numerator (b) and denominator (a) polynomials of the IIR filter
        if output='ba'. Other formats depend on `output`.
    """
    return sp_butter(N, Wn, btype=btype, analog=analog, output=output, fs=fs)


def compute_sliding_rms_from_gps(
        signal,
        distanceColumnNo: int,
        window_m: float = 25.0,
        min_samples: int = 2,
        ) -> np.array:
    """
    Evaluates moving average based on GPS.

    """
    n = len(signal[:,0])
    results = []
    j = 0
    rms = np.empty_like(signal)

    for i in range(n):
        while j < n and signal[j][distanceColumnNo] - signal[i][distanceColumnNo] <= window_m:
            j += 1

        count = j - i
        if count >= min_samples:
            rms[i:j, channelConfig.signals] = np.sqrt(np.mean(signal[i:j, channelConfig.signals] ** 2))
            #results.append(rms)

    #results.append(rms)

    return rms


def rmsByDist(signal: np.array,
              distanceColumnNo: int,
              rmsDistance: float,
              min_samples: int = 2
              ) -> np.array:

    dist = signal[:, distanceColumnNo]
    rmsData = np.empty_like(signal)
    X = signal[:, channelConfig.signals]  # (n, n_channels)
    n, n_ch = X.shape
    X2 = X ** 2

    lowerIdx = 0
    upperIdx = 0

    for i in range(1, len(signal[:,0])):

        runDistance = dist[i] -dist[lowerIdx]

    return rmsData


def haversine(lat1, lon1, lat2, lon2) -> float:
    """Odległość między dwoma punktami GPS w metrach

    """
    R = 6371000.0  # Earth Radius [meters]

    phi1 = np.radians(lat1)
    phi2 = np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlambda = np.radians(lon2 - lon1)

    a = (
            np.sin(dphi / 2) ** 2
            + np.cos(phi1) * np.cos(phi2) * np.sin(dlambda / 2) ** 2
    )

    return 2 * R * np.atan2(np.sqrt(a), np.sqrt(1 - a))


def compute_distance(
        points,
        timeIncrement: float,
        min_displacement: float = 3.0,  # [m]
        min_speed: float = 0.3  # [m/s]
        ) -> np.array:
    """
    Liczy dystans z trajektorii GPS, odporny na wolny ruch i szum.

    Zasada:
    - ignoruje mikroruchy (szum GPS)
    - akceptuje ruch dopiero po realnym przemieszczeniu
    """
    path = []
    # time distance lat long
    path.append(0)

    # points = list(points)
    if len(points) < 2:
        return 0.0

    total_distance = 0.0
    anchor = points[0]

    totaTime = 0
    for current in points[1:]:

        lat1, lon1 = anchor
        lat2, lon2 = current
        totaTime += timeIncrement

        d = haversine(lat1, lon1, lat2, lon2)
        speed = d / timeIncrement

        # odrzucenie szumu GPS
        if d < min_displacement:
            path.append(total_distance)
            continue

        # odrzucenie pozornego ruchu
        if speed < min_speed:
            path.append(total_distance)
            continue

        total_distance += d
        anchor = current  # nowy punkt odniesienia
        path.append(total_distance)

    path = np.array(path)

    return path


def interpolate_nans(arr: np.array) -> np.array:
    """
    Interpoluje liniowo wszystkie NaN w macierzy 2D wzdłuż kolumn (czas w kolumnie 0).
    """

    arr = arr.copy()  # żeby nie nadpisywać oryginału
    n_rows, n_cols = arr.shape

    for col in range(n_cols):
        col_data = arr[:, col]
        nan_mask = np.isnan(col_data)

        if nan_mask.any():
            # Indeksy znanych wartości
            known_idx = np.where(~nan_mask)[0]
            known_vals = col_data[known_idx]

            # Indeksy braków
            missing_idx = np.where(nan_mask)[0]

            # Interpolacja liniowa
            arr[missing_idx, col] = np.interp(missing_idx, known_idx, known_vals)

    return arr


def sliding_rms_by_distance(
    data: np.ndarray,
    distance_col: int,
    signal_cols: Sequence[int],
    window_m: float,
    min_samples: int = 2,
    ):
    """
    Oblicza sliding RMS po dystansie dla wybranych kolumn sygnałów.

    Parametry
    ----------
    data : np.ndarray
        Macierz danych (N x M), kolumny = sygnały, wiersze = próbki.
    distance_col : int
        Indeks kolumny zawierającej dystans narastający.
    signal_cols : Sequence[int]
        Indeksy kolumn, dla których liczony jest RMS.
    window_m : float
        Szerokość okna RMS w metrach.
    min_samples : int
        Minimalna liczba próbek w oknie.

    Zwraca
    -------
    rms : np.ndarray
        Macierz (N x len(signal_cols)) z RMS.
        Wiersz i odpowiada początkowi okna.
    """

    dist = data[:, distance_col]
    X = copy.deepcopy(data[:, signal_cols])

    n, n_ch = X.shape

    # --- kwadraty sygnałów ---
    X2 = X ** 2

    # --- wyznaczenie końców okien (two-pointer, O(n)) ---
    j_idx = np.empty(n, dtype=np.int64)
    j = 0

    for i in range(n):
        while j < n and dist[j] - dist[i] <= window_m:
            j += 1
        j_idx[i] = j

    # --- sumy skumulowane ---
    cumsum = np.cumsum(X2, axis=0)

    # --- wynik ---
    rms = np.full((n, n_ch), np.nan, dtype=X.dtype)

    for i in range(n):
        j = j_idx[i]
        count = j - i

        if count >= min_samples:
            if i == 0:
                s = cumsum[j - 1]
            else:
                s = cumsum[j - 1] - cumsum[i - 1]

            rms[i] = np.sqrt(s / count)

    rms[i] = rms[i-1]
    data[:, signal_cols] = rms

    return data