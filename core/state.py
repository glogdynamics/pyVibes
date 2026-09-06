import numpy as np
import argparse
from pathlib import Path
import os
from Processing import data
from dataInOut import directory, ldsfProcessing, csvParser


class AppState:
    def __init__(self):
        self.projectDir: str = ""
        self.dataRaw: np.array = None
        self.dataHeaders: list = []
        self.dataPostPro: np.array = None


    # to control array length consistency
    # @property
    # def dataPostPro(self):
    #     return self._dataPostPro
    #
    # @dataPostPro.setter
    # def dataPostPro(self, val):
    #     self._dataPostPro = val

    def chooseDir(self):
        import tkinter as tk
        from tkinter import filedialog, messagebox

        root = tk.Tk()
        root.withdraw()
        #root.mainloop()

        # Wymusza pojawienie się okna na pierwszym planie
        root.attributes("-topmost", True)
        root.update()

        selected = filedialog.askdirectory(
            title="Wybierz katalog"
        )

        root.destroy()

        self.projectDir = selected
        print(self.projectDir)


    def saveSession(self):
        pass

    def loadSession(self):
        pass

    def showData(self):
        pass

    def ldsf2csv(self):
        SIMCENTER_LIBRARY = Path(
            r"C:\Program Files\Simcenter\Data Tools 2406 (64-Bit)\bin\LDSFManaged_v1.dll"
        )
        WINDOWS_POWERSHELL = Path(
            os.environ.get("SystemRoot", r"C:\Windows")
        ) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"

        powershell_script = Path(__file__).resolve().with_name("convert_ldsf_to_csv.ps1")


        pass

    def mergeFiles(self):
        pass

    def loadCSV(self):
        pass
