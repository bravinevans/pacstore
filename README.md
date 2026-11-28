# PacStore

A minimalist, high-contrast **PyQt6** graphical package and application store for Arch Linux and Arch-based distributions.

> Unofficial community project for Arch Linux; not affiliated with Arch Linux.

## Preview

| Explore & Unified Search | Application Details & Preview |
| :---: | :---: |
| ![PacStore Explore View](assets/1.png) | ![PacStore Detail View](assets/2.png) |

## Features
- **Unified Storefront:** Searches, installs, updates, and removes packages across **Official Arch Repositories (`pacman`)**, the **AUR (`paru` / `yay`)**, and **Flatpak (`Flathub`)** in one interface.
- **Inline Progress Tracking:** Real-time percentage progress bars directly on package cards and detail pages—no intrusive terminal pop-ups.
- **Smart Companion Bundling:** Automatically resolves essential companion packages (e.g., `tor` + `torbrowser-launcher`, `libvirt` + `virt-manager` + `qemu-desktop`) so apps work out of the box.
- **AppStream Icons & Screenshot Previews:** Displays native AppStream icons and screenshot carousels before installation.
- **PKGBUILD Inspector & Maintenance:** Audit raw AUR `PKGBUILD` scripts before building, run full system upgrades (`-Syu`), clean package cache (`paccache -r`), and remove orphaned packages.

## Architecture

```mermaid
flowchart LR
    UI["PyQt6 Frontend (ui.py)"] -->|QThread Workers| Backend["Package Engine (backend.py)"]
    UI -->|AppStream & Theme Lookup| Icons["Icon & Media Resolver (icons.py)"]
    Backend -->|pkexec pacman| Official["Arch Official Repos"]
    Backend -->|paru / yay + AUR RPC v5| AUR["Arch User Repository"]
    Backend -->|flatpak CLI| Flatpak["Flathub / Flatpak"]
    Icons -->|/usr/share/swcatalog| AppStream["Local AppStream XML & Icons"]
```

## Repository Structure

```text
pacstore/
├── assets/
│   ├── pacstore.svg       # Custom isometric application icon
│   ├── 1.png              # Storefront preview screenshot
│   └── 2.png              # Detail & progress preview screenshot
├── pacstore/
│   ├── __init__.py
│   ├── main.py            # Application entry point & icon loader
│   ├── brand.py           # Runtime branding configuration (PacStore / WinX Store)
│   ├── backend.py         # Async workers for pacman, AUR RPC v5, Flatpak & companion bundling
│   ├── icons.py           # Local AppStream XML parser, screenshot & theme icon resolver
│   └── ui.py              # PyQt6 storefront grid, detail carousel, updates & maintenance views
├── PKGBUILD               # Arch Linux makepkg build script
├── LICENSE                # MIT License
└── README.md
```

## Installation (Arch Linux)

```bash
git clone [https://github.com/bravinevans/pacstore.git](https://github.com/bravinevans/pacstore.git)
cd pacstore
makepkg -si
```

Launch from your application menu as **PacStore** or run `pacstore` in a terminal.

## License

Released under the [MIT License](LICENSE).
