# Najpierw importujemy registry i state
from core.registry import COMMANDS, COMMANDS_BY_NAME
from core.state import AppState

# Następnie importujemy moduły z komend, żeby dekoratory się wykonały
import ui.commands

def show_commands():
    print("\nDostępne komendy:")
    for entry in COMMANDS:
        print(f"{entry['index']:2d}. {entry['name']:15s} - {entry['help']}")
    print()

def get_command(user_input):
    # użytkownik wpisuje numer lub nazwę
    if user_input.isdigit():
        idx = int(user_input)
        for entry in COMMANDS:
            if entry["index"] == idx:
                return entry["func"]
    else:
        entry = COMMANDS_BY_NAME.get(user_input)
        if entry:
            return entry["func"]
    return None


def run_cli():
    state = AppState()

    print("------------------------------")
    print("         Welcome in           ")
    print("Vibrational Data Postprocessor")
    print("Select option")
    print("------------------------------\n")

    while True:

        show_commands()

        try:
            raw = input("> ").strip()

        except (EOFError, KeyboardInterrupt):
            print("\n👋 Do zobaczenia")
            break

        if not raw:
            continue

        if raw in ("exit", "quit"):
            print("👋 Koniec")
            break

        if raw == "help":
            show_commands()
            continue

        parts = raw.split()
        command_name = parts[0]
        args = parts[1:]

        command = get_command(raw)

        if command is None:
            print(f"❌ Nieznana komenda: {command_name}")
            show_commands()
            continue

        try:
            command(state, *args)
        except TypeError as e:
            print(f"⚠️ Błąd argumentów: {e}")
        except Exception as e:
            print(f"🔥 Błąd wykonania: {e}")