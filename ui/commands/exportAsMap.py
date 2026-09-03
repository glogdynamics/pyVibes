from core.registry import register
import branca.colormap as cm
from pathlib import Path
import folium
import numpy as np
from ui.commands import mapController


@register("exportSignals2mapper")
def exportSignals2mapper(state,
                         distanceOnMap = 100,
                         columnIdx2plot = 15,
                         columnIdxLatitude = 1,
                         columnIdxLongitude = 2,
                         distanceColumnIdx: int = -1,
                         appender = False
                         ) -> None:
    """Export data(reduced) as colormap on the map in html format

    """
    print(f"Current distance discretization: {distanceOnMap}")
    print("Press e to edit value or enter to continue")

    userInput = input()
    if userInput == "e":
        print("Please set up new distance discretization")
        distanceOnMap = float(input())


    print(f"Current column for plotting is: {columnIdx2plot}")
    print("Press e to edit value or enter to continue")

    userInput = input()
    if userInput == "e":
        print("Please set up new column index")
        columnIdx2plot = int(input())

    mapTitle = "Poziom Wibracji"
    print(f"Current legend name is: {mapTitle}")
    print("Press e to edit value or enter to continue")

    userInput = input()
    if userInput == "e":
        print("Please set up new plot title name")
        mapTitle = input()


    maxContourVal = None
    print(f"Current max legend contour value is: {maxContourVal}")
    print("Press e to edit value or enter to continue")

    userInput = input()
    if userInput == "e":
        print("Please set up max contour value")
        maxContourVal = float(input())


    print(f"Do You want to plot all dirs in one map?")
    print("(Y/N)")

    userInput = input()
    if userInput == "Y":
        appender = True

    elif userInput == "N":
        appender = False


    dataCumulative = np.empty((0, len(state.dataPostPro[0][0])))

    # LOOP on data
    for idx in range(len(state.dataPostPro)):

        fullName2save = Path(state.dataSegmentsDir[idx]).parent
        fullName2save = fullName2save / f"dataMap_{mapTitle}.html"

        dataReduced = reduce_by_distance_max(data=state.dataPostPro[idx],
                                             distanceColumnIdx=distanceColumnIdx,
                                             windowLength=distanceOnMap)

        # Save all into one file
        if appender == True:

            timeOffset = np.max(dataCumulative[:,0], initial=0)
            distanceOffset = np.max(dataCumulative[:,-1], initial=0)
            lastRow = len(dataCumulative[:,0])

            # Time and distance cumulation
            dataCumulative = np.append(dataCumulative,
                                        dataReduced,
                                        axis=0)

            dataCumulative[lastRow:, 0] = np.add(dataCumulative[lastRow:, 0], timeOffset)
            dataCumulative[lastRow:, -1] = np.add(dataCumulative[lastRow:, -1], distanceOffset)

            dataReduced = dataCumulative

        mapObject = prepareMap(data = dataReduced,
                               columnIdx2plot = columnIdx2plot,
                               columnIdxLatitude = columnIdxLatitude,
                               columnIdxLongitude = columnIdxLongitude,
                               mapTitle = mapTitle,
                               maxContourVal = maxContourVal)

        exportAsHtmlMap(mapObject, fullName2save)

        dataName = Path(state.dataSegmentsDir[idx]).parent / "dataMap.csv"
        header = ";".join(state.dataHeaders[0])
        np.savetxt(str(dataName),
                   dataReduced,
                   delimiter = ';',
                   header = header)


@register("exportOriginalSignals2mapper")
def exportOriginalSignals2mapper(state,
                         distanceOnMap = 100,
                         columnIdx2plot = 15,
                         columnIdxLatitude = 1,
                         columnIdxLongitude = 2,
                         distanceColumnIdx: int = -1,
                         appender = False
                         ) -> None:
    """Export data(reduced) as colormap on the map in html format

    """
    print(f"Current distance discretization: {distanceOnMap}")
    print("Press e to edit value or enter to continue")

    userInput = input()
    if userInput == "e":
        print("Please set up new distance discretization")
        distanceOnMap = input()


    print(f"Current column for plotting is: {columnIdx2plot}")
    print("Press e to edit value or enter to continue")

    userInput = input()
    if userInput == "e":
        print("Please set up new column index")
        columnIdx2plot = int(input())

    mapTitle = "Poziom Wibracji"
    print(f"Current legend name is: {mapTitle}")
    print("Press e to edit value or enter to continue")

    userInput = input()
    if userInput == "e":
        print("Please set up new plot title name")
        mapTitle = input()


    maxContourVal = None
    print(f"Current max legend contour value is: {maxContourVal}")
    print("Press e to edit value or enter to continue")

    userInput = input()
    if userInput == "e":
        print("Please set up max contour value")
        maxContourVal = float(input())


    print(f"Do You want to plot all dirs in one map?")
    print("(Y/N)")

    userInput = input()
    if userInput == "Y":
        appender = True

    elif userInput == "N":
        appender = False


    dataCumulative = np.empty((0, len(state.dataRaw[0][0])))

    # LOOP on data
    for idx in range(len(state.dataRaw)):

        fullName2save = Path(state.dataSegmentsDir[idx]).parent
        fullName2save = fullName2save / f"dataMap_{mapTitle}.html"

        dataReduced = reduce_by_distance_max(data=state.dataRaw[idx],
                                             distanceColumnIdx=distanceColumnIdx,
                                             windowLength=distanceOnMap)

        # Save all into one file
        if appender == True:

            timeOffset = np.max(dataCumulative[:,0], initial=0)
            distanceOffset = np.max(dataCumulative[:,-1], initial=0)
            lastRow = len(dataCumulative[:,0])

            # Time and distance cumulation
            dataCumulative = np.append(dataCumulative,
                                        dataReduced,
                                        axis=0)

            dataCumulative[lastRow:, 0] = np.add(dataCumulative[lastRow:, 0], timeOffset)
            dataCumulative[lastRow:, -1] = np.add(dataCumulative[lastRow:, -1], distanceOffset)

            dataReduced = dataCumulative

        mapObject = prepareMap(data = dataReduced,
                               columnIdx2plot = columnIdx2plot,
                               columnIdxLatitude = columnIdxLatitude,
                               columnIdxLongitude = columnIdxLongitude,
                               mapTitle = mapTitle,
                               maxContourVal = maxContourVal)

        exportAsHtmlMap(mapObject, fullName2save)

        dataName = Path(state.dataSegmentsDir[idx]).parent / "dataMap.csv"
        header = ";".join(state.dataHeaders[0])
        np.savetxt(str(dataName),
                   dataReduced,
                   delimiter = ';',
                   header = header)


def reduce_by_distance_max(data,
                           distanceColumnIdx: int,
                           windowLength: int or float
                           ) -> np.array:
    """Patrition data into smaller segments based on distamce

    """
    dist = data[:, distanceColumnIdx]

    # Segment index
    bins = np.floor(dist / windowLength).astype(int)

    reduced = []
    for b in np.unique(bins):
        chunk = data[bins == b]
        reduced.append(abs(chunk).max(axis=0))

    return np.vstack(reduced)


def prepareMap(data: np.array,
               columnIdx2plot: int,
               columnIdxLatitude: int,
               columnIdxLongitude: int,
               mapTitle: str,
               maxContourVal: float = None
               ) -> folium.Map:
    """Prepare object that can be saved as HTML file with data represented as colour on Google map

    """
    # ===== 2. Scope for legend =====
    vMin: float = min(data[:,columnIdx2plot])

    if maxContourVal is None:
        vMax: float = max(data[:,columnIdx2plot])

    else:
        vMax: float = maxContourVal

    # ===== 3. Skala kolorów =====
    colormap = cm.LinearColormap(
        colors=["blue", "cyan", "yellow", "orange", "red"],
        vmin = vMin,
        vmax = vMax,
    ).to_step(9)
    colormap.caption = mapTitle

    # ===== 4. Mapa =====
    vibrationMap = folium.Map(
        location=[data[0, columnIdxLatitude], data[0, columnIdxLongitude]],
        zoom_start=14,
        tiles="OpenStreetMap"
    )

    # ===== 5. Rysowanie trasy segmentami =====
    for i in range(len(data[:,0]) - 1):
        p1 = data[i]
        p2 = data[i + 1]

        vibration_value = p2[columnIdx2plot]

        folium.PolyLine(
            locations=[
                (p1[columnIdxLatitude], p1[columnIdxLongitude]),
                (p2[columnIdxLatitude], p2[columnIdxLongitude]),
            ],
            color=colormap(vibration_value),
            weight=6,
            opacity=0.9,
        ).add_to(vibrationMap)

        # ===== 6. Legenda =====
        colormap.add_to(vibrationMap)

    print("Map prepared")
    return vibrationMap


def exportAsHtmlMap(dataOnMap: folium.Map,
                    fullDirectory: Path
                    ) -> bool:
    """Saves data as HTML file with map on the background

    """
    try:
        dataOnMap.save(fullDirectory)
        print("Data on map saved in:")
        print(fullDirectory)
        return True

    except Exception as e:
        print("Data not saved!")
        print(e)
        return False