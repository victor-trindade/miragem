#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Remove o Miragem. Os seus vídeos não são apagados.
dados=${XDG_DATA_HOME:-$HOME/.local/share}
config=${XDG_CONFIG_HOME:-$HOME/.config}
cache=${XDG_CACHE_HOME:-$HOME/.cache}
# Desligar pela configuração faz o motor devolver o papel de parede original.
if [ -f "$config/miragem/config.json" ]; then
    sed -i 's/"ativo": true/"ativo": false/' "$config/miragem/config.json"
    sleep 2
fi
rm -f "$HOME/.local/bin/miragem" "$config/autostart/app.miragem.Miragem.desktop" \
    "$dados/applications/app.miragem.Miragem.desktop" \
    "$dados/icons/hicolor/scalable/apps/app.miragem.Miragem.svg"
rm -rf "$dados/miragem" "$cache/miragem" "$config/miragem"
case "${LC_ALL:-${LC_MESSAGES:-$LANG}}" in
    pt*) echo "Miragem removido." ;;
    *) echo "Miragem removed." ;;
esac
