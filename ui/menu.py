
def createMenu(app):
    return {
        "1": {
            "name": "File",
            "options": {
                "1": ("Choose project dir", app.chooseDir),
                "2": ("Save session", app.saveSession),
                "3": ("Load session", app.loadSession),
                # "4": ("Show status", showStatus),
            }
        },

        "2": {
            "name": "Processing",
            "options": {
                "1": ("Show Data", app.showData),
                # "2": ("FFT", calculate_fft),
            }
        },

        "3": {
            "name": "In/Out",
            "options": {
                "1": ("Convert LDSF into CSV", app.ldsf2csv),
                "2": ("Merge and export all raw CSV Files", app.mergeFiles),
                "3": ("Load measurment data (csv files)", app.loadCSV),
                # "4": ("Generate map", generate_map),
            }
        }
    }