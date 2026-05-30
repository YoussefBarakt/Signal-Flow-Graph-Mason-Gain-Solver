import sys
from PyQt5.QtWidgets import QApplication
from gui import SFGGUI

def main():
    """
    Entry point for the Signal Flow Graph Analyzer application.
    Launches the PyQt5 GUI directly.
    """
    app = QApplication(sys.argv)
    window = SFGGUI()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
