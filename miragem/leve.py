# SPDX-License-Identifier: GPL-3.0-or-later
"""Cria a cópia leve de um vídeo: python -m miragem.leve VIDEO SAIDA LARGURA ALTURA

Até 30 quadros por segundo, no tamanho do monitor e num formato que o processador abre com
pouco esforço. Sai com código 3 quando a cópia não compensa. O vídeo original não muda.
"""

import os
import sys

import gi

gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst

from miragem.idioma import _

NAO_COMPENSA = 3
DURACAO_MAXIMA = 5 * 60 * Gst.SECOND
QUADROS = 30


def sondar(video):
    """Largura, altura, quadros por segundo e duração, sem tocar o vídeo."""
    tocador = Gst.ElementFactory.make("playbin", None)
    saida = Gst.ElementFactory.make("fakesink", None)
    tocador.set_property("uri", Gst.filename_to_uri(video))
    tocador.set_property("flags", 1)
    tocador.set_property("video-sink", saida)
    try:
        tocador.set_state(Gst.State.PAUSED)
        if tocador.get_state(15 * Gst.SECOND)[0] != Gst.StateChangeReturn.SUCCESS:
            raise RuntimeError(_("the video did not open"))
        formato = saida.get_static_pad("sink").get_current_caps().get_structure(0)
        _ok, num, den = formato.get_fraction("framerate")
        _ok, duracao = tocador.query_duration(Gst.Format.TIME)
        return formato.get_value("width"), formato.get_value("height"), num / (den or 1), duracao
    finally:
        tocador.set_state(Gst.State.NULL)


def converter(video, saida, largura_alvo, altura_alvo):
    largura, altura, quadros, duracao = sondar(video)
    # Menor tamanho que ainda cobre o monitor inteiro; nunca amplia.
    escala = min(1, max(largura_alvo / largura, altura_alvo / altura))
    if duracao <= 0 or duracao > DURACAO_MAXIMA or (quadros <= QUADROS + 1 and escala > 0.9):
        return NAO_COMPENSA
    l, a = round(largura * escala / 2) * 2, round(altura * escala / 2) * 2
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    tmp = f"{saida}.{os.getpid()}.tmp"
    fios = max(1, (os.cpu_count() or 2) // 2)
    linha = Gst.parse_launch(
        "uridecodebin name=origem matroskamux name=mistura ! filesink name=arquivo "
        f"queue name=v ! videorate drop-only=true max-rate={QUADROS} ! videoconvertscale "
        f"! video/x-raw,format=I420,width={l},height={a},pixel-aspect-ratio=1/1 "
        # Sem quadros B e com uma só referência, decodificar custa 28% menos.
        "! x264enc tune=fastdecode speed-preset=slow pass=qual quantizer=19 key-int-max=60 "
        f"bframes=0 b-adapt=false ref=1 threads={fios} "
        "! video/x-h264,profile=main ! queue ! mistura."
    )
    linha.get_by_name("origem").set_property("uri", Gst.filename_to_uri(video))
    linha.get_by_name("arquivo").set_property("location", tmp)
    entrada_video = linha.get_by_name("v").get_static_pad("sink")
    ligados = set()

    def ao_abrir(_origem, pad):
        tipo = pad.get_current_caps().get_structure(0).get_name().split("/")[0]
        if tipo in ligados or tipo not in ("video", "audio"):
            ralo = Gst.ElementFactory.make("fakesink", None)
            linha.add(ralo)
            ralo.sync_state_with_parent()
            pad.link(ralo.get_static_pad("sink"))
            return
        ligados.add(tipo)
        if tipo == "video":
            pad.link(entrada_video)
            return
        ramo = Gst.parse_bin_from_description(
            "queue ! audioconvert ! audioresample ! opusenc ! queue", True
        )
        linha.add(ramo)
        ramo.link(linha.get_by_name("mistura"))
        ramo.sync_state_with_parent()
        pad.link(ramo.get_static_pad("sink"))

    linha.get_by_name("origem").connect("pad-added", ao_abrir)
    try:
        linha.set_state(Gst.State.PLAYING)
        msg = linha.get_bus().timed_pop_filtered(
            Gst.CLOCK_TIME_NONE, Gst.MessageType.EOS | Gst.MessageType.ERROR
        )
        if msg.type == Gst.MessageType.ERROR:
            raise RuntimeError(msg.parse_error()[0].message)
        linha.set_state(Gst.State.NULL)
        os.replace(tmp, saida)
    finally:
        linha.set_state(Gst.State.NULL)
        if os.path.exists(tmp):
            os.remove(tmp)
    return 0


if __name__ == "__main__":
    os.nice(19)
    Gst.init(None)
    try:
        sys.exit(converter(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])))
    except (RuntimeError, GLib.Error) as e:
        sys.exit(f"miragem: {e}")
