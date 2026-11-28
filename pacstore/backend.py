import json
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
    repo: str  # core, extra, multilib, AUR, etc.
    description: str
    installed: bool = False
    url: str = ""
    licenses: str = ""
    size: str = ""
    maintainer: str = ""
    depends: list[str] = field(default_factory=list)


def detect_helper() -> str | None:
    for helper in ("paru", "yay"):
        if shutil.which(helper):
            return helper
    return None


def get_installed_set() -> set[str]:
    try:
        out = subprocess.check_output(["pacman", "-Qq"], text=True, stderr=subprocess.DEVNULL)
        return set(out.splitlines())
    except Exception:
        return set()


def get_explicit_installed() -> list[PackageInfo]:
    installed_set = get_installed_set()
    results: list[PackageInfo] = []
    try:
        out = subprocess.check_output(["pacman", "-Qi"], text=True, stderr=subprocess.DEVNULL)
        explicit_names = set(
            subprocess.check_output(["pacman", "-Qeq"], text=True, stderr=subprocess.DEVNULL).splitlines()
        )
        blocks = out.strip().split("\n\n")
        for blk in blocks:
            meta = {}
            for line in blk.splitlines():
                if ":" in line and not line.startswith(" "):
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            name = meta.get("Name", "")
            if name and name in explicit_names:
                results.append(
                    PackageInfo(
                        name=name,
                        version=meta.get("Version", ""),
                        repo="local",
                        description=meta.get("Description", ""),
                        installed=name in installed_set,
                        url=meta.get("URL", ""),
                        licenses=meta.get("Licenses", ""),
                        size=meta.get("Installed Size", ""),
                        maintainer=meta.get("Packager", ""),
                        depends=meta.get("Depends On", "").split(),
                    )
                )
    except Exception:
        pass
    return sorted(results, key=lambda p: p.name)


def search_official(query: str, installed_set: set[str]) -> list[PackageInfo]:
    results: list[PackageInfo] = []
    try:
        out = subprocess.check_output(["pacman", "-Ss", query], text=True, stderr=subprocess.DEVNULL)
        lines = out.splitlines()
        i = 0
        while i < len(lines):
            header = lines[i]
            if not header.startswith(" ") and "/" in header:
                parts = header.split()
                repo_pkg = parts[0]
                repo, name = repo_pkg.split("/", 1)
                version = parts[1] if len(parts) > 1 else ""
                desc = lines[i + 1].strip() if i + 1 < len(lines) else ""
                results.append(
                    PackageInfo(
                        name=name,
                        version=version,
                        repo=repo,
                        description=desc,
                        installed=name in installed_set,
                    )
                )
                i += 2
            else:
                i += 1
    except Exception:
        pass
    return results


def search_aur(query: str, installed_set: set[str]) -> list[PackageInfo]:
    results: list[PackageInfo] = []
    encoded = urllib.parse.quote(query)
    url = f"https://aur.archlinux.org/rpc/v5/search/{encoded}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PacStore/0.1"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for item in data.get("results", [])[:60]:
                name = item.get("Name", "")
                results.append(
                    PackageInfo(
                        name=name,
                        version=item.get("Version", ""),
                        repo="AUR",
                        description=item.get("Description") or "",
                        installed=name in installed_set,
                        url=item.get("URL") or "",
                        maintainer=item.get("Maintainer") or "Orphan",
                    )
                )
    except Exception:
        pass
    return results


def fetch_package_details(pkg: PackageInfo) -> PackageInfo:
    if pkg.repo != "AUR":
        try:
            out = subprocess.check_output(
                ["pacman", "-Si", pkg.name], text=True, stderr=subprocess.DEVNULL
            )
            meta = {}
            for line in out.splitlines():
                if ":" in line and not line.startswith(" "):
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            pkg.url = meta.get("URL", pkg.url)
            pkg.licenses = meta.get("Licenses", "")
            pkg.size = meta.get("Installed Size", "")
            pkg.maintainer = meta.get("Packager", "")
            deps = meta.get("Depends On", "")
            pkg.depends = [] if deps == "None" else deps.split()
        except Exception:
            pass
    else:
        encoded = urllib.parse.quote(pkg.name)
        url = f"https://aur.archlinux.org/rpc/v5/info?arg[]={encoded}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "PacStore/0.1"})
            with urllib.request.urlopen(req, timeout=8) as resp:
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
        req = urllib.request.Request(url, headers={"User-Agent": "PacStore/0.1"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return f"# Failed to fetch PKGBUILD for {pkg_name}:\n# {e}"


class SearchWorker(QThread):
    results_ready = pyqtSignal(list)

    def __init__(self, query: str):
        super().__init__()
        self.query = query.strip()

    def run(self):
        installed = get_installed_set()
        if not self.query:
            self.results_ready.emit(get_explicit_installed())
            return
        official = search_official(self.query, installed)
        aur = search_aur(self.query, installed)
        # Rank exact matches first, then official, then AUR
        combined = official + aur
        combined.sort(key=lambda p: (p.name != self.query, p.repo == "AUR", len(p.name)))
        self.results_ready.emit(combined)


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
        text = fetch_pkgbuild(self.pkg_name)
        self.pkgbuild_ready.emit(self.pkg_name, text)


class CommandWorker(QThread):
    log_line = pyqtSignal(str)
    stage_changed = pyqtSignal(str)
    finished = pyqtSignal(bool, str)

    def __init__(self, cmd: list[str], title: str):
        super().__init__()
        self.cmd = cmd
        self.title = title

    def run(self):
        self.stage_changed.emit(f"{self.title}: Starting...")
        self.log_line.emit(f"$ {' '.join(self.cmd)}\n")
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
                if "synchronizing" in low or "resolving" in low:
                    self.stage_changed.emit("Resolving dependencies...")
                elif "downloading" in low or "retrieving" in low:
                    self.stage_changed.emit("Downloading sources...")
                elif "building" in low or "compiling" in low or "starting build()" in low:
                    self.stage_changed.emit("Compiling package...")
                elif "installing" in low or "upgrading" in low or "removing" in low:
                    self.stage_changed.emit("Applying system changes...")
            proc.wait()
            ok = proc.returncode == 0
            self.finished.emit(ok, f"{self.title} completed." if ok else f"{self.title} failed (exit {proc.returncode}).")
        except Exception as e:
            self.log_line.emit(str(e))
            self.finished.emit(False, f"Error: {e}")


def _vercmp(v1: str, v2: str) -> int:
    """Compare two Arch package versions using vercmp if available, else string fallback."""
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

    # 1. Official repo updates via checkupdates (safe read-only DB check, does not touch local sync DB)
    if shutil.which("checkupdates"):
        try:
            out = subprocess.check_output(["checkupdates"], text=True, stderr=subprocess.DEVNULL)
            for line in out.splitlines():
                # Format: pkgname old_ver -> new_ver
                parts = line.split()
                if len(parts) >= 4 and parts[2] == "->":
                    name = parts[0]
                    old_ver = parts[1]
                    new_ver = parts[3]
                    repo = "official"
                    try:
                        info_out = subprocess.check_output(
                            ["pacman", "-Si", name], text=True, stderr=subprocess.DEVNULL
                        )
                        for iline in info_out.splitlines():
                            if iline.startswith("Repository"):
                                repo = iline.split(":", 1)[1].strip()
                            elif iline.startswith("Description"):
                                break
                    except Exception:
                        pass
                    updates.append(
                        PackageInfo(
                            name=name,
                            version=f"{old_ver} -> {new_ver}",
                            repo=repo,
                            description=f"Update available ({old_ver} -> {new_ver})",
                            installed=True,
                        )
                    )
                    seen.add(name)
        except subprocess.CalledProcessError:
            # checkupdates exits with code 2 when no updates are available
            pass
        except Exception:
            pass

    # 2. Foreign / AUR packages checked globally against AUR RPC v5 info endpoint
    try:
        foreign_raw = subprocess.check_output(
            ["pacman", "-Qm"], text=True, stderr=subprocess.DEVNULL
        ).splitlines()
        foreign_pkgs: dict[str, str] = {}
        for entry in foreign_raw:
            parts = entry.split(maxsplit=1)
            if len(parts) == 2:
                foreign_pkgs[parts[0]] = parts[1]

        names = list(foreign_pkgs.keys())
        chunk_size = 100
        for i in range(0, len(names), chunk_size):
            batch = names[i : i + chunk_size]
            qs = "&".join(f"arg[]={urllib.parse.quote(n)}" for n in batch)
            url = f"https://aur.archlinux.org/rpc/v5/info?{qs}"
            req = urllib.request.Request(url, headers={"User-Agent": "PacStore/0.1"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for item in data.get("results", []):
                    name = item.get("Name", "")
                    remote_ver = item.get("Version", "")
                    local_ver = foreign_pkgs.get(name, "")
                    if name and remote_ver and local_ver and name not in seen:
                        if _vercmp(remote_ver, local_ver) > 0:
                            updates.append(
                                PackageInfo(
                                    name=name,
                                    version=f"{local_ver} -> {remote_ver}",
                                    repo="AUR",
                                    description=item.get("Description") or f"AUR update ({local_ver} -> {remote_ver})",
                                    installed=True,
                                    url=item.get("URL") or "",
                                    maintainer=item.get("Maintainer") or "Orphan",
                                )
                            )
                            seen.add(name)
    except Exception:
        pass

    return sorted(updates, key=lambda p: (p.repo == "AUR", p.name))


class UpdatesWorker(QThread):
    updates_ready = pyqtSignal(list)

    def run(self):
        self.updates_ready.emit(check_pending_updates())
