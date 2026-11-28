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
    'flatpak: Flatpak and Flathub application support'
)

package() {
    local _bin_name="pacstore"
    local _app_name="PacStore"
    local _extra_flag=""

    if [[ "${WINX_BRAND:-0}" == "1" ]]; then
        _bin_name="winx-store"
        _app_name="WinX Store"
        _extra_flag="--winx"
    fi

    install -dm755 "$pkgdir/usr/lib/pacstore"
    cp -r "$startdir/pacstore" "$pkgdir/usr/lib/pacstore/"

    install -dm755 "$pkgdir/usr/bin"
    cat <<LAUNCHER > "$pkgdir/usr/bin/$_bin_name"
#!/usr/bin/env bash
exec python -c "import sys; sys.path.insert(0, '/usr/lib/pacstore'); from pacstore.main import main; main()" $_extra_flag "\$@"
LAUNCHER
    chmod 755 "$pkgdir/usr/bin/$_bin_name"

    install -Dm644 "$startdir/assets/pacstore.svg" \
        "$pkgdir/usr/share/icons/hicolor/scalable/apps/$_bin_name.svg"

    install -Dm644 "$startdir/LICENSE" \
        "$pkgdir/usr/share/licenses/$pkgname/LICENSE"

    install -dm755 "$pkgdir/usr/share/applications"
    cat <<DESKTOP > "$pkgdir/usr/share/applications/$_bin_name.desktop"
[Desktop Entry]
Name=$_app_name
Comment=Arch Linux Package & AUR Manager
Exec=$_bin_name
Icon=$_bin_name
Terminal=false
Type=Application
Categories=System;PackageManager;
DESKTOP
}
