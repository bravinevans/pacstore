import json
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from PyQt6.QtCore import QThread, pyqtSignal


@dataclass
class PackageInfo:
    name: str
    version: str
    repo: str  # core, extra, multilib, AUR, Flatpak
    description: str
    installed: bool = False
    pkg_id: str = ""  # Flatpak reverse-DNS ID (e.g. org.mozilla.firefox) or package name
    url: str = ""
    licenses: str = ""
    size: str = ""
    maintainer: str = ""
    depends: list[str] = field(default_factory=list)


FEATURED_CATALOG = [
    ("firefox", "extra", "Fast, private and safe web browser from Mozilla"),
    ("vlc", "extra", "Multi-platform MPEG, VCD/DVD, and DivX player"),
    ("obs-studio", "extra", "Free, open source software for live streaming and recording"),
    ("gimp", "extra", "GNU Image Manipulation Program"),
    ("blender", "extra", "Fully integrated 3D graphics creation suite"),
    ("steam", "multilib", "Valve's digital software delivery system"),
    ("brave-bin", "AUR", "Web browser that blocks ads and trackers by default"),
    ("visual-studio-code-bin", "AUR", "Visual Studio Code editor (official binary)"),
    ("torbrowser-launcher", "extra", "Downloads and installs Tor Browser and keeps it updated"),
    ("telegram-desktop", "extra", "Official Telegram Desktop messaging app"),
]



COMPANION_BUNDLES: dict[str, list[str]] = {
    "tor": ["torbrowser-launcher"],
    "torbrowser-launcher": ["tor"],
    "libvirt": ["virt-manager", "qemu-desktop", "dnsmasq", "iptables-nft"],
    "qemu-desktop": ["libvirt", "virt-manager", "dnsmasq"],
    "docker": ["docker-compose", "docker-buildx"],
    "bluez": ["bluez-utils"],
    "wine": ["winetricks", "wine-mono", "wine-gecko"],
    "lutris": ["wine", "winetricks", "gamemode"],
    "steam": ["gamemode", "lib32-vulkan-icd-loader"],
    "obs-studio": ["v4l2loopback-dkms"],
    "nginx": ["certbot", "certbot-nginx"],
}


def resolve_install_bundle(pkg: PackageInfo) -> list[str]:
    """Return [pkg.name] plus any missing essential companion packages."""
    installed = get_installed_set()
    bundle = [pkg.name]
    for extra in COMPANION_BUNDLES.get(pkg.name, []):
        if extra not in installed and extra not in bundle:
            # Only add if it exists in official repos
            check = subprocess.run(["pacman", "-Si", extra], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if check.returncode == 0:
                bundle.append(extra)
    return bundle


def detect_helper() -> str | None:
    for helper in ("paru", "yay"):
        if shutil.which(helper):
            return helper
    return None


def has_flatpak() -> bool:
    return shutil.which("flatpak") is not None


def get_installed_set() -> set[str]:
    try:
        out = subprocess.check_output(["pacman", "-Qq"], text=True, stderr=subprocess.DEVNULL)
        return set(out.splitlines())
    except Exception:
        return set()


def get_installed_flatpak_ids() -> set[str]:
    if not has_flatpak():
        return set()
    try:
        out = subprocess.check_output(
            ["flatpak", "list", "--app", "--columns=application"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return {line.strip() for line in out.splitlines() if line.strip()}
    except Exception:
        return set()


def get_featured_packages() -> list[PackageInfo]:
    installed = get_installed_set()
    items: list[PackageInfo] = []
    for name, repo, desc in FEATURED_CATALOG:
        ver = "latest"
        try:
            if repo != "AUR":
                out = subprocess.check_output(["pacman", "-Si", name], text=True, stderr=subprocess.DEVNULL)
                for line in out.splitlines():
                    if line.startswith("Version"):
                        ver = line.split(":", 1)[1].strip()
                        break
        except Exception:
            pass
        items.append(
            PackageInfo(
                name=name,
                version=ver,
                repo=repo,
                description=desc,
                installed=name in installed,
                pkg_id=name,
            )
        )
    return items


def get_explicit_installed() -> list[PackageInfo]:
    installed_set = get_installed_set()
    results: list[PackageInfo] = []
    try:
        explicit_names = set(
            subprocess.check_output(["pacman", "-Qeq"], text=True, stderr=subprocess.DEVNULL).splitlines()
        )
        out = subprocess.check_output(["pacman", "-Qi"], text=True, stderr=subprocess.DEVNULL)
        for blk in out.strip().split("\n\n"):
            meta: dict[str, str] = {}
            for line in blk.splitlines():
                if ":" in line and not line.startswith(" "):
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            name = meta.get("Name", "")
            if name and name in explicit_names:
                deps_raw = meta.get("Depends On", "")
                results.append(
                    PackageInfo(
                        name=name,
                        version=meta.get("Version", ""),
                        repo="local",
                        description=meta.get("Description", ""),
                        installed=name in installed_set,
                        pkg_id=name,
                        url=meta.get("URL", ""),
                        licenses=meta.get("Licenses", ""),
                        size=meta.get("Installed Size", ""),
                        maintainer=meta.get("Packager", ""),
                        depends=[] if deps_raw in ("", "None") else deps_raw.split(),
                    )
                )
    except Exception:
        pass

    if has_flatpak():
        try:
            out = subprocess.check_output(
                ["flatpak", "list", "--app", "--columns=name,application,version,description"],
                text=True,
                stderr=subprocess.DEVNULL,
            )
            for line in out.splitlines():
                cols = line.split("\t")
                if len(cols) >= 2:
                    fname = cols[0].strip()
                    app_id = cols[1].strip()
                    ver = cols[2].strip() if len(cols) > 2 else "flatpak"
                    desc = cols[3].strip() if len(cols) > 3 else app_id
                    results.append(
                        PackageInfo(
                            name=fname or app_id,
                            version=ver or "flatpak",
                            repo="Flatpak",
                            description=desc,
                            installed=True,
                            pkg_id=app_id,
                        )
                    )
        except Exception:
            pass

    return sorted(results, key=lambda p: p.name.lower())


def search_official(query: str, installed_set: set[str]) -> tuple[list[PackageInfo], str | None]:
    results: list[PackageInfo] = []
    try:
        proc = subprocess.run(["pacman", "-Ss", query], text=True, capture_output=True, timeout=10)
        if proc.returncode not in (0, 1):
            return results, f"pacman error: {proc.stderr.strip() or proc.returncode}"
        lines = proc.stdout.splitlines()
        i = 0
        while i < len(lines):
            header = lines[i]
            if not header.startswith(" ") and "/" in header:
                parts = header.split()
                repo, name = parts[0].split("/", 1)
                version = parts[1] if len(parts) > 1 else ""
                desc = lines[i + 1].strip() if i + 1 < len(lines) else ""
                results.append(
                    PackageInfo(
                        name=name,
                        version=version,
                        repo=repo,
                        description=desc,
                        installed=name in installed_set,
                        pkg_id=name,
                    )
                )
                i += 2
            else:
                i += 1
        return results, None
    except Exception as e:
        return results, f"pacman search failed: {e}"


def search_aur(query: str, installed_set: set[str]) -> tuple[list[PackageInfo], str | None]:
    results: list[PackageInfo] = []
    encoded = urllib.parse.quote(query)
    url = f"https://aur.archlinux.org/rpc/v5/search/{encoded}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PacStore/0.3"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("type") == "error":
                return results, f"AUR RPC error: {data.get('error', 'unknown')}"
            for item in data.get("results", [])[:50]:
                name = item.get("Name", "")
                results.append(
                    PackageInfo(
                        name=name,
                        version=item.get("Version", ""),
                        repo="AUR",
                        description=item.get("Description") or "",
                        installed=name in installed_set,
                        pkg_id=name,
                        url=item.get("URL") or "",
                        maintainer=item.get("Maintainer") or "Orphan",
                    )
                )
        return results, None
    except Exception as e:
        return results, f"AUR search failed: {e}"


def search_flatpak(query: str, installed_fp_ids: set[str]) -> tuple[list[PackageInfo], str | None]:
    results: list[PackageInfo] = []
    if not has_flatpak():
        return results, None
    try:
        proc = subprocess.run(
            ["flatpak", "search", "--columns=name,application,version,remotes,description", query],
            text=True,
            capture_output=True,
            timeout=10,
        )
        if proc.returncode != 0:
            return results, None
        for line in proc.stdout.splitlines()[:35]:
            cols = line.split("\t")
            if len(cols) >= 2:
                fname = cols[0].strip()
                app_id = cols[1].strip()
                if not app_id or app_id == "Application ID":
                    continue
                ver = cols[2].strip() if len(cols) > 2 else "latest"
                remote = cols[3].strip() if len(cols) > 3 else "flathub"
                desc = cols[4].strip() if len(cols) > 4 else app_id
                results.append(
                    PackageInfo(
                        name=fname or app_id,
                        version=ver or "latest",
                        repo="Flatpak",
                        description=f"[{remote}] {desc}",
                        installed=app_id in installed_fp_ids,
                        pkg_id=app_id,
                        maintainer=remote,
                    )
                )
        return results, None
    except Exception as e:
        return results, f"Flatpak search failed: {e}"


def fetch_package_details(pkg: PackageInfo) -> PackageInfo:
    if pkg.repo == "Flatpak":
        if has_flatpak():
            try:
                target_id = pkg.pkg_id or pkg.name
                out = subprocess.check_output(
                    ["flatpak", "remote-info", "flathub", target_id],
                    text=True,
                    stderr=subprocess.DEVNULL,
                )
                for line in out.splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        k = k.strip()
                        v = v.strip()
                        if k == "Version":
                            pkg.version = v
                        elif k == "License":
                            pkg.licenses = v
                        elif k == "Installed":
                            pkg.size = v
                        elif k == "Origin":
                            pkg.maintainer = v
                pkg.url = f"https://flathub.org/apps/{target_id}"
            except Exception:
                pkg.url = f"https://flathub.org/apps/{pkg.pkg_id or pkg.name}"
        return pkg

    if pkg.repo != "AUR":
        try:
            out = subprocess.check_output(["pacman", "-Si", pkg.name], text=True, stderr=subprocess.DEVNULL)
            meta: dict[str, str] = {}
            for line in out.splitlines():
                if ":" in line and not line.startswith(" "):
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            pkg.url = meta.get("URL", pkg.url)
            pkg.licenses = meta.get("Licenses", "")
            pkg.size = meta.get("Installed Size", "")
            pkg.maintainer = meta.get("Packager", "")
            deps = meta.get("Depends On", "")
            pkg.depends = [] if deps in ("", "None") else deps.split()
        except Exception:
            pass
    else:
        encoded = urllib.parse.quote(pkg.name)
        url = f"https://aur.archlinux.org/rpc/v5/info?arg[]={encoded}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "PacStore/0.3"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                items = data.get("results", [])
                if items:
                    item = items[0]
                    pkg.url = item.get("URL") or ""
                    pkg.licenses = ", ".join(item.get("License") or [])
                    pkg.maintainer = item.get("Maintainer") or "Orphan"
                    pkg.depends = (item.get("Depends") or []) + (item.get("MakeDepends") or [])
        except Exception:
            pass
    return pkg


def fetch_pkgbuild(pkg_name: str) -> str:
    encoded = urllib.parse.quote(pkg_name)
    url = f"https://aur.archlinux.org/cgit/aur.git/plain/PKGBUILD?h={encoded}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PacStore/0.3"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return f"# Failed to fetch PKGBUILD for {pkg_name}:\n# {e}"


def _vercmp(v1: str, v2: str) -> int:
    if shutil.which("vercmp"):
        try:
            out = subprocess.check_output(["vercmp", v1, v2], text=True, stderr=subprocess.DEVNULL).strip()
            return int(out)
        except Exception:
            pass
    return (v1 > v2) - (v1 < v2)


def check_pending_updates() -> list[PackageInfo]:
    updates: list[PackageInfo] = []
    seen: set[str] = set()

    if shutil.which("checkupdates"):
        try:
            out = subprocess.check_output(["checkupdates"], text=True, stderr=subprocess.DEVNULL)
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 4 and parts[2] == "->":
                    name, old_ver, new_ver = parts[0], parts[1], parts[3]
                    updates.append(
                        PackageInfo(
                            name=name,
                            version=f"{old_ver} -> {new_ver}",
                            repo="official",
                            description=f"Update available ({old_ver} -> {new_ver})",
                            installed=True,
                            pkg_id=name,
                        )
                    )
                    seen.add(name)
        except Exception:
            pass

    try:
        foreign_raw = subprocess.check_output(["pacman", "-Qm"], text=True, stderr=subprocess.DEVNULL).splitlines()
        foreign_pkgs = {parts[0]: parts[1] for entry in foreign_raw if len((parts := entry.split(maxsplit=1))) == 2}
        names = list(foreign_pkgs.keys())
        for i in range(0, len(names), 100):
            batch = names[i : i + 100]
            qs = "&".join(f"arg[]={urllib.parse.quote(n)}" for n in batch)
            url = f"https://aur.archlinux.org/rpc/v5/info?{qs}"
            req = urllib.request.Request(url, headers={"User-Agent": "PacStore/0.3"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for item in data.get("results", []):
                    name = item.get("Name", "")
                    remote_ver = item.get("Version", "")
                    local_ver = foreign_pkgs.get(name, "")
                    if name and remote_ver and local_ver and name not in seen and _vercmp(remote_ver, local_ver) > 0:
                        updates.append(
                            PackageInfo(
                                name=name,
                                version=f"{local_ver} -> {remote_ver}",
                                repo="AUR",
                                description=item.get("Description") or f"AUR update ({local_ver} -> {remote_ver})",
                                installed=True,
                                pkg_id=name,
                            )
                        )
                        seen.add(name)
    except Exception:
        pass

    if has_flatpak():
        try:
            out = subprocess.check_output(
                ["flatpak", "remote-ls", "--updates", "--columns=name,application,version"],
                text=True,
                stderr=subprocess.DEVNULL,
            )
            for line in out.splitlines():
                cols = line.split("\t")
                if len(cols) >= 2:
                    fname = cols[0].strip()
                    app_id = cols[1].strip()
                    ver = cols[2].strip() if len(cols) > 2 else "update"
                    if app_id and app_id not in seen:
                        updates.append(
                            PackageInfo(
                                name=fname or app_id,
                                version=ver,
                                repo="Flatpak",
                                description=f"Flatpak update available ({app_id})",
                                installed=True,
                                pkg_id=app_id,
                            )
                        )
                        seen.add(app_id)
        except Exception:
            pass

    return sorted(updates, key=lambda p: (p.repo != "official", p.name.lower()))


class FeaturedWorker(QThread):
    ready = pyqtSignal(list)

    def run(self):
        self.ready.emit(get_featured_packages())


class SearchWorker(QThread):
    results_ready = pyqtSignal(list, str)

    def __init__(self, query: str):
        super().__init__()
        self.query = query.strip()

    def run(self):
        installed = get_installed_set()
        if not self.query:
            self.results_ready.emit(get_explicit_installed(), "")
            return
        fp_installed = get_installed_flatpak_ids()
        official, err_pac = search_official(self.query, installed)
        aur, err_aur = search_aur(self.query, installed)
        fp, err_fp = search_flatpak(self.query, fp_installed)
        combined = official + aur + fp
        combined.sort(key=lambda p: (p.name.lower() != self.query.lower(), p.repo == "Flatpak", p.repo == "AUR", len(p.name)))
        errors = "; ".join(e for e in (err_pac, err_aur, err_fp) if e)
        self.results_ready.emit(combined, errors)


class DetailWorker(QThread):
    detail_ready = pyqtSignal(object)

    def __init__(self, pkg: PackageInfo):
        super().__init__()
        self.pkg = pkg

    def run(self):
        self.detail_ready.emit(fetch_package_details(self.pkg))


class PkgbuildWorker(QThread):
    pkgbuild_ready = pyqtSignal(str, str)

    def __init__(self, pkg_name: str):
        super().__init__()
        self.pkg_name = pkg_name

    def run(self):
        self.pkgbuild_ready.emit(self.pkg_name, fetch_pkgbuild(self.pkg_name))


class UpdatesWorker(QThread):
    updates_ready = pyqtSignal(list)

    def run(self):
        self.updates_ready.emit(check_pending_updates())


class CommandWorker(QThread):
    log_line = pyqtSignal(str)
    progress_changed = pyqtSignal(str, int, str)
    finished = pyqtSignal(str, bool, str)

    def __init__(self, cmd: list[str], title: str, pkg_key: str = ""):
        super().__init__()
        self.cmd = cmd
        self.title = title
        self.pkg_key = pkg_key

    def run(self):
        pct = 8
        self.progress_changed.emit(self.pkg_key, pct, "Preparing...")
        self.log_line.emit(f"$ {' '.join(self.cmd)}")
        pct_re = re.compile(r"(\d{1,3})%")

        try:
            proc = subprocess.Popen(
                self.cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            assert proc.stdout is not None
            for raw in proc.stdout:
                line = raw.rstrip("\n")
                self.log_line.emit(line)
                low = line.lower()

                m = pct_re.search(line)
                parsed_pct = int(m.group(1)) if m else None

                if "synchronizing" in low or "resolving" in low or "looking for matches" in low:
                    pct = max(pct, 18)
                    self.progress_changed.emit(self.pkg_key, pct, "Resolving...")
                elif "downloading" in low or "retrieving" in low:
                    if parsed_pct is not None:
                        pct = max(pct, min(68, 20 + int(parsed_pct * 0.48)))
                    else:
                        pct = max(pct, 34)
                    self.progress_changed.emit(self.pkg_key, pct, f"Downloading ({pct}%)...")
                elif "starting build()" in low or "compiling" in low or "building" in low:
                    pct = max(pct, 70)
                    self.progress_changed.emit(self.pkg_key, pct, "Building...")
                elif "installing" in low or "upgrading" in low or "removing" in low or "uninstalling" in low:
                    if parsed_pct is not None:
                        pct = max(pct, min(98, 80 + int(parsed_pct * 0.18)))
                    else:
                        pct = max(pct, 90)
                    self.progress_changed.emit(self.pkg_key, pct, f"Applying ({pct}%)...")

            proc.wait()
            ok = proc.returncode == 0
            if ok:
                self.progress_changed.emit(self.pkg_key, 100, "Done")
            self.finished.emit(
                self.pkg_key,
                ok,
                f"{self.title} completed" if ok else f"{self.title} failed (code {proc.returncode})",
            )
        except Exception as e:
            self.log_line.emit(str(e))
            self.finished.emit(self.pkg_key, False, f"Error: {e}")
