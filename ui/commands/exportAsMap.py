from dataInOut.maps import prepareMap, reduce_by_distance_max, exportAsHtmlMap


def exportSignals2mapper(state, **parameters):
    return state.exportSignals2mapper(**parameters)


def exportOriginalSignals2mapper(state, **parameters):
    return state.exportOriginalSignals2mapper(**parameters)
