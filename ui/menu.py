"""A small dictionary menu for the LDSF -> processing -> export workflow."""
from ui.actions import TerminalActions
from functools import partial
from Processing import enProcessing


def createMenu(app):
    ui = TerminalActions(app)
    return {
        '1': {'name': 'Data', 'options': {
            '1': ('Load LDSF', ui.loadLDSF),
            '2': ('Show data', ui.showData),
            '3': ('Plot signals', ui.plotData),
            '4': ('Save session', ui.saveSession),
            '5': ('Load session', ui.loadSession),
        }},
        '2': {'name': 'Processing', 'options': {
            '1': ('Ride Characteristics w/ RMS', partial(ui.addMathChannel, enProcessing.rideCharacteristicRms)),
            '2': ('Ride Characteristics MAX', partial(ui.addMathChannel, enProcessing.rideCharacteristicMAX)),
            '3': ('Running Safety Boogie', partial(ui.addMathChannel, enProcessing.runningSafetyBoogie)),
            '4': ('Running Safety Body Y (low-pass 6 Hz)', partial(ui.addMathChannel, enProcessing.runningSafetyBodyY)),
            '5': ('Running Safety Body Z (band-pass 0.4–4 Hz)', partial(ui.addMathChannel, enProcessing.runningSafetyBodyZ)),
        }},
        '3': {'name': 'Export', 'options': {
            '1': ('Export processed signals', ui.exportSignals),
            '2': ('Export original signals', partial(ui.exportSignals, processed=False)),
            '3': ('Export processed signals as map', ui.exportSignals2mapper),
            '4': ('Map settings', ui.mapSettings),
            '5': ('Export combined CSV (all measurements)', ui.exportCombined),
            '6': ('Export original signals as map', ui.exportOriginalSignals2mapper),
        }},
    }
