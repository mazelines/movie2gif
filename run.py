"""PyInstaller entry script.

PyInstaller needs a top-level script. This trivially forwards to the package's
GUI launcher so `python run.py` and the bundled `movie2gif.exe` behave identically.
"""

from movie2gif.gui.main_window import launch


if __name__ == "__main__":
    raise SystemExit(launch())
