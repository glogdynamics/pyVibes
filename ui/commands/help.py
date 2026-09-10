def show_help(state=None):
    from core.state import AppState
    from ui.menu import createMenu
    for key, menu in createMenu(state if state is not None else AppState()).items():
        print(f"{key}. {menu['name']}")
        for number, (name, _) in menu['options'].items():
            print(f'  {number}. {name}')
