from PyQt6.QtCore import Qt, QSize, QThread, QTimer
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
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
    QSplitter,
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
)
from pacstore.brand import BrandConfig
from pacstore.icons import IconResolver


MAX_VISIBLE_ROWS = 80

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
#Sidebar QPushButton {
    text-align: left;
    padding: 10px 14px;
    border: 1px solid transparent;
    border-radius: 7px;
    color: #9fa8b2;
    background: transparent;
    font-weight: 500;
}
#Sidebar QPushButton:hover {
    background-color: #1a1d21;
    color: #ffffff;
}
#Sidebar QPushButton[active="true"] {
    background-color: #1f2429;
    border: 1px solid #2f363e;
    color: #ffffff;
    font-weight: 600;
}
#SearchBox {
    background-color: #1b1e22;
    border: 1px solid #2e343b;
    border-radius: 8px;
    padding: 10px 14px;
    color: #ffffff;
    font-size: 14px;
}
#SearchBox:focus {
    border: 1px solid #4c8ed9;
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
QListWidget {
    background-color: #141618;
    border: none;
    outline: none;
}
QListWidget::item {
    background-color: #191c20;
    border: 1px solid #24282e;
    border-radius: 8px;
    margin-bottom: 6px;
}
QListWidget::item:hover {
    background-color: #1e2227;
    border: 1px solid #323841;
}
QListWidget::item:selected {
    background-color: #20252b;
    border: 1px solid #4c8ed9;
}
#DetailPane {
    background-color: #111315;
    border-left: 1px solid #24282d;
}
#MetaCard {
    background-color: #181b1f;
    border: 1px solid #252a30;
    border-radius: 8px;
}
QPushButton#ActionBtn {
    background-color: #2563eb;
    border: 1px solid #3b82f6;
    border-radius: 6px;
    padding: 7px 15px;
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
#RepoOfficial {
    background-color: #172638;
    border: 1px solid #274466;
    border-radius: 4px;
    padding: 1px 7px;
    color: #7ab4f5;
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
"""


class PackageRowWidget(QWidget):
    def __init__(self, pkg: PackageInfo, icon_resolver: IconResolver, on_action):
        super().__init__()
        self.pkg = pkg
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 11, 14, 11)
        layout.setSpacing(13)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(40, 40)
        icon_lbl.setStyleSheet("background: transparent;")
        icon_lbl.setPixmap(icon_resolver.resolve(pkg.name, pkg.description).pixmap(40, 40))
        layout.addWidget(icon_lbl)

        text_col = QVBoxLayout()
        text_col.setSpacing(4)

        top_line = QHBoxLayout()
        top_line.setSpacing(8)
        title_lbl = QLabel(f"<b>{pkg.name}</b>")
        title_lbl.setStyleSheet("font-size: 14px; color: #ffffff; background: transparent;")

        repo_badge = QLabel(pkg.repo)
        repo_badge.setObjectName("RepoAur" if pkg.repo == "AUR" else "RepoOfficial")

        ver_lbl = QLabel(pkg.version)
        ver_lbl.setStyleSheet("color: #7c858e; font-size: 11px; background: transparent;")

        top_line.addWidget(title_lbl)
        top_line.addWidget(repo_badge)
        top_line.addWidget(ver_lbl)
        top_line.addStretch()
        text_col.addLayout(top_line)

        desc_lbl = QLabel(pkg.description or "No description available")
        desc_lbl.setStyleSheet("color: #a6b0ba; font-size: 12px; background: transparent;")
        desc_lbl.setWordWrap(False)
        text_col.addWidget(desc_lbl)

        layout.addLayout(text_col, stretch=1)

        # Right side: either Action Button OR inline Progress Bar
        self.action_btn = QPushButton("Remove" if pkg.installed else "Install")
        self.action_btn.setObjectName("RemoveBtn" if pkg.installed else "ActionBtn")
        self.action_btn.setFixedWidth(96)
        self.action_btn.clicked.connect(lambda: on_action(pkg))
        layout.addWidget(self.action_btn)

        self.row_progress = QProgressBar()
        self.row_progress.setRange(0, 100)
        self.row_progress.setFixedWidth(135)
        self.row_progress.setFixedHeight(22)
        self.row_progress.hide()
        layout.addWidget(self.row_progress)

    def set_progress(self, pct: int, label: str):
        self.action_btn.hide()
        self.row_progress.setValue(pct)
        self.row_progress.setFormat(label)
        self.row_progress.show()

    def clear_progress(self, installed: bool):
        self.row_progress.hide()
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
        self._displayed_packages: list[PackageInfo] = []
        self._row_widgets: dict[str, PackageRowWidget] = {}
        self._update_packages: list[PackageInfo] = []
        self.current_filter = "All"
        self.selected_pkg: PackageInfo | None = None
        self._workers: set[QThread] = set()
        self._search_seq = 0
        self._active_pkg_op: str = ""

        self.setWindowTitle(brand.app_name)
        self.resize(1240, 760)
        self.setStyleSheet(STYLESHEET)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(260)
        self._search_timer.timeout.connect(self._run_search)

        self._build_ui()
        QTimer.singleShot(50, self._load_featured_view)

    def _track_worker(self, worker: QThread):
        self._workers.add(worker)
        worker.finished.connect(lambda *_args, w=worker: self._release_worker(w))
        worker.start()

    def _release_worker(self, worker: QThread):
        self._workers.discard(worker)
        worker.deleteLater()

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        outer.addWidget(splitter, stretch=1)

        # Left Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(225)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(14, 18, 14, 14)
        sb_layout.setSpacing(6)

        brand_title = QLabel(self.brand.app_name)
        brand_title.setObjectName("BrandTitle")
        brand_sub = QLabel(self.brand.subtitle)
        brand_sub.setObjectName("BrandSub")
        sb_layout.addWidget(brand_title)
        sb_layout.addWidget(brand_sub)
        sb_layout.addSpacing(14)

        self.nav_buttons: dict[str, QPushButton] = {}
        for label in ("Explore", "Updates", "Installed", "Maintenance"):
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, name=label: self._on_nav_clicked(name))
            sb_layout.addWidget(btn)
            self.nav_buttons[label] = btn
        sb_layout.addStretch()
        splitter.addWidget(sidebar)

        # Center Workspace
        center = QWidget()
        c_layout = QVBoxLayout(center)
        c_layout.setContentsMargins(18, 16, 18, 10)
        c_layout.setSpacing(12)

        search_row = QHBoxLayout()
        search_row.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchBox")
        self.search_input.setPlaceholderText("Search official Arch repositories and AUR...")
        self.search_input.textChanged.connect(self._on_search_text_changed)
        self.search_input.returnPressed.connect(self._run_search_now)
        self.search_btn = QPushButton("Search")
        self.search_btn.setObjectName("SecondaryBtn")
        self.search_btn.clicked.connect(self._run_search_now)
        search_row.addWidget(self.search_input, stretch=1)
        search_row.addWidget(self.search_btn)
        c_layout.addLayout(search_row)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(6)
        self.filter_buttons: dict[str, QPushButton] = {}
        for f_name in ("All", "Official", "AUR", "Installed"):
            f_btn = QPushButton(f_name)
            f_btn.setObjectName("FilterPill")
            f_btn.clicked.connect(lambda _, fn=f_name: self._set_filter(fn))
            filter_row.addWidget(f_btn)
            self.filter_buttons[f_name] = f_btn
        filter_row.addStretch()
        self.feed_heading = QLabel("Featured Software")
        self.feed_heading.setStyleSheet("color: #7d8690; font-size: 12px; font-weight: 600;")
        filter_row.addWidget(self.feed_heading)
        c_layout.addLayout(filter_row)

        self.pkg_list = QListWidget()
        self.pkg_list.currentRowChanged.connect(self._on_row_selected)
        c_layout.addWidget(self.pkg_list, stretch=1)

        # Maintenance Panel
        self.maint_panel = QWidget()
        m_layout = QVBoxLayout(self.maint_panel)
        m_layout.setContentsMargins(0, 6, 0, 6)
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
            cl.setContentsMargins(16, 14, 16, 14)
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
        self.maint_panel.hide()
        c_layout.addWidget(self.maint_panel, stretch=1)

        # Updates View Panel
        self.updates_panel = QWidget()
        u_layout = QVBoxLayout(self.updates_panel)
        u_layout.setContentsMargins(0, 6, 0, 6)
        u_layout.setSpacing(10)

        u_header = QHBoxLayout()
        self.updates_summary = QLabel("Checking for updates...")
        self.updates_summary.setStyleSheet("color: #e8ecf0; font-weight: 600; font-size: 14px;")
        self.upgrade_all_btn = QPushButton("Upgrade All")
        self.upgrade_all_btn.setObjectName("ActionBtn")
        self.upgrade_all_btn.clicked.connect(self._run_system_upgrade)
        self.upgrade_all_btn.hide()
        u_header.addWidget(self.updates_summary)
        u_header.addStretch()
        u_header.addWidget(self.upgrade_all_btn)
        u_layout.addLayout(u_header)

        self.updates_list = QListWidget()
        self.updates_list.currentRowChanged.connect(self._on_update_row_selected)
        u_layout.addWidget(self.updates_list, stretch=1)

        self.updates_panel.hide()
        c_layout.addWidget(self.updates_panel, stretch=1)

        splitter.addWidget(center)

        # Right Detail Pane
        detail = QFrame()
        detail.setObjectName("DetailPane")
        detail.setFixedWidth(330)
        d_layout = QVBoxLayout(detail)
        d_layout.setContentsMargins(18, 18, 18, 18)
        d_layout.setSpacing(12)

        top_d = QHBoxLayout()
        top_d.setSpacing(10)
        self.detail_icon = QLabel()
        self.detail_icon.setFixedSize(40, 40)
        self.detail_title = QLabel("Package Inspector")
        self.detail_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #ffffff;")
        self.detail_repo = QLabel("")
        self.detail_repo.setObjectName("RepoOfficial")
        self.detail_repo.hide()
        top_d.addWidget(self.detail_icon)
        top_d.addWidget(self.detail_title)
        top_d.addWidget(self.detail_repo)
        top_d.addStretch()
        d_layout.addLayout(top_d)

        self.detail_desc = QLabel("Select any package from the feed to inspect version, dependencies, and source PKGBUILD.")
        self.detail_desc.setWordWrap(True)
        self.detail_desc.setStyleSheet("color: #a6b0ba; line-height: 1.4;")
        d_layout.addWidget(self.detail_desc)

        self.detail_action_btn = QPushButton("Install")
        self.detail_action_btn.setObjectName("ActionBtn")
        self.detail_action_btn.hide()
        self.detail_action_btn.clicked.connect(
            lambda: self._handle_pkg_action(self.selected_pkg) if self.selected_pkg else None
        )
        d_layout.addWidget(self.detail_action_btn)

        self.detail_progress = QProgressBar()
        self.detail_progress.setRange(0, 100)
        self.detail_progress.setFixedHeight(22)
        self.detail_progress.hide()
        d_layout.addWidget(self.detail_progress)

        meta_card = QFrame()
        meta_card.setObjectName("MetaCard")
        mc_layout = QVBoxLayout(meta_card)
        mc_layout.setContentsMargins(12, 12, 12, 12)
        self.detail_meta = QLabel("No package selected.")
        self.detail_meta.setWordWrap(True)
        self.detail_meta.setOpenExternalLinks(True)
        self.detail_meta.setStyleSheet("color: #cfd6dd; line-height: 1.5; background: transparent;")
        mc_layout.addWidget(self.detail_meta)
        d_layout.addWidget(meta_card)

        self.detail_deps = QLabel("")
        self.detail_deps.setWordWrap(True)
        self.detail_deps.setStyleSheet("color: #8f99a3; font-size: 12px; line-height: 1.4;")
        d_layout.addWidget(self.detail_deps)

        d_layout.addStretch()

        self.pkgbuild_btn = QPushButton("View PKGBUILD")
        self.pkgbuild_btn.setObjectName("SecondaryBtn")
        self.pkgbuild_btn.hide()
        self.pkgbuild_btn.clicked.connect(self._open_pkgbuild)
        d_layout.addWidget(self.pkgbuild_btn)

        splitter.addWidget(detail)
        splitter.setSizes([205, 705, 330])

        # Hidden Build Logs Drawer (only opens if user clicks "Logs")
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

        helper_text = f"{self.helper} detected" if self.helper else "pacman mode"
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
        self.feed_heading.setText("Featured Software")
        worker = FeaturedWorker()
        worker.ready.connect(self._on_featured_ready)
        self._track_worker(worker)
        self.search_input.setFocus()

    def _on_featured_ready(self, pkgs: list[PackageInfo]):
        if self.search_input.text().strip():
            return
        self.all_packages = pkgs
        self._render_list()

    def _set_active_nav(self, active_name: str):
        for name, btn in self.nav_buttons.items():
            btn.setProperty("active", name == active_name)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _on_nav_clicked(self, name: str):
        self._set_active_nav(name)
        is_maint = name == "Maintenance"
        is_updates = name == "Updates"
        show_search_list = not is_maint and not is_updates

        self.maint_panel.setVisible(is_maint)
        self.updates_panel.setVisible(is_updates)
        self.pkg_list.setVisible(show_search_list)
        self.search_input.setVisible(show_search_list)
        self.search_btn.setVisible(show_search_list)
        self.feed_heading.setVisible(show_search_list)
        for fb in self.filter_buttons.values():
            fb.setVisible(show_search_list)

        if name == "Explore":
            self._set_filter("All")
            self.search_input.setFocus()
            if self.search_input.text().strip():
                self._run_search_now()
            else:
                self._load_featured_view()
        elif name == "Installed":
            self.search_input.clear()
            self.feed_heading.setText("Installed Applications")
            self._load_installed_view_async()
        elif name == "Updates":
            self._load_updates_view()

    def _set_filter(self, filter_name: str):
        self.current_filter = filter_name
        for name, btn in self.filter_buttons.items():
            btn.setProperty("active", name == filter_name)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if self.all_packages:
            self._render_list()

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
        self.status_label.setText("Loading installed packages...")
        self.pkg_list.clear()
        item = QListWidgetItem("  Loading installed packages...")
        item.setSizeHint(QSize(0, 44))
        self.pkg_list.addItem(item)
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
        self.pkg_list.clear()
        item = QListWidgetItem(f"  Searching '{query}' across official repos & AUR...")
        item.setSizeHint(QSize(0, 44))
        self.pkg_list.addItem(item)
        worker = SearchWorker(query)
        worker.results_ready.connect(lambda pkgs, err, s=seq: self._on_search_results(pkgs, err, s))
        self._track_worker(worker)

    def _on_search_results(self, pkgs: list[PackageInfo], errors: str, seq: int):
        if seq != self._search_seq:
            return
        self.all_packages = pkgs
        self._render_list()
        shown = len(self._displayed_packages)
        total = len(pkgs)
        suffix = f" (showing top {shown} of {total})" if total > shown else ""
        if errors:
            self.status_label.setText(f"Found {total} packages{suffix} ({errors})")
        else:
            self.status_label.setText(f"Found {total} packages{suffix}")

    def _render_list(self):
        self.pkg_list.setUpdatesEnabled(False)
        self.pkg_list.clear()
        self._row_widgets.clear()
        filtered = []
        for p in self.all_packages:
            if self.current_filter == "Official" and p.repo == "AUR":
                continue
            if self.current_filter == "AUR" and p.repo != "AUR":
                continue
            if self.current_filter == "Installed" and not p.installed:
                continue
            filtered.append(p)
            if len(filtered) >= MAX_VISIBLE_ROWS:
                break

        self._displayed_packages = filtered
        if not filtered:
            item = QListWidgetItem("  No matching packages found.")
            item.setSizeHint(QSize(0, 44))
            self.pkg_list.addItem(item)
            self.pkg_list.setUpdatesEnabled(True)
            return

        for pkg in filtered:
            item = QListWidgetItem(self.pkg_list)
            row = PackageRowWidget(pkg, self.icons, self._handle_pkg_action)
            item.setSizeHint(QSize(0, 72))
            self.pkg_list.addItem(item)
            self.pkg_list.setItemWidget(item, row)
            self._row_widgets[pkg.name] = row

        self.pkg_list.setUpdatesEnabled(True)
        self.pkg_list.setCurrentRow(0)

    def _on_row_selected(self, row: int):
        if row < 0 or row >= len(self._displayed_packages):
            return
        pkg = self._displayed_packages[row]
        self.selected_pkg = pkg
        self._populate_detail(pkg)
        worker = DetailWorker(pkg)
        worker.detail_ready.connect(self._populate_detail)
        self._track_worker(worker)

    def _populate_detail(self, pkg: PackageInfo):
        if not self.selected_pkg or self.selected_pkg.name != pkg.name:
            return
        self.detail_icon.setPixmap(self.icons.resolve(pkg.name, pkg.description).pixmap(40, 40))
        self.detail_title.setText(pkg.name)
        self.detail_repo.setText(pkg.repo)
        self.detail_repo.setObjectName("RepoAur" if pkg.repo == "AUR" else "RepoOfficial")
        self.detail_repo.style().unpolish(self.detail_repo)
        self.detail_repo.style().polish(self.detail_repo)
        self.detail_repo.show()
        self.detail_desc.setText(pkg.description)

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

        lines = [f"<b>Version:</b> {pkg.version}"]
        if pkg.size:
            lines.append(f"<b>Size:</b> {pkg.size}")
        if pkg.licenses:
            lines.append(f"<b>License:</b> {pkg.licenses}")
        if pkg.url:
            lines.append(f"<b>URL:</b> <a style='color:#60a5fa;' href='{pkg.url}'>{pkg.url}</a>")
        if pkg.maintainer:
            lines.append(f"<b>Maintainer:</b> {pkg.maintainer}")
        self.detail_meta.setText("<br>".join(lines))

        if pkg.depends:
            self.detail_deps.setText(f"<b>Dependencies ({len(pkg.depends)}):</b><br>{', '.join(pkg.depends[:20])}")
        else:
            self.detail_deps.setText("")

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
        if pkg.installed:
            reply = QMessageBox.question(
                self,
                "Remove Package",
                f"Remove {pkg.name} and unneeded dependencies?",
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._run_command(
                    ["pkexec", "pacman", "-Rns", "--noconfirm", pkg.name],
                    f"Remove {pkg.name}",
                    pkg_name=pkg.name,
                )
        else:
            if pkg.repo == "AUR":
                if not self.helper:
                    QMessageBox.warning(
                        self,
                        "AUR Helper Required",
                        "Neither paru nor yay was detected on PATH. Install yay or paru to build AUR packages.",
                    )
                    return
                cmd = [self.helper, "-S", "--noconfirm", "--needed", "--sudo", "/usr/bin/pkexec", pkg.name]
            else:
                cmd = ["pkexec", "pacman", "-S", "--noconfirm", "--needed", pkg.name]
            self._run_command(cmd, f"Install {pkg.name}", pkg_name=pkg.name)

    def _run_system_upgrade(self):
        if self.helper:
            cmd = [self.helper, "-Syu", "--noconfirm", "--sudo", "/usr/bin/pkexec"]
        else:
            cmd = ["pkexec", "pacman", "-Syu", "--noconfirm"]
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
        helper_text = f"{self.helper} detected" if self.helper else "pacman mode"
        if not pkgs:
            self.updates_summary.setText("System is up to date.")
            self.upgrade_all_btn.hide()
            self.status_label.setText(f"Ready — {helper_text}")
            return

        self.updates_summary.setText(f"{len(pkgs)} updates available")
        self.upgrade_all_btn.show()
        self.status_label.setText(f"{len(pkgs)} updates available — {helper_text}")

        for pkg in pkgs[:MAX_VISIBLE_ROWS]:
            item = QListWidgetItem(self.updates_list)
            row = PackageRowWidget(pkg, self.icons, self._handle_update_item_action)
            item.setSizeHint(QSize(0, 72))
            self.updates_list.addItem(item)
            self.updates_list.setItemWidget(item, row)

        self.updates_list.setCurrentRow(0)

    def _on_update_row_selected(self, row: int):
        if row < 0 or row >= len(self._update_packages):
            return
        pkg = self._update_packages[row]
        self.selected_pkg = pkg
        self._populate_detail(pkg)

    def _handle_update_item_action(self, pkg: PackageInfo):
        if pkg.repo == "AUR":
            if not self.helper:
                QMessageBox.warning(self, "AUR Helper Required", "Neither paru nor yay was detected on PATH.")
                return
            cmd = [self.helper, "-S", "--noconfirm", "--sudo", "/usr/bin/pkexec", pkg.name]
        else:
            cmd = ["pkexec", "pacman", "-S", "--noconfirm", pkg.name]
        self._run_command(cmd, f"Update {pkg.name}", pkg_name=pkg.name)

    def _run_command(self, cmd: list[str], title: str, pkg_name: str = ""):
        self._active_pkg_op = pkg_name
        self.global_progress.setValue(5)
        self.global_progress.setFormat("5%")
        self.global_progress.show()

        if pkg_name and pkg_name in self._row_widgets:
            self._row_widgets[pkg_name].set_progress(5, "Starting...")
        if self.selected_pkg and self.selected_pkg.name == pkg_name:
            self.detail_action_btn.hide()
            self.detail_progress.setValue(5)
            self.detail_progress.setFormat("Starting...")
            self.detail_progress.show()

        worker = CommandWorker(cmd, title, pkg_name=pkg_name)
        worker.log_line.connect(self.console_box.appendPlainText)
        worker.progress_changed.connect(self._on_progress_changed)
        worker.finished.connect(self._on_command_finished)
        self._track_worker(worker)

    def _on_progress_changed(self, pkg_name: str, pct: int, label: str):
        self.status_label.setText(label)
        self.global_progress.setValue(pct)
        self.global_progress.setFormat(f"{pct}%")
        if pkg_name and pkg_name in self._row_widgets:
            self._row_widgets[pkg_name].set_progress(pct, label)
        if self.selected_pkg and self.selected_pkg.name == pkg_name:
            self.detail_progress.setValue(pct)
            self.detail_progress.setFormat(label)

    def _on_command_finished(self, pkg_name: str, success: bool, msg: str):
        self._active_pkg_op = ""
        self.global_progress.hide()
        self.status_label.setText(msg)

        if pkg_name and pkg_name in self._row_widgets:
            was_installed = self._row_widgets[pkg_name].pkg.installed
            new_state = (not was_installed) if success else was_installed
            self._row_widgets[pkg_name].clear_progress(new_state)

        if self.selected_pkg and self.selected_pkg.name == pkg_name:
            self.detail_progress.hide()
            if success:
                self.selected_pkg.installed = not self.selected_pkg.installed
            self._populate_detail(self.selected_pkg)

        if not success:
            QMessageBox.warning(self, "Operation Failed", f"{msg}\n\nClick 'Logs' in the bottom bar to inspect details.")
