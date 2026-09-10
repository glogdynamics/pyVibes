"""Legacy entry point using the same dictionary menu as main.py."""
from core.state import AppState
from ui.menu import createMenu
from ui.terminal import run_terminal


def run_cli():
    run_terminal(createMenu(AppState()))
