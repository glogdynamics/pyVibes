class AppState:
    def __init__(self):
        self.dataSegmentsDir: list = []
        self.dataRaw: list = []
        self.dataHeaders: list = []
        self.dataPostPro: list = []
        self.columns: list[dict] = []
        self.postProLogicUsed: list = []

    # to control array length consistency
    # @property
    # def dataPostPro(self):
    #     return self._dataPostPro
    #
    # @dataPostPro.setter
    # def dataPostPro(self, val):
    #     self._dataPostPro = val