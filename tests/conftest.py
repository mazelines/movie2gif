import os

# Must be set before any QApplication/PySide6 import happens.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
