import numpy as np
import copy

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


def interpolateNans(dataSeries: np.array) -> np.array:
    """Function for array converting

    :param dataSeries:
    :return:
    """
    arrFilled = np.full_like(dataSeries, 0)
    nanMask = np.isnan(dataSeries)

    if nanMask.any():
        # Indeksy znanych wartości
        known_idx = np.where(~nanMask)[0]
        known_vals = dataSeries[known_idx]

        # Indeksy braków
        missing_idx = np.where(nanMask)[0]

        # Interpolacja liniowa
        arrFilled = np.interp(missing_idx, known_idx, known_vals)


    return arrFilled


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


def sliding_rms_by_distance(
                            data: np.ndarray,
                            distance: np.array,
                            window_m: float,
                            min_samples: int = 2,
                            ) -> np.array:
    """
    Oblicza sliding RMS po dystansie dla wybranych kolumn sygnałów.

    Parametry
    ----------
    data : np.ndarray
        Macierz danych (N x M), kolumny = sygnały, wiersze = próbki.
    distance : int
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
    X = copy.deepcopy(data)

    n, n_ch = X.shape

    # --- kwadraty sygnałów ---
    X2 = X ** 2

    # --- wyznaczenie końców okien (two-pointer, O(n)) ---
    j_idx = np.empty(n, dtype=np.int64)
    j = 0

    for i in range(n):
        while j < n and distance[j] - distance[i] <= window_m:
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

    return rms