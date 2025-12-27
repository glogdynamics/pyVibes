COMMANDS = []
COMMANDS_BY_NAME = {}

def register(name):
    """
    Dekorator rejestrujący funkcję jako komendę CLI.
    Wczytuje docstring jako help.
    """
    def decorator(func):
        index = len(COMMANDS) + 1
        help_text = func.__doc__.strip() if func.__doc__ else "Brak opisu"
        entry = {
            "index": index,
            "name": name,
            "func": func,
            "help": help_text
        }
        COMMANDS.append(entry)
        COMMANDS_BY_NAME[name] = entry
        return func
    return decorator