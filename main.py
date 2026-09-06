from ui.terminal import run_terminal
from ui.menu import createMenu
from core.state import AppState



def main():

    app = AppState()
    menu = createMenu(app)
    run_terminal(menu)


if __name__ == "__main__":
    main()