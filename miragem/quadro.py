# SPDX-License-Identifier: GPL-3.0-or-later
"""Gera uma imagem de um vídeo ou de outra imagem: python -m miragem.quadro ARQUIVO SAIDA [LARGURA] [claro]

Sem largura, sai o primeiro quadro no tamanho original (fundo da área de trabalho). Com
largura, sai uma miniatura tirada de um terço do vídeo, porque o começo costuma ser escuro.
Com "claro", pula os quadros pretos do começo.

Roda em processo próprio, que termina logo, para o motor e a janela não carregarem isto.
"""

import os
import sys

from PIL import Image, ImageOps

from miragem import comum


def eh_preto(imagem):
    # Pelo ponto mais claro, e não pela média: um logo em fundo preto serve.
    return imagem.resize((64, 36), Image.BOX).convert("L").getextrema()[1] < 24


def _gst():
    """Só para vídeo: uma miniatura de imagem sai em menos da metade do tempo sem ele."""
    import gi

    gi.require_version("Gst", "1.0")
    from gi.repository import Gst

    return Gst


def _amostrar(tocador):
    Gst = _gst()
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
    # O GStreamer alinha cada linha em 4 bytes.
    return Image.frombuffer("RGB", (l, a), dados, "raw", "RGB", (l * 3 + 3) // 4 * 4, 1)


def ler_quadro(video, miniatura, claro=False):
    Gst = _gst()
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
        imagem = primeira = _amostrar(tocador)
        # Procura em até 20 pontos do vídeo; se tudo for preto, fica com o primeiro.
        passo = min(Gst.SECOND // 2, duracao // 20) if ok else 0
        for i in range(1, 20):
            if not claro or imagem is None or not passo or not eh_preto(imagem):
                break
            tocador.seek_simple(
                Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE, i * passo
            )
            tocador.get_state(15 * Gst.SECOND)
            imagem = _amostrar(tocador)
        return primeira if imagem is None or (claro and eh_preto(imagem)) else imagem
    finally:
        tocador.set_state(Gst.State.NULL)


def gerar(arquivo, saida, largura=0, claro=False):
    if comum.eh_imagem(arquivo) or arquivo.lower().endswith(".gif"):  # prévias da Steam
        imagem = Image.open(arquivo)
        if largura:
            imagem.draft("RGB", (largura, largura))  # lê o JPEG já reduzido
        imagem = ImageOps.exif_transpose(imagem).convert("RGB")
    else:
        imagem = ler_quadro(arquivo, bool(largura), claro)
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
    sys.exit(0 if gerar(sys.argv[1], sys.argv[2], int((sys.argv[3:] or [0])[0]), "claro" in sys.argv[4:]) else 1)
