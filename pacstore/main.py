import sys
from PyQt6.QtWidgets import QApplication
from pacstore.brand import get_brand
from pacstore.ui import MainWindow


def main():
    brand = get_brand()
    app = QApplication(sys.argv)
    app.setApplicationName(brand.app_name)
    win = MainWindow(brand)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
