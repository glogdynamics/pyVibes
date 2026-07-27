from logging import exception
from core.registry import register
from pathlib import Path
import numpy as np


@register("exportSignals")
def exportSignals(state) -> None:
    """Function for CSV export all postprocessed data

    """
    for idx in range(len(state.dataPostPro)):

        directory = Path(state.dataSegmentsDir[idx]).parent
        descript = state.postProLogicUsed[idx]
        fName = f"{descript}.csv"

        exporter(dataSet = state.dataPostPro[idx],
                 headers = state.dataHeaders[idx],
                 directory = str(directory),
                 name = fName)


@register("exportOriginalSignals")
def exportOriginalSignals(state) -> None:
    """Function for CSV export original data

    """
    for idx in range(len(state.dataRaw)):

        directory = Path(state.dataSegmentsDir[idx]).parent
        # descript = state.postProLogicUsed[idx]
        fName = "RawData.csv"

        exporter(dataSet = state.dataRaw[idx],
                 headers = state.dataHeaders[idx],
                 directory = str(directory),
                 name = fName)


def exporter(dataSet: np.array,
             headers: list[str],
             directory: str,
             name: str,
             colDelimiter: str = ";") -> None:
    """
    General data exporter to use with different functions
    """

    if len(dataSet) > 0:

        try:

            fullName = Path(directory)
            fullName = fullName / name

            header = colDelimiter.join(headers)
            header = header.replace(" ", "")

            np.savetxt(fullName,
                       dataSet,
                       header = header,
                       delimiter = colDelimiter,
                       fmt = "%.6f")

            # wczytanie jako tekst i zamiana kropki na przecinek
            with open(fullName, "r", encoding="utf-8") as f:
                txt = f.read()

            txt = txt.replace(".", ",")

            with open(fullName, "w", encoding="utf-8") as f:
                f.write(txt)

            print("Data exported")


        except exception(Exception) as e:
            print(e)

    else:
        print("There is no postprocessed data")


def fmt_comma(x):
    return f"{x:.6f}".replace(".", ",")
