from dataclasses import dataclass
from core.registry import register


#@register("Map Plot Settings")
def mapSettings(appState) -> None:

    print("Current map settings are:")
    for index, attribute in enumerate(dir(MapController)):
        if not attribute.startswith("__"):
            print(f"{index} - {attribute}")

    print("Type option number to edit or skip to continue.")

    userInput = input()

    if userInput == "":
        return

    if userInput.isnumeric():
        try:
            userInput = int(userInput)
        except ValueError:
            print("Please enter a number.")

        print(f"You are editing {dir(MapController)[userInput]}")
        print("Set new value")
        newValue = input()
        setattr(MapController, dir(MapController)[userInput], newValue)
        print("New value stored.\n")


@dataclass
class MapController:

    contourMinValue: float or int = None
    contourMaxValue: float or int = None
    numberOfContours: int  = 9
    legend: str = "Poziom wibracji [m/s2]"