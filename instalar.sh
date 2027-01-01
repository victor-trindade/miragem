#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Instala o Miragem só para o seu usuário, sem sudo.
set -e
case "${LC_ALL:-${LC_MESSAGES:-$LANG}}" in
    pt*) export MIRAGEM_PT=1; pronto="Pronto. Abra o Miragem pelo menu de aplicativos." ;;
    *) pronto="Done. Open Miragem from the applications menu." ;;
esac
aqui=$(dirname "$(readlink -f "$0")")
dados=${XDG_DATA_HOME:-$HOME/.local/share}
destino="$dados/miragem/app"

if ! /usr/bin/python3 - <<'PY'
import os
import sys
pt = "MIRAGEM_PT" in os.environ
faltam = []
try:
    import gi
except ImportError:
    sys.exit("Falta o pacote python3-gi" if pt else "The package python3-gi is missing")
pacotes = [
    ("Gtk", "3.0", "gir1.2-gtk-3.0"), ("Gst", "1.0", "gir1.2-gstreamer-1.0"),
    ("Wnck", "3.0", "gir1.2-wnck-3.0"), ("Adw", "1", "gir1.2-adw-1"),
]
for nome, versao, pacote in pacotes:
    try:
        gi.require_version(nome, versao)
    except ValueError:
        faltam.append(pacote)
try:
    import PIL  # noqa: F401
except ImportError:
    faltam.append("python3-pil")
if "gir1.2-gstreamer-1.0" not in faltam:
    from gi.repository import Gst
    Gst.init(None)
    for elemento, pacote in [
        ("playbin", "gstreamer1.0-plugins-base"), ("xvimagesink", "gstreamer1.0-x"),
        ("matroskamux", "gstreamer1.0-plugins-good"), ("avdec_h264", "gstreamer1.0-libav"),
        ("x264enc", "gstreamer1.0-plugins-ugly"),
    ]:
        if Gst.ElementFactory.find(elemento) is None:
            faltam.append(pacote)
if faltam:
    aviso = "Faltam pacotes. Instale com:" if pt else "Packages are missing. Install them with:"
    sys.exit(aviso + "\n  sudo apt install " + " ".join(faltam))
PY
then
    exit 1
fi

mkdir -p "$destino" "$HOME/.local/bin" "$dados/applications" "$dados/icons/hicolor/scalable/apps"
rm -rf "$destino/miragem" "$destino/dados"
cp -r "$aqui/miragem" "$aqui/dados" "$aqui/miragem.sh" "$aqui/COPYING" "$destino/"
rm -rf "$destino/miragem/__pycache__" "$destino/dados/idiomas"
/usr/bin/python3 "$aqui/idiomas/compilar.py" "$destino/dados/idiomas"
ln -sf "$destino/miragem.sh" "$HOME/.local/bin/miragem"
cp "$aqui/dados/icones/app.miragem.Miragem.svg" "$dados/icons/hicolor/scalable/apps/"
sed "s|@EXEC@|\"$HOME/.local/bin/miragem\"|" "$aqui/dados/app.miragem.Miragem.desktop.in" \
    > "$dados/applications/app.miragem.Miragem.desktop"
update-desktop-database "$dados/applications" 2>/dev/null || true
echo "$pronto"
