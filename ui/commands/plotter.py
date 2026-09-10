import matplotlib.pyplot as plt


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
