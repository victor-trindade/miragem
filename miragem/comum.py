# SPDX-License-Identifier: GPL-3.0-or-later
"""Caminhos, configuração e utilidades sem dependência de interface."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile

from gi.repository import GLib

APP_ID = "app.miragem.Miragem"
MOTOR_ID = "app.miragem.Motor"

DIR_CONFIG = os.path.join(GLib.get_user_config_dir(), "miragem")
DIR_DADOS = os.path.join(GLib.get_user_data_dir(), "miragem")
DIR_CACHE = os.path.join(GLib.get_user_cache_dir(), "miragem")
CONFIG = os.path.join(DIR_CONFIG, "config.json")
ESTADO = os.path.join(DIR_CONFIG, "estado.json")
AUTOSTART = os.path.join(GLib.get_user_config_dir(), "autostart", f"{APP_ID}.desktop")

DIR_VIDEOS = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS) or GLib.get_home_dir()
DIR_IMAGENS = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or GLib.get_home_dir()
PASTAS = [
    os.path.join(DIR_VIDEOS, "Miragem"),
    os.path.join(DIR_VIDEOS, "Hidamari"),
    os.path.join(DIR_IMAGENS, "Miragem"),
    "/usr/share/backgrounds",
]
VIDEOS = (".mp4", ".m4v", ".mkv", ".webm", ".mov", ".avi", ".ogv")
IMAGENS = (".jpg", ".jpeg", ".png", ".webp")

# Ajuste à tela -> nome equivalente no GNOME
AJUSTES = {"preencher": "zoom", "inteiro": "scaled", "esticar": "stretched"}

PADRAO = {
    "ativo": True,
    "papel": "",  # vídeo ou imagem dos monitores sem escolha própria
    "monitores": {},  # conector -> vídeo ou imagem
    "extras": [],  # arquivos adicionados de fora das pastas
    "mudo": True,
    "volume": 50,
    "pausar_maximizado": True,
    "quadro_no_fundo": True,
    "ajuste": "preencher",  # preencher (corta a sobra), inteiro (com barras) ou esticar
    "modo_leve": True,  # toca uma cópia de até 30 quadros por segundo
}


def ler_json(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def gravar_json(caminho, dados):
    """Troca o arquivo de uma vez, para o motor nunca ler uma versão pela metade."""
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(caminho), prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)


def _do_hidamari():
    """Aproveita o vídeo e o som escolhidos no Hidamari, na primeira vez."""
    for base in (
        os.path.expanduser("~/.var/app/io.github.jeffshee.Hidamari/config"),
        GLib.get_user_config_dir(),
    ):
        antigo = ler_json(os.path.join(base, "hidamari", "config.json"))
        fontes = antigo.get("data_source")
        if antigo.get("mode") == "MODE_VIDEO" and isinstance(fontes, dict):
            return {
                "papel": fontes.get("Default") or "",
                "mudo": bool(antigo.get("is_mute", True)),
                "volume": int(antigo.get("audio_volume", 50)),
                "pausar_maximizado": bool(antigo.get("is_pause_when_maximized", True)),
            }
    return {}


def ler_config():
    if not os.path.exists(CONFIG):
        gravar_json(CONFIG, {**PADRAO, **_do_hidamari()})
    lido = ler_json(CONFIG)
    # Valor de tipo errado (arquivo editado à mão) volta ao padrão.
    config = {k: lido[k] if type(lido.get(k)) is type(v) else v for k, v in PADRAO.items()}
    if config["ajuste"] not in AJUSTES:
        config["ajuste"] = PADRAO["ajuste"]
    return config


def eh_imagem(caminho):
    return caminho.lower().endswith(IMAGENS)


def papel_do_monitor(config, conector):
    escolhido = config["monitores"].get(conector)
    return escolhido if escolhido and os.path.isfile(escolhido) else config["papel"]


def _marca(arquivo, *extra):
    """Identifica o conteúdo: trocar o arquivo muda a marca."""
    try:
        texto = ":".join([arquivo, str(os.stat(arquivo).st_mtime_ns), *map(str, extra)])
    except OSError:
        return None
    return hashlib.sha1(texto.encode()).hexdigest()


def caminho_imagem(pasta, arquivo):
    marca = _marca(arquivo)
    return marca and os.path.join(pasta, marca + ".jpg")


def caminho_leve(video, largura, altura):
    marca = _marca(video, largura, altura)
    return marca and os.path.join(DIR_CACHE, "leve", marca + ".mkv")


def comando(modulo, *args):
    return [sys.executable, "-m", f"miragem.{modulo}", *args]


def iniciar_motor():
    subprocess.Popen(
        comando("motor"),
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        env={**os.environ, "GDK_BACKEND": "x11", "MALLOC_ARENA_MAX": "2"},
    )
