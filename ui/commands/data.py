from core.registry import register
import os

@register("add_dir")
def add_directory(state, path=None):
    """
    Add path with *.MAT data

    """
    if path is None:
        path = input("Podaj katalog z danymi: ").strip()

    # check if path exsist
    if not os.path.isdir(path):
        print(f"❌ Katalog nie istnieje: {path}")
        return

    # Check if path exsist in controller
    if path in state.dataSegmentsDir:
        print(f"ℹ️ Katalog już dodany: {path}")

    else:

        appended = False
        for fname in os.listdir(path):

            if fname.endswith('.mat'):
                fullName = os.path.join(path, fname)
                state.dataSegmentsDir.append(fullName)
                appended = True
                break

        if appended:
            print(f"✅ Dodano katalog: {fullName}")

        else:
            print(f"Brak pliku mat/ katalog nie istnieje: {path}")
            return


@register("list_dir")
def list_directories(state):
    """
    List all stored directories

    """

    print("Listing directories...")
    for directory in state.dataSegmentsDir:
        print(directory)


@register("remove_dirs")
def remove_directories(state):
    """
    Remove all stored directories

    """

    state.dataSegmentsDir = []
    print("All dirs removed")