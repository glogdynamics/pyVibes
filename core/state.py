class AppState:
    def __init__(self):
        self.dataSegmentsDir: list = []
        self.dataRaw: list = []
        self.dataHeaders: list = []
        self.dataPostPro: list = []
        self.columns: list[dict] = []
        self.postProLogicUsed: list = []
