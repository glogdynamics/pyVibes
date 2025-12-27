def list_columns(state):
    if not state.columns:
        print("No columns loaded")
        return
    for c in state.columns:
        print("-", c)
