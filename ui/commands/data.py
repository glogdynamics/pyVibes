from ui.actions import TerminalActions


def add_directory(state, path=None):
    if path is None:
        return TerminalActions(state).add_directory()
    return state.add_directory(path)


def list_directories(state):
    return TerminalActions(state).list_directories()


def remove_directories(state):
    return state.remove_directories()
