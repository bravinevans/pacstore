import os
import urllib.request
from PyQt6.QtCore import Qt, QSize, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from pacstore.backend import (
    CommandWorker,
    DetailWorker,
    FeaturedWorker,
    PackageInfo,
    PkgbuildWorker,
    SearchWorker,
    UpdatesWorker,
    detect_helper,
    resolve_install_bundle,
    has_flatpak,
    get_installed_set,
)
from pacstore.brand import BrandConfig
from pacstore.icons import IconResolver


MAX_VISIBLE_CARDS = 60

STYLESHEET = """
QMainWindow, QWidget {
    background-color: #141618;
    color: #e8ecf0;
    font-family: "Noto Sans", "Inter", sans-serif;
    font-size: 13px;
}
#Sidebar {
    background-color: #101214;
    border-right: 1px solid #24282d;
}
#BrandTitle {
    font-size: 17px;
    font-weight: 700;
    color: #ffffff;
    background: transparent;
}
#BrandSub {
    font-size: 11px;
    color: #7d8690;
    background: transparent;
}
#SectionHeader {
    font-size: 11px;
    font-weight: 700;
    color: #6b747e;
    padding: 8px 10px 2px 10px;
    background: transparent;
}
#Sidebar QPushButton {
    text-align: left;
    padding: 8px 12px;
    border: 1px solid transparent;
    border-radius: 7px;
    color: #a6b0ba;
    background: transparent;
    font-weight: 500;
}
#Sidebar QPushButton:hover {
    background-color: #1a1d21;
    color: #ffffff;
}
#Sidebar QPushButton[active="true"] {
    background-color: #1d2836;
    border: 1px solid #2d435e;
    color: #ffffff;
    font-weight: 600;
}
#SearchBox {
    background-color: #1b1e22;
    border: 1px solid #2e343b;
    border-radius: 8px;
    padding: 9px 14px;
    color: #ffffff;
    font-size: 14px;
}
#SearchBox:focus {
    border: 1px solid #3b82f6;
    background-color: #1e2227;
}
QPushButton#FilterPill {
    background-color: #1b1e22;
    border: 1px solid #2a2f36;
    border-radius: 6px;
    padding: 5px 13px;
    color: #9fa8b2;
    font-weight: 500;
}
QPushButton#FilterPill:hover {
    border: 1px solid #3c434d;
    color: #e8ecf0;
}
QPushButton#FilterPill[active="true"] {
    background-color: #293038;
    border: 1px solid #495461;
    color: #ffffff;
    font-weight: 600;
}
#AppCard {
    background-color: #191c20;
    border: 1px solid #252a30;
    border-radius: 10px;
}
#AppCard:hover {
    background-color: #1e2329;
    border: 1px solid #3b82f6;
}
#DetailHero, #MetaCard, #ScreenshotBox {
    background-color: #181b1f;
    border: 1px solid #252a30;
    border-radius: 10px;
}
QPushButton#ActionBtn {
    background-color: #2563eb;
    border: 1px solid #3b82f6;
    border-radius: 6px;
    padding: 7px 16px;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#ActionBtn:hover {
    background-color: #1d4ed8;
}
QPushButton#SecondaryBtn {
    background-color: #1f2328;
    border: 1px solid #333a42;
    border-radius: 6px;
    padding: 7px 14px;
    color: #e2e6eb;
    font-weight: 600;
}
QPushButton#SecondaryBtn:hover {
    background-color: #282d34;
    border: 1px solid #454e59;
}
QPushButton#RemoveBtn {
    background-color: #23191b;
    border: 1px solid #4a282d;
    border-radius: 6px;
    padding: 7px 14px;
    color: #f28b95;
    font-weight: 600;
}
QPushButton#RemoveBtn:hover {
    background-color: #322023;
    border: 1px solid #69353c;
}
QPushButton#CarouselArrow {
    background-color: #22262c;
    border: 1px solid #353c45;
    border-radius: 18px;
    color: #ffffff;
    font-size: 16px;
    font-weight: 700;
}
QPushButton#CarouselArrow:hover {
    background-color: #2e343d;
    border: 1px solid #4c8ed9;
}
#RepoOfficial {
    background-color: #172638;
    border: 1px solid #274466;
    border-radius: 4px;
    padding: 1px 7px;
    color: #7ab4f5;
    font-size: 11px;
    font-weight: 600;
}
#RepoFlatpak {
    background-color: #162b26;
    border: 1px solid #264d44;
    border-radius: 4px;
    padding: 1px 7px;
    color: #5eead4;
    font-size: 11px;
    font-weight: 600;
}
#RepoAur {
    background-color: #2a2215;
    border: 1px solid #4f3e22;
    border-radius: 4px;
    padding: 1px 7px;
    color: #e5b567;
    font-size: 11px;
    font-weight: 600;
}
QProgressBar {
    background-color: #232830;
    border: 1px solid #323944;
    border-radius: 5px;
    text-align: center;
    color: #ffffff;
    font-size: 11px;
    font-weight: 600;
}
QProgressBar::chunk {
    background-color: #2563eb;
    border-radius: 4px;
}
#StatusBar {
    background-color: #101214;
    border-top: 1px solid #24282d;
}
#ConsoleLog {
    background-color: #0d0f10;
    border-top: 1px solid #24282d;
    color: #cfd6dd;
    font-family: "Monospace";
    font-size: 12px;
}
QScrollArea {
    border: none;
    background: transparent;
}
"""


class ImageFetchWorker(QThread):
    loaded = pyqtSignal(str, QPixmap)

    def __init__(self, url: str):
        super().__init__()
        self.url = url

    def run(self):
        try:
            req = urllib.request.Request(self.url, headers={"User-Agent": "PacStore/0.2"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = resp.read()
                pix = QPixmap()
                if pix.loadFromData(data):
                    self.loaded.emit(self.url, pix)
        except Exception:
            pass


class AppCardWidget(QFrame):
    clicked = pyqtSignal(object)

    def __init__(self, pkg: PackageInfo, icon_resolver: IconResolver, on_action):
        super().__init__()
        self.pkg = pkg
        self.setObjectName("AppCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(96)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(48, 48)
        icon_lbl.setStyleSheet("background: transparent;")
        icon_lbl.setPixmap(icon_resolver.resolve(pkg.name, pkg.description).pixmap(48, 48))
        layout.addWidget(icon_lbl)

        text_col = QVBoxLayout()
        text_col.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setSpacing(7)
        title_lbl = QLabel(f"<b>{pkg.name}</b>")
        title_lbl.setStyleSheet("font-size: 14px; color: #ffffff; background: transparent;")

        repo_badge = QLabel(pkg.repo)
        repo_badge.setObjectName("RepoAur" if pkg.repo == "AUR" else ("RepoFlatpak" if pkg.repo == "Flatpak" else "RepoOfficial"))

        title_row.addWidget(title_lbl)
        title_row.addWidget(repo_badge)
        title_row.addStretch()
        text_col.addLayout(title_row)

        desc_lbl = QLabel(pkg.description or "No description available")
        desc_lbl.setStyleSheet("color: #9fa8b2; font-size: 12px; background: transparent;")
        desc_lbl.setWordWrap(True)
        desc_lbl.setMaximumHeight(34)
        text_col.addWidget(desc_lbl)

        layout.addLayout(text_col, stretch=1)

        self.action_btn = QPushButton("Remove" if pkg.installed else "Install")
        self.action_btn.setObjectName("RemoveBtn" if pkg.installed else "ActionBtn")
        self.action_btn.setFixedWidth(88)
        self.action_btn.clicked.connect(lambda: on_action(pkg))
        layout.addWidget(self.action_btn)

        self.card_progress = QProgressBar()
        self.card_progress.setRange(0, 100)
        self.card_progress.setFixedWidth(115)
        self.card_progress.setFixedHeight(22)
        self.card_progress.hide()
        layout.addWidget(self.card_progress)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.pkg)
        super().mousePressEvent(event)

    def set_progress(self, pct: int, label: str):
        self.action_btn.hide()
        self.card_progress.setValue(pct)
        self.card_progress.setFormat(f"{pct}%")
        self.card_progress.show()

    def clear_progress(self, installed: bool):
        self.card_progress.hide()
        self.pkg.installed = installed
        self.action_btn.setText("Remove" if installed else "Install")
        self.action_btn.setObjectName("RemoveBtn" if installed else "ActionBtn")
        self.action_btn.style().unpolish(self.action_btn)
        self.action_btn.style().polish(self.action_btn)
        self.action_btn.show()


class PkgbuildDialog(QDialog):
    def __init__(self, pkg_name: str, content: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"PKGBUILD — {pkg_name}")
        self.resize(700, 540)
        layout = QVBoxLayout(self)
        editor = QPlainTextEdit()
        editor.setReadOnly(True)
        editor.setPlainText(content)
        editor.setFont(QFont("Monospace", 11))
        layout.addWidget(editor)


class MainWindow(QMainWindow):
    def __init__(self, brand: BrandConfig):
        super().__init__()
        self.brand = brand
        self.helper = detect_helper()
        self.icons = IconResolver()
        self.all_packages: list[PackageInfo] = []
        self._card_widgets: dict[str, AppCardWidget] = {}
        self._update_packages: list[PackageInfo] = []
        self.current_filter = "All"
        self.selected_pkg: PackageInfo | None = None
        self._workers: set[QThread] = set()
        self._search_seq = 0
        self._active_pkg_op: str = ""
        self._shot_urls: list[str] = []
        self._shot_pixmaps: dict[str, QPixmap] = {}
        self._shot_idx: int = 0

        self.setWindowTitle(brand.app_name)
        self.resize(1220, 760)
        self.setStyleSheet(STYLESHEET)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(260)
        self._search_timer.timeout.connect(self._run_search)

        self._build_ui()
        # Show animated splash loader while featured packages load
        self.stack.setCurrentWidget(self.loading_page)
        QTimer.singleShot(120, self._load_featured_view)

    def _track_worker(self, worker: QThread):
        self._workers.add(worker)
        worker.finished.connect(lambda *_args, w=worker: self._release_worker(w))
        worker.start()

    def _release_worker(self, worker: QThread):
        self._workers.discard(worker)
        worker.deleteLater()

    def _get_logo_pixmap(self, size: int) -> QPixmap:
        local_svg = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets", "pacstore.svg"))
        if os.path.exists(local_svg):
            return QIcon(local_svg).pixmap(size, size)
        return QIcon.fromTheme(self.brand.binary_name).pixmap(size, size)

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        outer.addLayout(body, stretch=1)

        # Left Navigation Sidebar (Discover-style)
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(12, 16, 12, 14)
        sb_layout.setSpacing(4)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        logo_lbl = QLabel()
        logo_lbl.setFixedSize(32, 32)
        logo_lbl.setStyleSheet("background: transparent;")
        logo_lbl.setPixmap(self._get_logo_pixmap(32))
        brand_col = QVBoxLayout()
        brand_col.setSpacing(1)
        brand_title = QLabel(self.brand.app_name)
        brand_title.setObjectName("BrandTitle")
        brand_sub = QLabel(self.brand.subtitle)
        brand_sub.setObjectName("BrandSub")
        brand_col.addWidget(brand_title)
        brand_col.addWidget(brand_sub)
        brand_row.addWidget(logo_lbl)
        brand_row.addLayout(brand_col)
        sb_layout.addLayout(brand_row)
        sb_layout.addSpacing(12)

        self.nav_buttons: dict[str, QPushButton] = {}
        for label in ("Explore", "Updates", "Installed", "Maintenance"):
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, name=label: self._on_nav_clicked(name))
            sb_layout.addWidget(btn)
            self.nav_buttons[label] = btn


        sb_layout.addStretch()
        body.addWidget(sidebar)

        # Right Main Content Area
        right_area = QWidget()
        r_layout = QVBoxLayout(right_area)
        r_layout.setContentsMargins(20, 16, 20, 10)
        r_layout.setSpacing(12)

        # Top Search Bar
        search_row = QHBoxLayout()
        search_row.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchBox")
        self.search_input.setPlaceholderText("Search official repos, AUR, and Flatpak...")
        self.search_input.textChanged.connect(self._on_search_text_changed)
        self.search_input.returnPressed.connect(self._run_search_now)
        self.search_btn = QPushButton("Search")
        self.search_btn.setObjectName("SecondaryBtn")
        self.search_btn.clicked.connect(self._run_search_now)
        search_row.addWidget(self.search_input, stretch=1)
        search_row.addWidget(self.search_btn)
        r_layout.addLayout(search_row)

        # Stacked Views: 0=Loading Splash, 1=2-Column Grid Feed, 2=Full App Detail Page, 3=Updates, 4=Maintenance
        self.stack = QStackedWidget()
        r_layout.addWidget(self.stack, stretch=1)

        # Page 0: Animated Startup Loading Screen (Discover style)
        self.loading_page = QWidget()
        lp_layout = QVBoxLayout(self.loading_page)
        lp_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lp_layout.setSpacing(14)

        splash_logo = QLabel()
        splash_logo.setFixedSize(72, 72)
        splash_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        splash_logo.setPixmap(self._get_logo_pixmap(72))
        lp_layout.addWidget(splash_logo, alignment=Qt.AlignmentFlag.AlignCenter)

        self.loading_title = QLabel(f"Loading {self.brand.app_name}...")
        self.loading_title.setStyleSheet("font-size: 16px; font-weight: 600; color: #e8ecf0;")
        lp_layout.addWidget(self.loading_title, alignment=Qt.AlignmentFlag.AlignCenter)

        self.loading_bar = QProgressBar()
        self.loading_bar.setRange(0, 0)
        self.loading_bar.setFixedWidth(240)
        self.loading_bar.setFixedHeight(8)
        self.loading_bar.setTextVisible(False)
        lp_layout.addWidget(self.loading_bar, alignment=Qt.AlignmentFlag.AlignCenter)

        self.stack.addWidget(self.loading_page)

        # Page 1: 2-Column App Card Grid Feed
        self.grid_page = QWidget()
        gp_layout = QVBoxLayout(self.grid_page)
        gp_layout.setContentsMargins(0, 0, 0, 0)
        gp_layout.setSpacing(10)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(6)
        self.feed_heading = QLabel("Most Popular")
        self.feed_heading.setStyleSheet("font-size: 16px; font-weight: 700; color: #ffffff;")
        filter_row.addWidget(self.feed_heading)
        filter_row.addStretch()

        self.filter_buttons: dict[str, QPushButton] = {}
        for f_name in ("All", "Official", "AUR", "Flatpak", "Installed"):
            f_btn = QPushButton(f_name)
            f_btn.setObjectName("FilterPill")
            f_btn.clicked.connect(lambda _, fn=f_name: self._set_filter(fn))
            filter_row.addWidget(f_btn)
            self.filter_buttons[f_name] = f_btn
        gp_layout.addLayout(filter_row)

        self.grid_scroll = QScrollArea()
        self.grid_scroll.setWidgetResizable(True)
        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(0, 4, 4, 12)
        self.grid_layout.setSpacing(12)
        self.grid_layout.setColumnStretch(0, 1)
        self.grid_layout.setColumnStretch(1, 1)
        self.grid_scroll.setWidget(self.grid_container)
        gp_layout.addWidget(self.grid_scroll, stretch=1)

        self.stack.addWidget(self.grid_page)

        # Page 2: Full-Page App Detail View with Screenshot Preview Carousel
        self.detail_page = QWidget()
        dp_outer = QVBoxLayout(self.detail_page)
        dp_outer.setContentsMargins(0, 0, 0, 0)
        dp_outer.setSpacing(10)

        top_bar = QHBoxLayout()
        self.back_btn = QPushButton("← Back")
        self.back_btn.setObjectName("SecondaryBtn")
        self.back_btn.clicked.connect(lambda: self.stack.setCurrentWidget(self.grid_page))
        top_bar.addWidget(self.back_btn)
        top_bar.addStretch()
        self.pkgbuild_btn = QPushButton("View PKGBUILD")
        self.pkgbuild_btn.setObjectName("SecondaryBtn")
        self.pkgbuild_btn.clicked.connect(self._open_pkgbuild)
        self.pkgbuild_btn.hide()
        top_bar.addWidget(self.pkgbuild_btn)
        dp_outer.addLayout(top_bar)

        detail_scroll = QScrollArea()
        detail_scroll.setWidgetResizable(True)
        detail_body = QWidget()
        db_layout = QVBoxLayout(detail_body)
        db_layout.setContentsMargins(0, 0, 4, 14)
        db_layout.setSpacing(14)

        # Hero Card
        hero = QFrame()
        hero.setObjectName("DetailHero")
        h_layout = QHBoxLayout(hero)
        h_layout.setContentsMargins(20, 18, 20, 18)
        h_layout.setSpacing(16)

        self.detail_icon = QLabel()
        self.detail_icon.setFixedSize(64, 64)
        self.detail_icon.setStyleSheet("background: transparent;")
        h_layout.addWidget(self.detail_icon)

        hero_info = QVBoxLayout()
        hero_info.setSpacing(4)
        name_row = QHBoxLayout()
        name_row.setSpacing(8)
        self.detail_title = QLabel("")
        self.detail_title.setStyleSheet("font-size: 20px; font-weight: 700; color: #ffffff; background: transparent;")
        self.detail_repo = QLabel("")
        self.detail_repo.setObjectName("RepoOfficial")
        name_row.addWidget(self.detail_title)
        name_row.addWidget(self.detail_repo)
        name_row.addStretch()
        hero_info.addLayout(name_row)

        self.detail_maintainer = QLabel("")
        self.detail_maintainer.setStyleSheet("color: #8f99a3; font-size: 12px; background: transparent;")
        hero_info.addWidget(self.detail_maintainer)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.detail_action_btn = QPushButton("Install")
        self.detail_action_btn.setObjectName("ActionBtn")
        self.detail_action_btn.clicked.connect(
            lambda: self._handle_pkg_action(self.selected_pkg) if self.selected_pkg else None
        )
        btn_row.addWidget(self.detail_action_btn)

        self.detail_progress = QProgressBar()
        self.detail_progress.setRange(0, 100)
        self.detail_progress.setFixedWidth(220)
        self.detail_progress.setFixedHeight(26)
        self.detail_progress.hide()
        btn_row.addWidget(self.detail_progress)
        btn_row.addStretch()
        hero_info.addLayout(btn_row)

        h_layout.addLayout(hero_info, stretch=1)

        self.detail_specs = QLabel("")
        self.detail_specs.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.detail_specs.setStyleSheet("color: #cfd6dd; line-height: 1.6; background: transparent;")
        h_layout.addWidget(self.detail_specs)

        db_layout.addWidget(hero)

        # Screenshot Preview Carousel Card (Discover style)
        self.screenshot_frame = QFrame()
        self.screenshot_frame.setObjectName("ScreenshotBox")
        sf_layout = QVBoxLayout(self.screenshot_frame)
        sf_layout.setContentsMargins(16, 14, 16, 14)
        sf_layout.setSpacing(8)

        car_row = QHBoxLayout()
        self.prev_shot_btn = QPushButton("‹")
        self.prev_shot_btn.setObjectName("CarouselArrow")
        self.prev_shot_btn.setFixedSize(36, 36)
        self.prev_shot_btn.clicked.connect(lambda: self._step_screenshot(-1))

        self.shot_image_lbl = QLabel("Loading preview...")
        self.shot_image_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.shot_image_lbl.setMinimumHeight(250)
        self.shot_image_lbl.setStyleSheet("color: #7d8690; background: transparent;")

        self.next_shot_btn = QPushButton("›")
        self.next_shot_btn.setObjectName("CarouselArrow")
        self.next_shot_btn.setFixedSize(36, 36)
        self.next_shot_btn.clicked.connect(lambda: self._step_screenshot(1))

        car_row.addWidget(self.prev_shot_btn)
        car_row.addWidget(self.shot_image_lbl, stretch=1)
        car_row.addWidget(self.next_shot_btn)
        sf_layout.addLayout(car_row)

        self.shot_dots_lbl = QLabel("•")
        self.shot_dots_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.shot_dots_lbl.setStyleSheet("color: #9fa8b2; font-size: 16px; background: transparent;")
        sf_layout.addWidget(self.shot_dots_lbl)

        self.screenshot_frame.hide()
        db_layout.addWidget(self.screenshot_frame)

        # Description & Dependencies Card
        desc_card = QFrame()
        desc_card.setObjectName("MetaCard")
        dc_layout = QVBoxLayout(desc_card)
        dc_layout.setContentsMargins(18, 16, 18, 16)
        dc_layout.setSpacing(10)

        self.detail_desc = QLabel("")
        self.detail_desc.setWordWrap(True)
        self.detail_desc.setStyleSheet("font-size: 14px; color: #e8ecf0; line-height: 1.5; background: transparent;")
        dc_layout.addWidget(self.detail_desc)

        self.detail_url = QLabel("")
        self.detail_url.setOpenExternalLinks(True)
        self.detail_url.setStyleSheet("background: transparent;")
        dc_layout.addWidget(self.detail_url)

        self.detail_deps = QLabel("")
        self.detail_deps.setWordWrap(True)
        self.detail_deps.setStyleSheet("color: #8f99a3; font-size: 12px; line-height: 1.4; background: transparent;")
        dc_layout.addWidget(self.detail_deps)

        db_layout.addWidget(desc_card)
        db_layout.addStretch()

        detail_scroll.setWidget(detail_body)
        dp_outer.addWidget(detail_scroll, stretch=1)
        self.stack.addWidget(self.detail_page)

        # Page 3: Updates View
        self.updates_page = QWidget()
        u_layout = QVBoxLayout(self.updates_page)
        u_layout.setContentsMargins(0, 4, 0, 4)
        u_layout.setSpacing(10)

        u_header = QHBoxLayout()
        self.updates_summary = QLabel("Checking for updates...")
        self.updates_summary.setStyleSheet("color: #e8ecf0; font-weight: 700; font-size: 15px;")
        self.upgrade_all_btn = QPushButton("Upgrade All")
        self.upgrade_all_btn.setObjectName("ActionBtn")
        self.upgrade_all_btn.clicked.connect(self._run_system_upgrade)
        self.upgrade_all_btn.hide()
        u_header.addWidget(self.updates_summary)
        u_header.addStretch()
        u_header.addWidget(self.upgrade_all_btn)
        u_layout.addLayout(u_header)

        self.updates_list = QListWidget()
        u_layout.addWidget(self.updates_list, stretch=1)
        self.stack.addWidget(self.updates_page)

        # Page 4: Maintenance View
        self.maint_page = QWidget()
        m_layout = QVBoxLayout(self.maint_page)
        m_layout.setContentsMargins(0, 4, 0, 4)
        m_layout.setSpacing(10)
        for title, desc, action in (
            (
                "Full System Upgrade (-Syu)",
                "Synchronize package databases and upgrade all official and AUR packages.",
                self._run_system_upgrade,
            ),
            (
                "Clean Package Cache (paccache -r)",
                "Remove old cached package tarballs while keeping the latest 3 versions.",
                lambda: self._run_command(["pkexec", "paccache", "-r"], "Clean Cache"),
            ),
            (
                "Remove Orphaned Packages",
                "Uninstall unused dependency packages no longer required by any installed software.",
                self._remove_orphans,
            ),
        ):
            card = QFrame()
            card.setObjectName("MetaCard")
            cl = QHBoxLayout(card)
            cl.setContentsMargins(18, 16, 18, 16)
            tl = QVBoxLayout()
            t1 = QLabel(f"<b>{title}</b>")
            t1.setStyleSheet("font-size: 14px; background: transparent;")
            t2 = QLabel(desc)
            t2.setStyleSheet("color: #9aa4ae; font-size: 12px; background: transparent;")
            tl.addWidget(t1)
            tl.addWidget(t2)
            cl.addLayout(tl, stretch=1)
            run_b = QPushButton("Run")
            run_b.setObjectName("SecondaryBtn")
            run_b.clicked.connect(action)
            cl.addWidget(run_b)
            m_layout.addWidget(card)
        m_layout.addStretch()
        self.stack.addWidget(self.maint_page)

        body.addWidget(right_area, stretch=1)

        # Hidden Build Logs Drawer
        self.console_box = QPlainTextEdit()
        self.console_box.setObjectName("ConsoleLog")
        self.console_box.setReadOnly(True)
        self.console_box.setFixedHeight(150)
        self.console_box.hide()
        outer.addWidget(self.console_box)

        # Bottom Status Bar
        status_bar = QFrame()
        status_bar.setObjectName("StatusBar")
        status_bar.setFixedHeight(32)
        st_layout = QHBoxLayout(status_bar)
        st_layout.setContentsMargins(14, 0, 14, 0)

        fp_tag = " + flatpak" if has_flatpak() else ""
        helper_text = (f"{self.helper}" if self.helper else "pacman") + fp_tag
        self.status_label = QLabel(f"Ready — {helper_text}")
        self.status_label.setStyleSheet("color: #8f99a3; font-size: 12px;")
        st_layout.addWidget(self.status_label)

        st_layout.addStretch()

        self.global_progress = QProgressBar()
        self.global_progress.setRange(0, 100)
        self.global_progress.setFixedWidth(180)
        self.global_progress.setFixedHeight(16)
        self.global_progress.hide()
        st_layout.addWidget(self.global_progress)

        self.console_toggle = QPushButton("Logs")
        self.console_toggle.setStyleSheet("border: none; color: #7d8690; font-size: 11px;")
        self.console_toggle.clicked.connect(
            lambda: self.console_box.setVisible(not self.console_box.isVisible())
        )
        st_layout.addWidget(self.console_toggle)

        outer.addWidget(status_bar)

        self._set_active_nav("Explore")
        self._set_filter("All")

    def _load_featured_view(self):
        self.feed_heading.setText("Most Popular")
        worker = FeaturedWorker()
        worker.ready.connect(self._on_featured_ready)
        self._track_worker(worker)

    def _on_featured_ready(self, pkgs: list[PackageInfo]):
        if self.search_input.text().strip():
            return
        if self.search_input.text().strip():
            q_low = self.search_input.text().strip().lower()
            gui_hints = ("browser", "launcher", "desktop", "player", "editor", "studio", "client", "manager")

            def _rank(p: PackageInfo):
                n = p.name.lower()
                exact = (n == q_low)
                starts = n.startswith(q_low)
                in_name = (q_low in n)
                is_gui = self.icons.has_appstream(p.name) or any(h in n for h in gui_hints)
                # Tier 0: name starts with query & is GUI app (e.g. torbrowser-launcher)
                # Tier 1: exact package name match (e.g. tor)
                # Tier 2: query appears in package name (e.g. tor-browser-bin)
                # Tier 3: query only matched inside description (e.g. z, gc, bc)
                if starts and is_gui:
                    tier = 0
                elif exact:
                    tier = 1
                elif in_name:
                    tier = 2
                else:
                    tier = 3
                return (tier, not is_gui, p.repo == "Flatpak", p.repo == "AUR", len(n))

            pkgs.sort(key=_rank)
        self.all_packages = pkgs
        self._render_grid()
        self.stack.setCurrentWidget(self.grid_page)
        self.search_input.setFocus()

    def _set_active_nav(self, active_name: str):
        for name, btn in self.nav_buttons.items():
            btn.setProperty("active", name == active_name)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _on_nav_clicked(self, name: str):
        self._set_active_nav(name)
        if name == "Explore":
            self._set_filter("All")
            self.stack.setCurrentWidget(self.grid_page)
            if self.search_input.text().strip():
                self._run_search_now()
            else:
                self._load_featured_view()
        elif name == "Installed":
            self.search_input.clear()
            self.feed_heading.setText("Installed Applications")
            self.stack.setCurrentWidget(self.loading_page)
            self.loading_title.setText("Loading installed applications...")
            self._load_installed_view_async()
        elif name == "Updates":
            self.stack.setCurrentWidget(self.updates_page)
            self._load_updates_view()
        elif name == "Maintenance":
            self.stack.setCurrentWidget(self.maint_page)

    def _on_category_clicked(self, category: str):
        self._set_active_nav(category)
        self.search_input.clear()
        self.feed_heading.setText(category)
        self.stack.setCurrentWidget(self.loading_page)
        self.loading_title.setText(f"Loading {category}...")

        cat_pkgs = self.icons.get_packages_in_category(category)[:40]
        installed = get_installed_set()
        items = [
            PackageInfo(
                name=name,
                version="official",
                repo="extra",
                description=f"{category} application",
                installed=name in installed,
            )
            for name in cat_pkgs
        ]
        self.all_packages = items
        self._render_grid()
        self.stack.setCurrentWidget(self.grid_page)

    def _set_filter(self, filter_name: str):
        self.current_filter = filter_name
        for name, btn in self.filter_buttons.items():
            btn.setProperty("active", name == filter_name)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if self.all_packages:
            self._render_grid()

    def _on_search_text_changed(self, text: str):
        if len(text.strip()) >= 2:
            self._search_timer.start()
        elif not text.strip():
            self._search_timer.stop()
            self._load_featured_view()

    def _run_search_now(self):
        self._search_timer.stop()
        self._run_search()

    def _load_installed_view_async(self):
        self._search_seq += 1
        seq = self._search_seq
        worker = SearchWorker("")
        worker.results_ready.connect(lambda pkgs, err, s=seq: self._on_search_results(pkgs, err, s))
        self._track_worker(worker)

    def _run_search(self):
        query = self.search_input.text().strip()
        if not query:
            self._load_featured_view()
            return
        self._search_seq += 1
        seq = self._search_seq
        self.feed_heading.setText(f"Results for '{query}'")
        self.status_label.setText(f"Searching '{query}'...")
        self.loading_title.setText(f"Searching '{query}'...")
        self.stack.setCurrentWidget(self.loading_page)
        worker = SearchWorker(query)
        worker.results_ready.connect(lambda pkgs, err, s=seq: self._on_search_results(pkgs, err, s))
        self._track_worker(worker)

    def _on_search_results(self, pkgs: list[PackageInfo], errors: str, seq: int):
        if seq != self._search_seq:
            return
        self.all_packages = pkgs
        self._render_grid()
        self.stack.setCurrentWidget(self.grid_page)
        total = len(pkgs)
        if errors:
            self.status_label.setText(f"Found {total} packages ({errors})")
        else:
            self.status_label.setText(f"Found {total} packages")

    def _clear_grid(self):
        self._card_widgets.clear()
        while self.grid_layout.count():
            child = self.grid_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def _render_grid(self):
        self._clear_grid()
        filtered: list[PackageInfo] = []
        for p in self.all_packages:
            if self.current_filter == "Official" and p.repo == "AUR":
                continue
            if self.current_filter == "AUR" and p.repo != "AUR":
                continue
            if self.current_filter == "Flatpak" and p.repo != "Flatpak":
                continue
            if self.current_filter == "Installed" and not p.installed:
                continue
            filtered.append(p)
            if len(filtered) >= MAX_VISIBLE_CARDS:
                break

        if not filtered:
            empty = QLabel("No matching packages found.")
            empty.setStyleSheet("color: #7d8690; padding: 20px;")
            self.grid_layout.addWidget(empty, 0, 0)
            return

        for idx, pkg in enumerate(filtered):
            card = AppCardWidget(pkg, self.icons, self._handle_pkg_action)
            card.clicked.connect(self._open_package_detail)
            self.grid_layout.addWidget(card, idx // 2, idx % 2)
            self._card_widgets[pkg.name] = card

    def _open_package_detail(self, pkg: PackageInfo):
        self.selected_pkg = pkg
        self._populate_detail(pkg)
        self._load_screenshots(pkg.name)
        self.stack.setCurrentWidget(self.detail_page)
        worker = DetailWorker(pkg)
        worker.detail_ready.connect(self._populate_detail)
        self._track_worker(worker)

    def _load_screenshots(self, pkg_name: str):
        urls = self.icons.get_screenshots(pkg_name)
        self._shot_urls = urls
        self._shot_idx = 0
        if not urls:
            self.screenshot_frame.hide()
            return
        self.screenshot_frame.show()
        self.prev_shot_btn.setVisible(len(urls) > 1)
        self.next_shot_btn.setVisible(len(urls) > 1)
        self._display_current_screenshot()

    def _step_screenshot(self, delta: int):
        if not self._shot_urls:
            return
        self._shot_idx = (self._shot_idx + delta) % len(self._shot_urls)
        self._display_current_screenshot()

    def _display_current_screenshot(self):
        if not self._shot_urls:
            return
        url = self._shot_urls[self._shot_idx]
        dots = "  ".join("●" if i == self._shot_idx else "○" for i in range(len(self._shot_urls)))
        self.shot_dots_lbl.setText(dots)

        if url in self._shot_pixmaps:
            pix = self._shot_pixmaps[url]
            self.shot_image_lbl.setPixmap(
                pix.scaled(680, 320, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
        else:
            self.shot_image_lbl.clear()
            self.shot_image_lbl.setText("Loading preview image...")
            worker = ImageFetchWorker(url)
            worker.loaded.connect(self._on_screenshot_loaded)
            self._track_worker(worker)

    def _on_screenshot_loaded(self, url: str, pix: QPixmap):
        self._shot_pixmaps[url] = pix
        if self._shot_urls and self._shot_urls[self._shot_idx] == url:
            self._display_current_screenshot()

    def _populate_detail(self, pkg: PackageInfo):
        if not self.selected_pkg or self.selected_pkg.name != pkg.name:
            return
        self.detail_icon.setPixmap(self.icons.resolve(pkg.name, pkg.description).pixmap(64, 64))
        self.detail_title.setText(pkg.name)
        self.detail_repo.setText(pkg.repo)
        self.detail_repo.setObjectName("RepoAur" if pkg.repo == "AUR" else ("RepoFlatpak" if pkg.repo == "Flatpak" else "RepoOfficial"))
        self.detail_repo.style().unpolish(self.detail_repo)
        self.detail_repo.style().polish(self.detail_repo)

        self.detail_maintainer.setText(pkg.maintainer or "Arch Linux Community")
        self.detail_desc.setText(pkg.description)

        specs = [f"<b>Version:</b> {pkg.version}"]
        if pkg.size:
            specs.append(f"<b>Size:</b> {pkg.size}")
        if pkg.licenses:
            specs.append(f"<b>License:</b> {pkg.licenses}")
        self.detail_specs.setText("<br>".join(specs))

        if pkg.url:
            self.detail_url.setText(f"<b>Project URL:</b> <a style='color:#60a5fa;' href='{pkg.url}'>{pkg.url}</a>")
        else:
            self.detail_url.setText("")

        if pkg.depends:
            self.detail_deps.setText(f"<b>Dependencies ({len(pkg.depends)}):</b> {', '.join(pkg.depends[:24])}")
        else:
            self.detail_deps.setText("")

        if self._active_pkg_op == pkg.name:
            self.detail_action_btn.hide()
            self.detail_progress.show()
        else:
            self.detail_progress.hide()
            self.detail_action_btn.setText("Remove" if pkg.installed else "Install")
            self.detail_action_btn.setObjectName("RemoveBtn" if pkg.installed else "ActionBtn")
            self.detail_action_btn.style().unpolish(self.detail_action_btn)
            self.detail_action_btn.style().polish(self.detail_action_btn)
            self.detail_action_btn.show()

        self.pkgbuild_btn.setVisible(pkg.repo == "AUR")

    def _open_pkgbuild(self):
        if not self.selected_pkg:
            return
        self.status_label.setText(f"Fetching PKGBUILD for {self.selected_pkg.name}...")
        worker = PkgbuildWorker(self.selected_pkg.name)
        worker.pkgbuild_ready.connect(self._show_pkgbuild_dialog)
        self._track_worker(worker)

    def _show_pkgbuild_dialog(self, pkg_name: str, content: str):
        self.status_label.setText("Ready")
        dlg = PkgbuildDialog(pkg_name, content, self)
        dlg.exec()

    def _handle_pkg_action(self, pkg: PackageInfo):
        target = pkg.pkg_id or pkg.name
        if pkg.installed:
            reply = QMessageBox.question(
                self,
                "Remove Application",
                f"Remove {pkg.name}?",
            )
            if reply == QMessageBox.StandardButton.Yes:
                if pkg.repo == "Flatpak":
                    cmd = ["flatpak", "uninstall", "-y", target]
                else:
                    cmd = ["pkexec", "pacman", "-Rns", "--noconfirm", pkg.name]
                self._run_command(cmd, f"Remove {pkg.name}", pkg_name=pkg.name)
        else:
            if pkg.repo == "Flatpak":
                cmd = ["flatpak", "install", "-y", "flathub", target]
            elif pkg.repo == "AUR":
                if not self.helper:
                    QMessageBox.warning(
                        self,
                        "AUR Helper Required",
                        "Neither paru nor yay was detected on PATH. Install yay or paru to build AUR packages.",
                    )
                    return
                cmd = [self.helper, "-S", "--noconfirm", "--needed", "--sudo", "/usr/bin/pkexec", pkg.name]
            else:
                bundle = resolve_install_bundle(pkg)
                cmd = ["pkexec", "pacman", "-S", "--noconfirm", "--needed", *bundle]
            self._run_command(cmd, f"Install {pkg.name}", pkg_name=pkg.name)

    def _run_system_upgrade(self):
        base = f"{self.helper} -Syu --noconfirm --sudo /usr/bin/pkexec" if self.helper else "pkexec pacman -Syu --noconfirm"
        if has_flatpak():
            cmd = ["bash", "-c", f"{base} && flatpak update -y"]
        else:
            cmd = [self.helper, "-Syu", "--noconfirm", "--sudo", "/usr/bin/pkexec"] if self.helper else ["pkexec", "pacman", "-Syu", "--noconfirm"]
        self._run_command(cmd, "System Upgrade")

    def _remove_orphans(self):
        cmd = ["pkexec", "bash", "-c", "pacman -Qtdq | pacman -Rns --noconfirm -"]
        self._run_command(cmd, "Remove Orphans")

    def _load_updates_view(self):
        self.updates_list.clear()
        self.upgrade_all_btn.hide()
        self.updates_summary.setText("Checking official repositories and AUR for updates...")
        self.status_label.setText("Checking for updates...")
        worker = UpdatesWorker()
        worker.updates_ready.connect(self._on_updates_ready)
        self._track_worker(worker)

    def _on_updates_ready(self, pkgs: list[PackageInfo]):
        self._update_packages = pkgs
        self.updates_list.clear()
        fp_tag = " + flatpak" if has_flatpak() else ""
        helper_text = (f"{self.helper}" if self.helper else "pacman") + fp_tag
        if not pkgs:
            self.updates_summary.setText("System is up to date.")
            self.upgrade_all_btn.hide()
            self.status_label.setText(f"Ready — {helper_text}")
            return

        self.updates_summary.setText(f"{len(pkgs)} updates available")
        self.upgrade_all_btn.show()
        self.status_label.setText(f"{len(pkgs)} updates available — {helper_text}")

        for pkg in pkgs[:MAX_VISIBLE_CARDS]:
            item = QListWidgetItem(f"  {pkg.name}   ({pkg.version})   [{pkg.repo}]")
            item.setSizeHint(QSize(0, 44))
            self.updates_list.addItem(item)

    def _run_command(self, cmd: list[str], title: str, pkg_name: str = ""):
        self._active_pkg_op = pkg_name
        self.global_progress.setValue(5)
        self.global_progress.setFormat("5%")
        self.global_progress.show()

        if pkg_name and pkg_name in self._card_widgets:
            self._card_widgets[pkg_name].set_progress(5, "Starting...")
        if self.selected_pkg and self.selected_pkg.name == pkg_name:
            self.detail_action_btn.hide()
            self.detail_progress.setValue(5)
            self.detail_progress.setFormat("Starting...")
            self.detail_progress.show()

        worker = CommandWorker(cmd, title, pkg_key=pkg_name)
        worker.log_line.connect(self.console_box.appendPlainText)
        worker.progress_changed.connect(self._on_progress_changed)
        worker.finished.connect(self._on_command_finished)
        self._track_worker(worker)

    def _on_progress_changed(self, pkg_name: str, pct: int, label: str):
        self.status_label.setText(label)
        self.global_progress.setValue(pct)
        self.global_progress.setFormat(f"{pct}%")
        if pkg_name and pkg_name in self._card_widgets:
            self._card_widgets[pkg_name].set_progress(pct, label)
        if self.selected_pkg and self.selected_pkg.name == pkg_name:
            self.detail_progress.setValue(pct)
            self.detail_progress.setFormat(label)

    def _on_command_finished(self, pkg_name: str, success: bool, msg: str):
        self._active_pkg_op = ""
        self.global_progress.hide()
        self.status_label.setText(msg)

        if pkg_name and pkg_name in self._card_widgets:
            was_installed = self._card_widgets[pkg_name].pkg.installed
            new_state = (not was_installed) if success else was_installed
            self._card_widgets[pkg_name].clear_progress(new_state)

        if self.selected_pkg and self.selected_pkg.name == pkg_name:
            self.detail_progress.hide()
            if success:
                self.selected_pkg.installed = not self.selected_pkg.installed
            self._populate_detail(self.selected_pkg)

        if not success:
            QMessageBox.warning(self, "Operation Failed", f"{msg}\n\nClick 'Logs' in the bottom bar to inspect details.")
