# SPDX-License-Identifier: GPL-3.0-or-later
"""Escolha entre decodificar na placa de vídeo e no processador.

Na placa, o quadro fica na memória dela até a tela (saída OpenGL). Trazê-lo de volta para
a RAM custa mais do que decodificar no processador, então esse caminho nunca é usado:
com a opção desligada, ou depois de uma falha, os decodificadores da placa são bloqueados.
"""

import hashlib
import logging
import os

from gi.repository import Gst

from miragem import comum
from miragem.idioma import _

log = logging.getLogger("miragem")

NVIDIA = "/proc/driver/nvidia/version"
PACOTE = "gstreamer1.0-plugins-bad"

_fabricas = {}  # nome -> prioridade original
_motivo = ""


def _versoes_nvidia():
    """Versão ligada no kernel e biblioteca CUDA instalada."""
    try:
        with open(NVIDIA, encoding="utf-8") as f:
            kernel = f.readline().strip()
    except OSError:
        return None
    for pasta in ("/usr/lib/x86_64-linux-gnu", "/usr/lib/aarch64-linux-gnu", "/usr/lib64", "/usr/lib"):
        biblioteca = os.path.join(pasta, "libcuda.so.1")
        if os.path.exists(biblioteca):
            return kernel, os.path.basename(os.path.realpath(biblioteca))
    return kernel, ""


def preparar():
    """Antes do Gst.init: ambiente para a saída OpenGL gastar pouco."""
    # Sem isto, o driver da NVIDIA segura o processador à espera da tela. O ambiente
    # gráfico já compõe as janelas, então não há risco de imagem cortada.
    os.environ.setdefault("__GL_SYNC_TO_VBLANK", "0")
    os.environ.setdefault("__GL_YIELD", "USLEEP")
    versoes = _versoes_nvidia()
    if versoes and "GST_REGISTRY" not in os.environ:
        # O GStreamer guarda "placa sem decodificador" e não confere de novo quando o
        # driver muda. Um registro próprio, por versão do driver, evita ficar preso nisso.
        chave = hashlib.sha1(repr(versoes).encode()).hexdigest()[:12]
        os.makedirs(comum.DIR_CACHE, exist_ok=True)
        os.environ["GST_REGISTRY"] = os.path.join(comum.DIR_CACHE, f"gstreamer-{chave}.bin")


def iniciar(ligada):
    """Depois do Gst.init: acha os decodificadores da placa e libera ou bloqueia."""
    global _motivo
    filtro = Gst.ELEMENT_FACTORY_TYPE_DECODER | Gst.ELEMENT_FACTORY_TYPE_MEDIA_VIDEO
    for fabrica in Gst.ElementFactory.list_get_elements(filtro, Gst.Rank.MARGINAL):
        if "Hardware" in (fabrica.get_metadata("klass") or ""):
            _fabricas[fabrica.get_name()] = fabrica.get_rank()
    if not ligada:
        _bloquear()
    elif not _fabricas:
        _motivo = _o_que_falta()
        log.info(_("no decoder on the card: %s"), _motivo)
        # Não deixa esta resposta guardada: na próxima vez, o GStreamer confere de novo.
        registro = os.environ.get("GST_REGISTRY", "")
        if registro.startswith(comum.DIR_CACHE) and os.path.exists(registro):
            os.remove(registro)


def _bloquear():
    for nome in _fabricas:
        Gst.ElementFactory.find(nome).set_rank(Gst.Rank.NONE)
    _fabricas.clear()


def _o_que_falta():
    versoes = _versoes_nvidia()
    plugin = Gst.Registry.get().find_plugin("nvcodec" if versoes else "va")
    if plugin is None:
        return _("the package {name} is not installed").format(name=PACOTE)
    if versoes:
        numero = versoes[1].rpartition(".so.")[2]
        if numero and numero not in versoes[0]:
            return _("the card driver was updated; restart the computer")
        return _("the card driver did not respond")
    return _("there is no decoder for this card, or its VA-API driver is missing")


def disponivel():
    return bool(_fabricas)


def eh_da_placa(elemento):
    fabrica = elemento.get_factory()
    return fabrica is not None and fabrica.get_name() in _fabricas


def desistir(motivo):
    """A placa falhou: até o Miragem abrir de novo, só o processador."""
    global _motivo
    _motivo = motivo
    log.warning(_("decoding on the card turned off: %s"), motivo)
    _bloquear()


def motivo():
    return _motivo
