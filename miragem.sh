#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Miragem: sem opções, abre a janela; com --motor, só o papel de parede.
aqui=$(dirname "$(readlink -f "$0")")
export PYTHONPATH="$aqui"
if [ "$1" = "--motor" ]; then
    export GDK_BACKEND=x11 MALLOC_ARENA_MAX=2
    exec /usr/bin/python3 -W ignore -m miragem.motor
fi
exec /usr/bin/python3 -m miragem.janela
