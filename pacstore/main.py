import os
import sys
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication
from pacstore.brand import get_brand
from pacstore.ui import MainWindow


def _resolve_app_icon(binary_name: str) -> QIcon:
    local_svg = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets", "pacstore.svg"))
    if os.path.exists(local_svg):
        return QIcon(local_svg)
    sys_svg = f"/usr/share/icons/hicolor/scalable/apps/{binary_name}.svg"
    if os.path.exists(sys_svg):
        return QIcon(sys_svg)
    return QIcon.fromTheme(binary_name)


def main():
    brand = get_brand()
    app = QApplication(sys.argv)
    app.setApplicationName(brand.app_name)
    app.setDesktopFileName(brand.binary_name)
    icon = _resolve_app_icon(brand.binary_name)
    if not icon.isNull():
        app.setWindowIcon(icon)
    win = MainWindow(brand)
    if not icon.isNull():
        win.setWindowIcon(icon)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
