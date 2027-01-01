#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Gera dist/miragem_VERSAO_all.deb. Só precisa do dpkg-deb e do Python.
set -e
aqui=$(dirname "$(readlink -f "$0")")
versao=$(sed -n 's/^VERSAO = "\(.*\)"/\1/p' "$aqui/miragem/__init__.py")
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
app="$raiz/usr/share/miragem"
umask 022

chmod 755 "$raiz"
mkdir -p "$raiz/DEBIAN" "$raiz/usr/bin" "$app/miragem" "$app/dados/icones" \
    "$raiz/usr/share/applications" "$raiz/usr/share/doc/miragem" \
    "$raiz/usr/share/icons/hicolor/scalable/apps"
install -m 644 "$aqui"/miragem/*.py "$app/miragem/"
install -m 644 "$aqui/dados/estilo.css" "$app/dados/"
install -m 644 "$aqui"/dados/icones/*.svg "$app/dados/icones/"
/usr/bin/python3 "$aqui/idiomas/compilar.py" "$app/dados/idiomas"
install -m 755 "$aqui/miragem.sh" "$app/"
install -m 644 "$aqui"/dados/icones/*.svg "$raiz/usr/share/icons/hicolor/scalable/apps/"
ln -s ../share/miragem/miragem.sh "$raiz/usr/bin/miragem"
sed 's|@EXEC@|miragem|' "$aqui/dados/app.miragem.Miragem.desktop.in" \
    > "$raiz/usr/share/applications/app.miragem.Miragem.desktop"

cat > "$raiz/usr/share/doc/miragem/copyright" <<EOF
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: Miragem
Source: https://github.com/victor-trindade/miragem
Comment: Fork of Hidamari, https://github.com/jeffshee/hidamari

Files: *
Copyright: 2022 Jeff Shee and Hidamari contributors
           2026 Victor Trindade
License: GPL-3.0-or-later
 The full text of the license is in /usr/share/common-licenses/GPL-3.
EOF

cat > "$raiz/DEBIAN/control" <<EOF
Package: miragem
Version: $versao
Architecture: all
Maintainer: Victor Trindade <victor-trindade@users.noreply.github.com>
Installed-Size: $(du -sk "$raiz/usr" | cut -f1)
Depends: python3 (>= 3.10), python3-gi, python3-pil, gir1.2-gtk-3.0, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.5), gir1.2-wnck-3.0, gir1.2-gstreamer-1.0, gstreamer1.0-x, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good, gstreamer1.0-plugins-ugly, gstreamer1.0-libav
Recommends: gstreamer1.0-gl, gstreamer1.0-plugins-bad, va-driver-all, gnome-shell-extension-appindicator
Section: utils
Priority: optional
Homepage: https://github.com/victor-trindade/miragem
Description: video and image wallpapers that use little memory
 Plays videos or shows images behind windows and icons, with a single
 library, a tray icon and automatic pause when a window covers the screen.
 In English and Portuguese. Derived from Hidamari.
EOF

cat > "$raiz/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = configure ] && command -v py3compile >/dev/null; then
    py3compile -p miragem /usr/share/miragem || true
fi
EOF
cat > "$raiz/DEBIAN/prerm" <<'EOF'
#!/bin/sh
set -e
if command -v py3clean >/dev/null; then
    py3clean -p miragem || true
fi
EOF
chmod 755 "$raiz/DEBIAN/postinst" "$raiz/DEBIAN/prerm"

mkdir -p "$aqui/dist"
dpkg-deb --root-owner-group -Zxz --build "$raiz" "$aqui/dist/miragem_${versao}_all.deb"
