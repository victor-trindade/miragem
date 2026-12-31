#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Confere o pacote já instalado, numa tela virtual e com uma pasta pessoal temporária:
#   xvfb-run -a -s "-screen 0 1280x720x24" dbus-run-session -- testes/teste_pacote.sh
# MIRAGEM troca o programa testado (padrão: miragem).
set -eu
programa=${MIRAGEM:-miragem}
HOME=$(mktemp -d); export HOME
unset XDG_CONFIG_HOME XDG_DATA_HOME XDG_CACHE_HOME PYTHONPATH WAYLAND_DISPLAY
export GSETTINGS_BACKEND=memory GDK_BACKEND=x11 GSK_RENDERER=cairo MIRAGEM_SAIDA=ximagesink
cd /
gst-launch-1.0 -q videotestsrc num-buffers=60 ! video/x-raw,width=640,height=360,framerate=30/1 \
    ! x264enc ! mp4mux ! filesink location="$HOME/a.mp4"
mkdir -p "$HOME/.config/miragem"
echo "{\"ativo\": true, \"modo_leve\": false, \"papel\": \"$HOME/a.mp4\"}" > "$HOME/.config/miragem/config.json"

no_ar() {
    gdbus call --session -d org.freedesktop.DBus -o / \
        -m org.freedesktop.DBus.NameHasOwner "$1" | grep -q true
}
esperar() {
    for _ in $(seq 40); do no_ar "$1" && return 0; sleep 0.5; done
    echo "não abriu: $1"; cat "$HOME"/*.log; return 1
}
"$programa" --motor > "$HOME/motor.log" 2>&1 & motor=$!
esperar app.miragem.Motor
"$programa" > "$HOME/janela.log" 2>&1 & janela=$!
esperar app.miragem.Miragem
sleep 5
falhou=0
kill -0 $motor && kill -0 $janela || falhou=1
xwininfo -root -tree | grep '"Miragem ' || { echo "sem janela de fundo"; falhou=1; }
if grep -l Traceback "$HOME"/*.log; then falhou=1; fi
kill $janela $motor 2>/dev/null || true
[ $falhou = 0 ] || { cat "$HOME"/*.log; exit 1; }
echo "tudo certo"
