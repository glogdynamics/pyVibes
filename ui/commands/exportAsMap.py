from core.registry import register
import branca.colormap as cm
from pathlib import Path
import folium
import numpy as np


@register("exportSignals2mapper")
def exportSignals2mapper(state,
                         distanceOnMap = 100,
                         columnIdx2plot = 15,
                         columnIdxLatitude = 1,
                         columnIdxLongitude = 2,
                         distanceColumnIdx: int = -1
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
        columnIdx2plot = input()


    for idx in range(len(state.dataPostPro)):

        fullName2save = Path(state.dataSegmentsDir[idx]).parent
        fullName2save = fullName2save / "dataMap.html"

        dataReduced = reduce_by_distance_max(data = state.dataPostPro[idx],
                                             distanceColumnIdx = distanceColumnIdx,
                                             windowLength = distanceOnMap)

        mapObject = prepareMap(data = dataReduced,
                               columnIdx2plot = columnIdx2plot,
                               columnIdxLatitude = columnIdxLatitude,
                               columnIdxLongitude = columnIdxLongitude)

        exportAsHtmlMap(mapObject, fullName2save)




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
        reduced.append(chunk.max(axis=0))

    return np.vstack(reduced)


def prepareMap(data: np.array,
               columnIdx2plot: int,
               columnIdxLatitude: int,
               columnIdxLongitude: int
               ) -> folium.Map:
    """Prepare object that can be saved as HTML file with data represented as colour on Google map

    """
    # ===== 2. Scope for legend =====
    vMin: float = min(data[:,columnIdx2plot])
    vMax: float = max(data[:,columnIdx2plot])

    # ===== 3. Skala kolorów =====
    colormap = cm.LinearColormap(
        colors=["blue", "cyan", "yellow", "orange", "red"],
        vmin = vMin,
        vmax = vMax,
    ).to_step(9)
    colormap.caption = "Poziom wibracji"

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