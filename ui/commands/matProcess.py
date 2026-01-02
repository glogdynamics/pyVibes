import numpy as np
from scipy.io import loadmat

from core.registry import register


@register("getSignals")
def loadSignals(state):

        for file in state.dataSegmentsDir:

            # Load mat file
            data = loadmat(file)


            # Wczytanie wszystkich sygnałów
            signals = []
            for key in data.keys():
                if not key.startswith('__'):
                    signals.append(extract_signal(data[key]))

            # Sprawdzenie spójności domeny czasowej
            all_starts = [float(sig['time'][0]) for sig in signals]
            all_increments = [float(sig['increment']) for sig in signals]

            if len(set(all_starts)) == 1 and len(set(all_increments)) == 1:
                print("Wszystkie sygnały mają spójną domenę czasową.")
            else:
                print("Uwaga: sygnały mają różne starty lub kroki czasowe.")
                print("Starty:", all_starts)
                print("Inkrementy:", all_increments)

            # Wspólna oś czasu: od najmniejszego startu do największego końca
            min_time = min(sig['time'][0] for sig in signals)
            max_time = max(sig['time'][-1] for sig in signals)
            min_increment = min(sig['increment'] for sig in signals)

            common_time = np.arange(min_time, max_time + min_increment, min_increment)

            # Tworzymy macierz: kolumna 0 = czas, kolejne kolumny = sygnały
            all_data = np.full((len(common_time), len(signals) + 1), np.nan)
            all_data[:, 0] = common_time

            # Wypełniamy kolumny sygnałów
            for idx, sig in enumerate(signals):
                time_indices = ((sig['time'] - min_time) / min_increment).round().astype(int)
                all_data[time_indices, idx + 1] = sig['values']

            # Wyciągamy string z numpy.ndarray
            signal_names = [str(sig['name'].item()) if isinstance(sig['name'], np.ndarray) else str(sig['name']) for sig in
                            signals]

            # Słownik do łatwego dostępu po nazwach sygnałów
            name_to_col = {name: i + 1 for i, name in enumerate(signal_names)}

            state.dataRaw.append(all_data)
            state.dataHeaders.append(signal_names)
            print("New signal stored")


def unpack_mat_struct(mat_struct):
    """Rekurencyjnie rozpakowuje struktury MATLAB-a do słowników Pythona"""
    if isinstance(mat_struct, np.ndarray) and mat_struct.dtype.names:
        return {name: unpack_mat_struct(mat_struct[name][0,0]) for name in mat_struct.dtype.names}
    else:
        return mat_struct

def extract_signal(signal_struct):
    """Zamienia sygnał MATLAB-a na strukturę {'name', 'time', 'values', 'increment'}"""
    signal = unpack_mat_struct(signal_struct)
    name = signal['function_record']['name']

    x_vals_struct = signal['x_values']
    start = float(x_vals_struct['start_value'].item())
    increment = float(x_vals_struct['increment'].item())
    n_values = int(x_vals_struct['number_of_values'].item())
    x_values = start + increment * np.arange(n_values)

    y_values = np.array(signal['y_values']['values']).flatten()
    return {'name': name, 'time': x_values, 'values': y_values, 'increment': increment}

def load_mat_signals(filename):
    """Wczytuje plik .mat i zwraca listę sygnałów"""
    data = loadmat(filename)
    signals = []
    for key in data.keys():
        if not key.startswith('__'):
            signals.append(extract_signal(data[key]))
    return signals


def build_common_matrix(signals):
    """Tworzy wspólną macierz [czas, sygnał1, sygnał2,...] z NaN dla braków"""
    # wspólna oś czasu

    min_time = min(sig['time'][0] for sig in signals)
    max_time = max(sig['time'][-1] for sig in signals)
    min_increment = min(sig['increment'] for sig in signals)
    common_time = np.arange(min_time, max_time + min_increment, min_increment)

    # macierz danych
    all_data = np.full((len(common_time), len(signals) + 1), np.nan)
    all_data[:,0] = common_time

    # wypełnianie sygnałów
    for idx, sig in enumerate(signals):
        time_indices = ((sig['time'] - min_time) / min_increment).round().astype(int)
        all_data[time_indices, idx+1] = sig['values']

    # słownik do łatwego dostępu po nazwach
    signal_names = [str(sig['name'].item()) if isinstance(sig['name'], np.ndarray) else str(sig['name']) for sig in signals]
    name_to_col = {name: i+1 for i, name in enumerate(signal_names)}

    return all_data, name_to_col, signal_names

def plot_signal(all_data, name_to_col, signal_name, xlabel="Czas", ylabel="Wartość", title=None):
    """Rysuje pojedynczy sygnał po nazwie"""
    if signal_name not in name_to_col:
        raise ValueError(f"Brak sygnału o nazwie {signal_name}")
    plt.plot(all_data[:,0], all_data[:, name_to_col[signal_name]], label=signal_name)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    if title is None:
        title = signal_name
    plt.title(title)
    plt.legend()
    plt.show()

def plot_signals(all_data, name_to_col, signal_list, xlabel="Czas", ylabel="Wartość", title=None):
    """Rysuje kilka sygnałów w jednym wykresie"""
    plt.figure()
    for name in signal_list:
        if name not in name_to_col:
            raise ValueError(f"Brak sygnału o nazwie {name}")
        plt.plot(all_data[:,0], all_data[:, name_to_col[name]], label=name)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    if title is not None:
        plt.title(title)
    plt.legend()
    plt.show()

def interpolate_signal(all_data, signal_col):
    """Interpoluje NaN w kolumnie sygnału liniowo"""
    signal = all_data[:, signal_col].copy()
    time = all_data[:,0]
    nan_mask = np.isnan(signal)
    signal[nan_mask] = np.interp(time[nan_mask], time[~nan_mask], signal[~nan_mask])
    return signal


if __name__ == "__main__":

    # Wczytanie pliku .mat
    data = loadmat('D:\\SmartScience\\Projekty\\KolejeWielkopolskie_Leszno\\Dane\\Julian_Tramwaje\\Leszno_Ostrow\\01_StartDepo\\StartDepo1.mat')

    # Wczytanie wszystkich sygnałów
    signals = []
    for key in data.keys():
        if not key.startswith('__'):
            signals.append(extract_signal(data[key]))

    # Sprawdzenie spójności domeny czasowej
    all_starts = [float(sig['time'][0]) for sig in signals]
    all_increments = [float(sig['increment']) for sig in signals]

    if len(set(all_starts)) == 1 and len(set(all_increments)) == 1:
        print("Wszystkie sygnały mają spójną domenę czasową.")
    else:
        print("Uwaga: sygnały mają różne starty lub kroki czasowe.")
        print("Starty:", all_starts)
        print("Inkrementy:", all_increments)

    # Wspólna oś czasu: od najmniejszego startu do największego końca
    min_time = min(sig['time'][0] for sig in signals)
    max_time = max(sig['time'][-1] for sig in signals)
    min_increment = min(sig['increment'] for sig in signals)

    common_time = np.arange(min_time, max_time + min_increment, min_increment)

    # Tworzymy macierz: kolumna 0 = czas, kolejne kolumny = sygnały
    all_data = np.full((len(common_time), len(signals) + 1), np.nan)
    all_data[:, 0] = common_time

    # Wypełniamy kolumny sygnałów
    for idx, sig in enumerate(signals):
        time_indices = ((sig['time'] - min_time) / min_increment).round().astype(int)
        all_data[time_indices, idx + 1] = sig['values']

    # Wyciągamy string z numpy.ndarray
    signal_names = [str(sig['name'].item()) if isinstance(sig['name'], np.ndarray) else str(sig['name']) for sig in
                    signals]

    # Słownik do łatwego dostępu po nazwach sygnałów
    name_to_col = {name: i + 1 for i, name in enumerate(signal_names)}


    # Przykład: dostęp do sygnału GPS
    vibe = all_data[:, 21]
    time = all_data[:, 0]

    # print(f"Pierwsze 10 próbek sygnału GPS:")
    # print(np.column_stack((time_data[:10], gps_data[:10])))
    # import matplotlib.pyplot as plt
    #
    # plt.plot(time, vibe)
    # plt.show()

    from enProcessing import rideCharacteristic

    aa = rideCharacteristic(all_data, [1,2])

    print("done")