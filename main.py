#!/usr/bin/env python3
"""
Main Entry Point - Impeller Design Application
===============================================

Launches the centrifugal pump impeller design GUI application.

Usage:
    python main.py
"""

import sys
from gui.gui_main_complete import PumpDesignApp
from PySide6.QtWidgets import QApplication


def main():
    """Launch the application"""
    app = QApplication(sys.argv)
    window = PumpDesignApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
