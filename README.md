# PacStore

A minimalist, high-contrast **PyQt6** graphical package and AUR manager for Arch Linux and Arch-based distributions.

> Unofficial community project for Arch Linux; not affiliated with Arch Linux.

## Features
- **Unified Search:** Queries official Arch repositories (`pacman`) and the global AUR RPC v5 API simultaneously.
- **Helper Auto-Detection:** Automatically detects `paru` or `yay` (falling back cleanly to `pacman` mode if no AUR helper is installed).
- **AppStream Icons:** Resolves local AppStream and desktop theme icons with uniform fallback badges.
- **Pending Updates & Maintenance:** Checks official (`checkupdates`) and AUR updates, cleans package cache (`paccache -r`), and removes orphans.
- **PKGBUILD Inspector:** Audit raw AUR `PKGBUILD` scripts before building.

## Installation (Arch Linux)

```bash
git clone https://github.com/bravinevans/pacstore.git
cd pacstore
makepkg -si
```

Launch from your application menu as **PacStore** or run `pacstore` in a terminal.
