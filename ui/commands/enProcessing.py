from core.registry import register
import numpy as np
from scipy.signal import butter as sp_butter
from scipy.signal import upfirdn, lfilter, firwin


@register("ride characteristics")
def rideCharacteristic(data, distance: list, recordFrequency=4000, resampleFactor=10, lowerBand=0.4, upperBand=10,
                       rmsWindow=100) -> list[float, float]:
    """Measured in vehicle body in vertical(Z) and horizontal(Y) direction

    """

    print("Resampling start!")

    dataResampled = matlab_resample(data, 1, resampleFactor)
    dataResampled = (dataResampled - np.mean(dataResampled)) * 9.81

    print("Filter definition")
    [Bp04, Ap10] = butter(2, [lowerBand, upperBand], btype="bandpass", fs=recordFrequency, output='ba')
    dataFiltered = lfilter(Bp04, Ap10, dataResampled)

    # Add column with distance
    # Need to upsample GPS
    dataFiltered = interpolate_nans(dataFiltered)
    # nowa kolumna
    new_col = compute_distance(dataFiltered[:, distance[0]:distance[1]])

    # wstawienie jako ostatnia kolumna
    B = np.column_stack([dataResampled, new_col])

    print("Moving averaging")
    #dataResampledRMS = compute_sliding_rms_from_gps(distance, dataFiltered, window_m=rmsWindow)

    return dataFiltered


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

#
# def compute_sliding_rms_from_gps(
#         time_dist: List[Tuple[float, float, float, float]],
#         signal: List[float],
#         window_m: float = 25.0,
#         min_samples: int = 2,
# ):
#     """
#     time_dist : [(t, dist, lat, long)]    dystans narastający z czasem
#     signal    : [value]        sygnał bez czasu (równomiernie próbkowany)
#
#     Zwraca:
#     -------
#     [(distance, rms)]
#     """
#
#     # --- 1. dane GPS ---
#     t_gps, d_gps, lat_gps, long_gps = zip(*time_dist)
#     t_start, t_end = t_gps[0], t_gps[-1]
#
#     # --- 2. sztuczny czas dla sygnału ---
#     n_sig = len(signal)
#     t_signal = np.linspace(t_start, t_end, n_sig)
#
#     # --- 3. interpolacja dystansu do czasu sygnału ---
#     dist_interp = np.interp(t_signal, t_gps, d_gps)
#     lat_interp = np.interp(t_signal, t_gps, lat_gps)
#     long_interp = np.interp(t_signal, t_gps, long_gps)
#
#     # --- 4. pełzający RMS co próbkę ---
#     distances = dist_interp
#     values = np.array(signal)
#
#     n = len(values)
#     results = []
#     j = 0
#
#     for i in range(n):
#         while j < n and distances[j] - distances[i] <= window_m:
#             j += 1
#
#         count = j - i
#         if count >= min_samples:
#             rms = math.sqrt(np.mean(values[i:j] ** 2))
#             results.append((distances[i], lat_interp[i], long_interp[i], rms))
#
#     return results


# GPS processing
def haversine(lat1, lon1, lat2, lon2) -> float:
    """Odległość między dwoma punktami GPS w metrach."""
    R = 6371000.0  # promień Ziemi [m]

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
        ) -> list:
    """
    Liczy dystans z trajektorii GPS, odporny na wolny ruch i szum.

    Zasada:
    - ignoruje mikroruchy (szum GPS)
    - akceptuje ruch dopiero po realnym przemieszczeniu
    """
    path = []
    # time distance lat long
    path.append([0, 0, points[0][0], points[0][1]])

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
            continue

        # odrzucenie pozornego ruchu
        if speed < min_speed:
            continue

        total_distance += d
        anchor = current  # nowy punkt odniesienia
        path.append([totaTime, total_distance, lat2, lon2])

    return path


def interpolate_nans(matrix):
    """
    Interpoluje liniowo wszystkie NaN w macierzy 2D wzdłuż kolumn (czas w kolumnie 0).
    """
    t = matrix[:,0]  # zakładamy, że kolumna 0 = czas
    res = matrix.copy()

    for i in range(1, matrix.shape[1]):  # pomijamy czas
        col = res[:,i]
        nans = np.isnan(col)
        if np.any(nans):
            valid = ~nans
            res[nans, i] = np.interp(t[nans], t[valid], col[valid])

    return res