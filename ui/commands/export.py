from logging import exception
from core.registry import register
from pathlib import Path
import numpy as np


@register("exportSignals")
def exportSignals(state):
    """
    Function for postprocessed data export
    """

    if len(state.dataPostPro) > 0:
        for data, header, fildir in zip(state.dataPostPro, state.dataHeaders, state.dataSegmentsDir):
            path = Path(fildir)

            try:
                fname = str(path.parent)  +"\\ENfiltered.csv"
                header = "; ".join(header)
                np.savetxt(fname,
                           data,
                           header=header,
                           delimiter=";",
                           fmt="%.6f")

                # wczytanie jako tekst i zamiana kropki na przecinek
                with open(fname, "r", encoding="utf-8") as f:
                    txt = f.read()

                txt = txt.replace(".", ",")

                with open(fname, "w", encoding="utf-8") as f:
                    f.write(txt)

                print("Data exported")


            except exception(Exception) as e:
                print(e)

    else:
        print("There is no postprocessed data")
        return 0


@register("exportSignals2mapper")
def exportSignals2mapper(state):

    if len(state.dataPostPro) > 0:
        for data, header, fildir in zip(state.dataPostPro, state.dataHeaders, state.dataSegmentsDir):
            path = Path(fildir)

            try:
                fname = str(path.parent)  +"\\ENfiltered2map.csv"
                header = "; ".join(header)

                data2save = data[::10]

                np.savetxt(fname,
                           data2save,
                           header=header,
                           delimiter=";",
                           fmt="%.6f")

                # wczytanie jako tekst i zamiana kropki na przecinek
                with open(fname, "r", encoding="utf-8") as f:
                    txt = f.read()

                txt = txt.replace(".", ",")

                with open(fname, "w", encoding="utf-8") as f:
                    f.write(txt)

                print("Data exported")


            except exception(Exception) as e:
                print(e)

    else:
        print("There is no postprocessed data")
        return 0


def exporter(dataSet: np.array, headers: list[str], directory: str, name: str) -> None:
    """
    General data exporter to use with different functions
    """

    if len(dataSet) > 0:

        try:

            fullName = Path(directory)
            fullName = fullName / name
            header = "; ".join(headers)

            np.savetxt(fullName,
                       dataSet,
                       header=header,
                       delimiter=";",
                       fmt="%.6f")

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