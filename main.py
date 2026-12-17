import sys
from PySide6.QtWidgets import QApplication
from owlhouse.ui import MainWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Owlhouse Studio")
    app.setOrganizationName("Owlhouse")
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
