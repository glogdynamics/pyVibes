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

    # Adding dirs into state controller
    if path in state.dataSegmentsDir:
        print(f"ℹ️ Katalog już dodany: {path}")
    else:
        state.dataSegmentsDir.append(path)
        print(f"✅ Dodano katalog: {path}")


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


@register("check_mats")
def check_mats(state):
    """
    Check if mat files exist

    """

    print("Checking mats...")
    for mat in state.dataSegmentsDir:

        matExist = os.path.exists(mat)

        if matExist:
            print("Ok")
            return True
        else:
            print(f"<UNK> Mat: {mat}")
            return False