pkgname=pacstore
pkgver=0.1.0
pkgrel=1
pkgdesc="Minimalist PyQt6 package and AUR manager for Arch Linux"
arch=('any')
url="https://github.com/bravinevans/pacstore"
license=('MIT')
depends=('python' 'python-pyqt6' 'polkit' 'pacman-contrib' 'archlinux-appstream-data')
optdepends=(
    'paru: AUR build and install support'
    'yay: AUR build and install support'
)

package() {
    install -dm755 "$pkgdir/usr/lib/pacstore"
    cp -r "$startdir/pacstore" "$pkgdir/usr/lib/pacstore/"

    install -dm755 "$pkgdir/usr/bin"
    cat <<'LAUNCHER' > "$pkgdir/usr/bin/pacstore"
#!/usr/bin/env bash
PYTHONPATH=/usr/lib/pacstore exec python -m pacstore.main "$@"
LAUNCHER
    chmod 755 "$pkgdir/usr/bin/pacstore"

    install -dm755 "$pkgdir/usr/share/applications"
    cat <<'DESKTOP' > "$pkgdir/usr/share/applications/pacstore.desktop"
[Desktop Entry]
Name=PacStore
Comment=Arch Linux Package & AUR Manager
Exec=pacstore
Icon=system-software-install
Terminal=false
Type=Application
Categories=System;PackageManager;
DESKTOP
}
