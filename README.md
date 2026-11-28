# PacStore

A minimalist, high-contrast **PyQt6** graphical package and application store for Arch Linux and Arch-based distributions.

> Unofficial community project for Arch Linux; not affiliated with Arch Linux.

## Features
- **Unified Storefront:** Searches, installs, updates, and removes packages across **Official Arch Repositories (`pacman`)**, the **AUR (`paru` / `yay`)**, and **Flatpak (`Flathub`)** in one interface.
- **Inline Progress Tracking:** Real-time percentage progress bars directly on package cards and detail pages—no intrusive terminal pop-ups.
- **Smart Companion Bundling:** Automatically resolves essential companion packages (e.g., `tor` + `torbrowser-launcher`, `libvirt` + `virt-manager` + `qemu-desktop`) so apps work out of the box.
- **AppStream Icons & Screenshot Previews:** Displays native AppStream icons and screenshot carousels before installation.
- **PKGBUILD Inspector & Maintenance:** Audit raw AUR `PKGBUILD` scripts before building, run full system upgrades (`-Syu`), clean package cache (`paccache -r`), and remove orphaned packages.

## Installation (Arch Linux)

```bash
git clone https://github.com/bravinevans/pacstore.git
cd pacstore
makepkg -si
```

Launch from your application menu as **PacStore** or run `pacstore` in a terminal.
