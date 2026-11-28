from PyQt6.QtCore import Qt, QSize, QTimer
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
    PackageInfo,
    PkgbuildWorker,
    SearchWorker,
    UpdatesWorker,
    detect_helper,
    get_explicit_installed,
)
from pacstore.brand import BrandConfig
from pacstore.icons import IconResolver


STYLESHEET = """
QMainWindow, QWidget {
    background-color: #181a1b;
    color: #e6e8eb;
    font-family: "Noto Sans", "Inter", sans-serif;
    font-size: 13px;
}
#Sidebar {
    background-color: #141617;
    border-right: 1px solid #2b2f33;
}
#Sidebar QPushButton {
    text-align: left;
    padding: 10px 14px;
    border: none;
    border-radius: 6px;
    color: #b4bcc4;
    background: transparent;
    font-weight: 500;
}
#Sidebar QPushButton:hover {
    background-color: #202326;
    color: #ffffff;
}
#Sidebar QPushButton[active="true"] {
    background-color: #25292d;
    color: #ffffff;
    font-weight: 600;
}
#SearchBox {
    background-color: #202326;
    border: 1px solid #32373c;
    border-radius: 6px;
    padding: 8px 12px;
    color: #ffffff;
    font-size: 14px;
}
#SearchBox:focus {
    border: 1px solid #5294e2;
}
QPushButton#FilterPill {
    background-color: #202326;
    border: 1px solid #2e3338;
    border-radius: 5px;
    padding: 4px 12px;
    color: #aeb6be;
}
QPushButton#FilterPill[active="true"] {
    background-color: #32373d;
    border: 1px solid #4a5159;
    color: #ffffff;
    font-weight: 600;
}
QListWidget {
    background-color: #181a1b;
    border: none;
    outline: none;
}
QListWidget::item {
    border-bottom: 1px solid #24282b;
    padding: 0px;
}
QListWidget::item:selected {
    background-color: #202428;
}
#DetailPane {
    background-color: #1b1e20;
    border-left: 1px solid #2b2f33;
}
QPushButton#ActionBtn {
    background-color: #2a2f34;
    border: 1px solid #3c4248;
    border-radius: 5px;
    padding: 6px 14px;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#ActionBtn:hover {
    background-color: #353b42;
}
QPushButton#RemoveBtn {
    background-color: #2c2022;
    border: 1px solid #4d2e32;
    border-radius: 5px;
    padding: 6px 14px;
    color: #f08a94;
    font-weight: 600;
}
QPushButton#RemoveBtn:hover {
    background-color: #3b2629;
}
#Badge {
    background-color: #262a2e;
    border: 1px solid #34393e;
    border-radius: 4px;
    padding: 1px 6px;
    color: #9aa4ae;
    font-size: 11px;
}
#StatusBar {
    background-color: #141617;
    border-top: 1px solid #2b2f33;
}
#ConsoleLog {
    background-color: #111314;
    border-top: 1px solid #2b2f33;
    color: #cfd6dd;
    font-family: "Monospace";
    font-size: 12px;
}
"""


class PackageRowWidget(QWidget):
    def __init__(self, pkg: PackageInfo, icon_resolver: IconResolver, on_action):
        super().__init__()
        self.pkg = pkg
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setPixmap(icon_resolver.resolve(pkg.name, pkg.description).pixmap(36, 36))
        layout.addWidget(icon_lbl)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        title_lbl = QLabel(f"<b>{pkg.name}</b>")
        title_lbl.setStyleSheet("font-size: 14px; color: #ffffff; background: transparent;")
        text_col.addWidget(title_lbl)

        desc_lbl = QLabel(pkg.description or "No description available")
        desc_lbl.setStyleSheet("color: #aeb6be; font-size: 12px; background: transparent;")
        desc_lbl.setWordWrap(False)
        text_col.addWidget(desc_lbl)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(6)
        ver_lbl = QLabel(pkg.version)
        ver_lbl.setStyleSheet("color: #7c858e; font-size: 11px; background: transparent;")
        repo_badge = QLabel(pkg.repo)
        repo_badge.setObjectName("Badge")
        meta_row.addWidget(ver_lbl)
        meta_row.addWidget(repo_badge)
        meta_row.addStretch()
        text_col.addLayout(meta_row)

        layout.addLayout(text_col, stretch=1)

        btn = QPushButton("Installed" if pkg.installed else "Install")
        btn.setObjectName("RemoveBtn" if pkg.installed else "ActionBtn")
        btn.setFixedWidth(92)
        btn.clicked.connect(lambda: on_action(pkg))
        layout.addWidget(btn)


class PkgbuildDialog(QDialog):
    def __init__(self, pkg_name: str, content: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"PKGBUILD — {pkg_name}")
        self.resize(680, 520)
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
        self.current_filter = "All"
        self.selected_pkg: PackageInfo | None = None
        self._workers: list = []

        self.setWindowTitle(brand.app_name)
        self.resize(1220, 740)
        self.setStyleSheet(STYLESHEET)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(300)
        self._search_timer.timeout.connect(self._run_search)

        self._build_ui()
        self._load_installed_view()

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
        sidebar.setFixedWidth(185)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(10, 14, 10, 14)
        sb_layout.setSpacing(4)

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
        c_layout.setContentsMargins(16, 14, 16, 8)
        c_layout.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchBox")
        self.search_input.setPlaceholderText("Search official repositories and AUR...")
        self.search_input.textChanged.connect(lambda: self._search_timer.start())
        c_layout.addWidget(self.search_input)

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
        c_layout.addLayout(filter_row)

        self.pkg_list = QListWidget()
        self.pkg_list.currentRowChanged.connect(self._on_row_selected)
        c_layout.addWidget(self.pkg_list, stretch=1)

        # Maintenance Panel (hidden unless Maintenance tab selected)
        self.maint_panel = QWidget()
        m_layout = QVBoxLayout(self.maint_panel)
        m_layout.setContentsMargins(0, 10, 0, 10)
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
            card.setStyleSheet("background-color: #202326; border: 1px solid #2e3338; border-radius: 6px;")
            cl = QHBoxLayout(card)
            cl.setContentsMargins(14, 12, 14, 12)
            tl = QVBoxLayout()
            t1 = QLabel(f"<b>{title}</b>")
            t2 = QLabel(desc)
            t2.setStyleSheet("color: #9aa4ae; font-size: 12px;")
            tl.addWidget(t1)
            tl.addWidget(t2)
            cl.addLayout(tl, stretch=1)
            run_b = QPushButton("Run")
            run_b.setObjectName("ActionBtn")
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
        u_layout.setSpacing(8)

        u_header = QHBoxLayout()
        self.updates_summary = QLabel("Checking for updates...")
        self.updates_summary.setStyleSheet("color: #cfd6dd; font-weight: 600;")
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
        detail.setFixedWidth(310)
        d_layout = QVBoxLayout(detail)
        d_layout.setContentsMargins(16, 16, 16, 16)
        d_layout.setSpacing(10)

        top_d = QHBoxLayout()
        self.detail_icon = QLabel()
        self.detail_icon.setFixedSize(36, 36)
        self.detail_title = QLabel("Select a package")
        self.detail_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #ffffff;")
        self.detail_repo = QLabel("")
        self.detail_repo.setObjectName("Badge")
        top_d.addWidget(self.detail_icon)
        top_d.addWidget(self.detail_title)
        top_d.addWidget(self.detail_repo)
        top_d.addStretch()
        d_layout.addLayout(top_d)

        self.detail_desc = QLabel("Browse or search packages on the left to inspect metadata.")
        self.detail_desc.setWordWrap(True)
        self.detail_desc.setStyleSheet("color: #b4bcc4;")
        d_layout.addWidget(self.detail_desc)

        self.detail_meta = QLabel("")
        self.detail_meta.setWordWrap(True)
        self.detail_meta.setOpenExternalLinks(True)
        self.detail_meta.setStyleSheet("color: #cfd6dd; line-height: 1.4;")
        d_layout.addWidget(self.detail_meta)

        self.detail_deps = QLabel("")
        self.detail_deps.setWordWrap(True)
        self.detail_deps.setStyleSheet("color: #9aa4ae; font-size: 12px;")
        d_layout.addWidget(self.detail_deps)

        d_layout.addStretch()

        self.pkgbuild_btn = QPushButton("View PKGBUILD")
        self.pkgbuild_btn.setObjectName("ActionBtn")
        self.pkgbuild_btn.hide()
        self.pkgbuild_btn.clicked.connect(self._open_pkgbuild)
        d_layout.addWidget(self.pkgbuild_btn)

        splitter.addWidget(detail)
        splitter.setSizes([185, 725, 310])

        # Collapsible Console Drawer
        self.console_box = QPlainTextEdit()
        self.console_box.setObjectName("ConsoleLog")
        self.console_box.setReadOnly(True)
        self.console_box.setFixedHeight(160)
        self.console_box.hide()
        outer.addWidget(self.console_box)

        # Bottom Status Bar
        status_bar = QFrame()
        status_bar.setObjectName("StatusBar")
        status_bar.setFixedHeight(32)
        st_layout = QHBoxLayout(status_bar)
        st_layout.setContentsMargins(12, 0, 12, 0)

        helper_text = f"{self.helper} detected" if self.helper else "pacman mode (no AUR helper)"
        self.status_label = QLabel(f"Ready - {helper_text}")
        self.status_label.setStyleSheet("color: #9aa4ae; font-size: 12px;")
        st_layout.addWidget(self.status_label)

        st_layout.addStretch()

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(140)
        self.progress_bar.setFixedHeight(10)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()
        st_layout.addWidget(self.progress_bar)

        self.console_toggle = QPushButton("Console")
        self.console_toggle.setStyleSheet("border: none; color: #9aa4ae; font-size: 12px;")
        self.console_toggle.clicked.connect(
            lambda: self.console_box.setVisible(not self.console_box.isVisible())
        )
        st_layout.addWidget(self.console_toggle)

        outer.addWidget(status_bar)

        self._set_active_nav("Explore")
        self._set_filter("All")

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
        for fb in self.filter_buttons.values():
            fb.setVisible(show_search_list)

        if name == "Explore":
            self._set_filter("All")
            if self.search_input.text().strip():
                self._run_search()
        elif name == "Installed":
            self.search_input.clear()
            self._load_installed_view()
        elif name == "Updates":
            self._load_updates_view()

    def _set_filter(self, filter_name: str):
        self.current_filter = filter_name
        for name, btn in self.filter_buttons.items():
            btn.setProperty("active", name == filter_name)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._render_list()

    def _load_installed_view(self):
        self.status_label.setText("Loading installed packages...")
        self.all_packages = get_explicit_installed()
        self._render_list()
        helper_text = f"{self.helper} detected" if self.helper else "pacman mode"
        self.status_label.setText(f"Ready - {helper_text}")

    def _run_search(self):
        query = self.search_input.text().strip()
        self.status_label.setText(f"Searching '{query}'..." if query else "Loading installed...")
        worker = SearchWorker(query)
        worker.results_ready.connect(self._on_search_results)
        self._workers.append(worker)
        worker.start()

    def _on_search_results(self, pkgs: list[PackageInfo]):
        self.all_packages = pkgs
        self._render_list()
        self.status_label.setText(f"Found {len(pkgs)} packages")

    def _render_list(self):
        self.pkg_list.clear()
        filtered = []
        for p in self.all_packages:
            if self.current_filter == "Official" and p.repo == "AUR":
                continue
            if self.current_filter == "AUR" and p.repo != "AUR":
                continue
            if self.current_filter == "Installed" and not p.installed:
                continue
            filtered.append(p)

        self._displayed_packages = filtered
        for pkg in filtered:
            item = QListWidgetItem(self.pkg_list)
            row = PackageRowWidget(pkg, self.icons, self._handle_pkg_action)
            item.setSizeHint(QSize(0, 68))
            self.pkg_list.addItem(item)
            self.pkg_list.setItemWidget(item, row)

        if filtered:
            self.pkg_list.setCurrentRow(0)

    def _on_row_selected(self, row: int):
        if row < 0 or row >= len(getattr(self, "_displayed_packages", [])):
            return
        pkg = self._displayed_packages[row]
        self.selected_pkg = pkg
        self._populate_detail(pkg)
        worker = DetailWorker(pkg)
        worker.detail_ready.connect(self._populate_detail)
        self._workers.append(worker)
        worker.start()

    def _populate_detail(self, pkg: PackageInfo):
        if not self.selected_pkg or self.selected_pkg.name != pkg.name:
            return
        self.detail_icon.setPixmap(self.icons.resolve(pkg.name, pkg.description).pixmap(36, 36))
        self.detail_title.setText(pkg.name)
        self.detail_repo.setText(pkg.repo)
        self.detail_desc.setText(pkg.description)

        lines = [f"<b>Version:</b> {pkg.version}"]
        if pkg.size:
            lines.append(f"<b>Size:</b> {pkg.size}")
        if pkg.licenses:
            lines.append(f"<b>License:</b> {pkg.licenses}")
        if pkg.url:
            lines.append(f"<b>URL:</b> <a style='color:#5294e2;' href='{pkg.url}'>{pkg.url}</a>")
        if pkg.maintainer:
            lines.append(f"<b>Maintainer:</b> {pkg.maintainer}")
        self.detail_meta.setText("<br>".join(lines))

        if pkg.depends:
            self.detail_deps.setText(f"<b>Dependencies:</b><br>{', '.join(pkg.depends[:18])}")
        else:
            self.detail_deps.setText("")

        self.pkgbuild_btn.setVisible(pkg.repo == "AUR")

    def _open_pkgbuild(self):
        if not self.selected_pkg:
            return
        self.status_label.setText(f"Fetching PKGBUILD for {self.selected_pkg.name}...")
        worker = PkgbuildWorker(self.selected_pkg.name)
        worker.pkgbuild_ready.connect(self._show_pkgbuild_dialog)
        self._workers.append(worker)
        worker.start()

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
                self._run_command(["pkexec", "pacman", "-Rns", "--noconfirm", pkg.name], f"Remove {pkg.name}")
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
            self._run_command(cmd, f"Install {pkg.name}")

    def _run_system_upgrade(self):
        if self.helper:
            cmd = [self.helper, "-Syu", "--noconfirm", "--sudo", "/usr/bin/pkexec"]
        else:
            cmd = ["pkexec", "pacman", "-Syu", "--noconfirm"]
        self._run_command(cmd, "System Upgrade")

    def _remove_orphans(self):
        cmd = ["pkexec", "bash", "-c", "pacman -Qtdq | pacman -Rns --noconfirm -"]
        self._run_command(cmd, "Remove Orphans")

    def _run_command(self, cmd: list[str], title: str):
        self.console_box.show()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.show()
        worker = CommandWorker(cmd, title)
        worker.log_line.connect(self.console_box.appendPlainText)
        worker.stage_changed.connect(self.status_label.setText)
        worker.finished.connect(self._on_command_finished)
        self._workers.append(worker)
        worker.start()

    def _load_updates_view(self):
        self.updates_list.clear()
        self.upgrade_all_btn.hide()
        self.updates_summary.setText("Checking official repositories and AUR for updates...")
        self.status_label.setText("Checking for updates...")
        worker = UpdatesWorker()
        worker.updates_ready.connect(self._on_updates_ready)
        self._workers.append(worker)
        worker.start()

    def _on_updates_ready(self, pkgs: list[PackageInfo]):
        self._update_packages = pkgs
        self.updates_list.clear()
        helper_text = f"{self.helper} detected" if self.helper else "pacman mode"
        if not pkgs:
            self.updates_summary.setText("System is up to date.")
            self.upgrade_all_btn.hide()
            self.status_label.setText(f"Ready - {helper_text}")
            return

        self.updates_summary.setText(f"{len(pkgs)} updates available")
        self.upgrade_all_btn.show()
        self.status_label.setText(f"{len(pkgs)} updates available - {helper_text}")

        for pkg in pkgs:
            item = QListWidgetItem(self.updates_list)
            row = PackageRowWidget(pkg, self.icons, self._handle_update_item_action)
            item.setSizeHint(QSize(0, 68))
            self.updates_list.addItem(item)
            self.updates_list.setItemWidget(item, row)

        self.updates_list.setCurrentRow(0)

    def _on_update_row_selected(self, row: int):
        pkgs = getattr(self, "_update_packages", [])
        if row < 0 or row >= len(pkgs):
            return
        pkg = pkgs[row]
        self.selected_pkg = pkg
        self._populate_detail(pkg)

    def _handle_update_item_action(self, pkg: PackageInfo):
        if pkg.repo == "AUR":
            if not self.helper:
                QMessageBox.warning(
                    self,
                    "AUR Helper Required",
                    "Neither paru nor yay was detected on PATH.",
                )
                return
            cmd = [self.helper, "-S", "--noconfirm", "--sudo", "/usr/bin/pkexec", pkg.name]
        else:
            cmd = ["pkexec", "pacman", "-S", "--noconfirm", pkg.name]
        self._run_command(cmd, f"Update {pkg.name}")

    def _on_command_finished(self, success: bool, msg: str):
        self.progress_bar.hide()
        self.status_label.setText(msg)
        if success:
            if self.search_input.text().strip():
                self._run_search()
            else:
                self._load_installed_view()
