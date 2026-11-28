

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
