from dataInOut.csvParser import exporter


def exportSignals(state):
    return state.exportSignals()


def exportOriginalSignals(state):
    return state.exportOriginalSignals()


def fmt_comma(x):
    return f'{x:.6f}'.replace('.', ',')
