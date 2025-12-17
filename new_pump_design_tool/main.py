# main.py
# This file will be the main entry point for the new pump design application.

import sys
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow

def main():
    """
    The main function that will launch the application.
    """
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()