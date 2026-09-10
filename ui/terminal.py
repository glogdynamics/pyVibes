# from ui.menu import menuConfig
# import menu

def run_submenu(menuConfig):
    while True:
        print(f"\n=== {menuConfig['name']} ===")

        for key, (name, function) in menuConfig["options"].items():
            print(f"{key}. {name}")

        print("0. Back")

        choice = input("> ").strip()

        if choice == "0":
            return

        option = menuConfig["options"].get(choice)

        if option is None:
            print("Invalid option.")
            continue

        name, function = option
        try:
            result = function()
            if result is not None:
                print(result)
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
        except Exception as error:
            print(f"Error: {error}")


def _run_terminal(menuConfig):
    while True:
        print("\n=== MAIN MENU ===")

        for key, menu in menuConfig.items():
            print(f"{key}. {menu['name']}")

        print("0. Exit")

        choice = input("> ").strip()

        if choice == "0":
            return

        menu = menuConfig.get(choice)

        if menu is None:
            print("Invalid option.")
            continue

        run_submenu(menu)


def run_terminal(menuConfig):
    try:
        _run_terminal(menuConfig)
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye.")
