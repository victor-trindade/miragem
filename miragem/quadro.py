# SPDX-License-Identifier: GPL-3.0-or-later
"""Gera uma imagem de um vídeo ou de outra imagem: python -m miragem.quadro ARQUIVO SAIDA [LARGURA]

Sem largura, sai o primeiro quadro no tamanho original (fundo da área de trabalho). Com
largura, sai uma miniatura tirada de um terço do vídeo, porque o começo costuma ser escuro.

Roda em processo próprio, que termina logo, para o motor e a janela não carregarem isto.
"""

import os
import sys

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst
from PIL import Image, ImageOps

from miragem import comum


def ler_quadro(video, miniatura):
    Gst.init(None)
    tocador = Gst.ElementFactory.make("playbin", None)
    tocador.set_property("uri", Gst.filename_to_uri(video))
    tocador.set_property("flags", 1)
    tocador.set_property("video-sink", Gst.ElementFactory.make("fakesink", None))
    try:
        tocador.set_state(Gst.State.PAUSED)
        if tocador.get_state(15 * Gst.SECOND)[0] != Gst.StateChangeReturn.SUCCESS:
            return None
        ok, duracao = tocador.query_duration(Gst.Format.TIME)
        if miniatura and ok and duracao > 0:
            tocador.seek_simple(
                Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT, duracao // 3
            )
            tocador.get_state(15 * Gst.SECOND)
        amostra = tocador.emit(
            "convert-sample",
            Gst.Caps.from_string("video/x-raw,format=RGB,pixel-aspect-ratio=1/1"),
        )
        if amostra is None:
            return None
        formato = amostra.get_caps().get_structure(0)
        l, a = formato.get_value("width"), formato.get_value("height")
        buffer = amostra.get_buffer()
        dados = buffer.extract_dup(0, buffer.get_size())
    finally:
        tocador.set_state(Gst.State.NULL)
    # O GStreamer alinha cada linha em 4 bytes.
    return Image.frombuffer("RGB", (l, a), dados, "raw", "RGB", (l * 3 + 3) // 4 * 4, 1)


def gerar(arquivo, saida, largura=0):
    if comum.eh_imagem(arquivo):
        imagem = Image.open(arquivo)
        if largura:
            imagem.draft("RGB", (largura, largura))  # lê o JPEG já reduzido
        imagem = ImageOps.exif_transpose(imagem).convert("RGB")
    else:
        imagem = ler_quadro(arquivo, bool(largura))
    if imagem is None:
        return False
    l, a = imagem.size
    if largura and l > largura:
        imagem = imagem.resize((largura, max(1, a * largura // l)), Image.LANCZOS)
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    tmp = f"{saida}.{os.getpid()}.tmp"
    imagem.save(tmp, "JPEG", quality=92)
    os.replace(tmp, saida)
    return True


if __name__ == "__main__":
    sys.exit(0 if gerar(sys.argv[1], sys.argv[2], int((sys.argv[3:] or [0])[0])) else 1)
