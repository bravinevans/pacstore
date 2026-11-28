import glob
import gzip
import os
import xml.etree.ElementTree as ET
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap


class IconResolver:
    def __init__(self):
        self._pkg_to_icon: dict[str, str] = {}
        self._icon_dirs = [
            "/usr/share/swcatalog/icons/archlinux/64x64",
            "/usr/share/swcatalog/icons/archlinux/48x48",
            "/usr/share/app-info/icons/archlinux-arch-extra/64x64",
            "/usr/share/app-info/icons/archlinux-arch-community/64x64",
        ]
        self._cache: dict[str, QIcon] = {}
        self._index_appstream()

    def _index_appstream(self):
        xml_paths = glob.glob("/usr/share/swcatalog/xml/*.xml*") + glob.glob(
            "/usr/share/app-info/xmls/*.xml*"
        )
        for path in xml_paths:
            try:
                if path.endswith(".gz"):
                    with gzip.open(path, "rb") as f:
                        tree = ET.parse(f)
                else:
                    tree = ET.parse(path)
                root = tree.getroot()
                for comp in root.findall(".//component"):
                    pkgname_el = comp.find("pkgname")
                    if pkgname_el is None or not pkgname_el.text:
                        continue
                    pkg = pkgname_el.text.strip()
                    if pkg in self._pkg_to_icon:
                        continue
                    for icon_el in comp.findall("icon"):
                        itype = icon_el.attrib.get("type", "")
                        if itype in ("cached", "stock", "local") and icon_el.text:
                            self._pkg_to_icon[pkg] = icon_el.text.strip()
                            break
            except Exception:
                continue

    def _make_badge(self, pkg_name: str, is_cli: bool = False) -> QIcon:
        size = 36
        pix = QPixmap(size, size)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.setBrush(QColor("#262a2e"))
        painter.setPen(QColor("#383d42"))
        painter.drawRoundedRect(1, 1, size - 2, size - 2, 7, 7)

        painter.setPen(QColor("#a8b2bd"))
        font = QFont("Monospace", 10, QFont.Weight.Bold)
        painter.setFont(font)
        label = ">_" if is_cli else pkg_name[:2].upper()
        painter.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, label)
        painter.end()
        return QIcon(pix)

    def resolve(self, pkg_name: str, description: str = "") -> QIcon:
        if pkg_name in self._cache:
            return self._cache[pkg_name]

        # 1. AppStream local icon cache
        icon_name = self._pkg_to_icon.get(pkg_name)
        if icon_name:
            if os.path.isabs(icon_name) and os.path.exists(icon_name):
                icon = QIcon(icon_name)
                self._cache[pkg_name] = icon
                return icon
            for d in self._icon_dirs:
                candidate = os.path.join(d, icon_name)
                if os.path.exists(candidate):
                    icon = QIcon(candidate)
                    self._cache[pkg_name] = icon
                    return icon
            theme_icon = QIcon.fromTheme(os.path.splitext(icon_name)[0])
            if not theme_icon.isNull():
                self._cache[pkg_name] = theme_icon
                return theme_icon

        # 2. Direct system icon theme lookup (installed desktop apps)
        for candidate_name in (pkg_name, pkg_name.removesuffix("-bin"), pkg_name.removesuffix("-git")):
            theme_icon = QIcon.fromTheme(candidate_name)
            if not theme_icon.isNull():
                self._cache[pkg_name] = theme_icon
                return theme_icon

        # 3. Clean fallback badge
        cli_hints = ("daemon", "cli", "command-line", "library", "protocol", "overlay network", "utility")
        is_cli = any(h in description.lower() for h in cli_hints)
        badge = self._make_badge(pkg_name, is_cli=is_cli)
        self._cache[pkg_name] = badge
        return badge
