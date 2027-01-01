# SPDX-License-Identifier: GPL-3.0-or-later
"""Vídeos do Wallpaper Engine que a Steam já baixou neste computador.

Só leitura: nada da Steam é copiado, movido ou alterado. Cada item tem um project.json
escrito por quem o publicou, então ele é tratado como dado não confiável: os caminhos não
podem sair da pasta do item, e os textos são limpos e nunca viram marcação na tela.
"""

import json
import os
import re
import unicodedata
from collections import namedtuple

from gi.repository import GLib

from miragem.idioma import _

WALLPAPER_ENGINE = "431960"
CASA = GLib.get_home_dir()
# Steam do .deb e da Valve, Flatpak e Snap.
RAIZES = [os.path.join(CASA, *partes) for partes in (
    (".local", "share", "Steam"),
    (".steam", "steam"),
    (".steam", "debian-installation"),
    (".var", "app", "com.valvesoftware.Steam", "data", "Steam"),
    (".var", "app", "com.valvesoftware.Steam", ".local", "share", "Steam"),
    ("snap", "steam", "common", ".local", "share", "Steam"),
)]
TAMANHO_MAXIMO = 8 * 1024 * 1024
VIDEOS = (".mp4", ".m4v", ".mkv", ".webm", ".mov", ".avi", ".wmv", ".ogv")
PREVIAS = (".jpg", ".jpeg", ".png", ".gif", ".webp")

# Categorias do Wallpaper Engine. Outras aparecem como vieram.
CATEGORIAS = {
    "abstract": _("Abstract"), "animal": _("Animals"), "anime": _("Anime"),
    "cartoon": _("Cartoon"), "cgi": _("CGI"), "cyberpunk": _("Cyberpunk"),
    "fantasy": _("Fantasy"), "game": _("Games"), "girls": _("Girls"), "guys": _("Guys"),
    "landscape": _("Landscape"), "medieval": _("Medieval"), "memes": _("Memes"),
    "mmd": _("MMD"), "music": _("Music"), "nature": _("Nature"),
    "pixel art": _("Pixel art"), "relaxing": _("Relaxing"), "retro": _("Retro"),
    "sci-fi": _("Sci-Fi"), "sports": _("Sports"), "technology": _("Technology"),
    "television": _("Television"), "vehicle": _("Vehicles"),
}
SEM_CATEGORIA = ("", "unspecified")

Item = namedtuple("Item", "video titulo previa categorias")


def bibliotecas():
    """Pastas onde a Steam instala, inclusive em outros discos."""
    achadas = {}
    for raiz in RAIZES:
        if not os.path.isdir(raiz):
            continue
        achadas.setdefault(os.path.realpath(raiz))
        for pasta in ("steamapps", "config"):
            try:
                with open(os.path.join(raiz, pasta, "libraryfolders.vdf"), encoding="utf-8", errors="replace") as f:
                    texto = f.read(TAMANHO_MAXIMO)
            except OSError:
                continue
            # Formato atual: "path" "/disco"; antigo: "1" "/disco".
            for caminho in re.findall(r'"(?:path|\d+)"\s+"((?:[^"\\]|\\.)*)"', texto):
                caminho = re.sub(r"\\(.)", r"\1", caminho)
                if os.path.isabs(caminho) and os.path.isdir(caminho):
                    achadas.setdefault(os.path.realpath(caminho))
    return list(achadas)


def pastas():
    todas = (os.path.join(b, "steamapps", "workshop", "content", WALLPAPER_ENGINE) for b in bibliotecas())
    return [p for p in todas if os.path.isdir(p)]


def eh_da_steam(papel):
    return f"/workshop/content/{WALLPAPER_ENGINE}/" in papel


def _limpar(texto, maximo):
    """Uma linha só, sem caracteres de controle nem de direção de texto."""
    if not isinstance(texto, str):
        return ""
    visivel = "".join(" " if c.isspace() else c for c in texto if c.isspace() or unicodedata.category(c)[0] != "C")
    visivel = " ".join(visivel.split())
    return visivel if len(visivel) <= maximo else visivel[:maximo - 1].rstrip() + "…"


def _arquivo(pasta, nome, extensoes):
    """O caminho do arquivo, só se ele estiver mesmo dentro da pasta do item."""
    if not isinstance(nome, str) or "\0" in nome or not nome.lower().endswith(extensoes):
        return None
    raiz = os.path.realpath(pasta)
    caminho = os.path.realpath(os.path.join(raiz, nome.replace("\\", "/")))
    return caminho if caminho.startswith(raiz + os.sep) and os.path.isfile(caminho) else None


def ler_item(pasta):
    """Item de vídeo; False se for de outro tipo; None se não der para ler."""
    try:
        with open(os.path.join(pasta, "project.json"), "rb") as f:
            dados = json.loads(f.read(TAMANHO_MAXIMO).decode("utf-8-sig", "replace"))
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(dados, dict):
        return None
    if str(dados.get("type", "")).lower() != "video":
        return False
    video = _arquivo(pasta, dados.get("file"), VIDEOS)
    if video is None:
        return None
    tags = dados.get("tags")
    tags = [_limpar(t, 30) for t in tags[:10]] if isinstance(tags, list) else []
    categorias = [CATEGORIAS.get(t.lower(), t) for t in tags if t.lower() not in SEM_CATEGORIA]
    return Item(
        video,
        _limpar(dados.get("title"), 100) or os.path.basename(pasta),
        _arquivo(pasta, dados.get("preview"), PREVIAS),
        tuple(dict.fromkeys(categorias)),
    )


def ler():
    """(vídeos em ordem de título, quantos itens só funcionam no Wallpaper Engine)"""
    itens, de_fora = {}, 0
    for pasta in pastas():
        try:
            nomes = os.listdir(pasta)
        except OSError:
            continue
        for nome in nomes:
            item = ler_item(os.path.join(pasta, nome))
            if item:
                itens[item.video] = item
            elif item is False:
                de_fora += 1
    return sorted(itens.values(), key=lambda i: (i.titulo.casefold(), i.video)), de_fora


def titulo(papel):
    """Título de um item só, sem ler a biblioteca toda."""
    inicio, marca, resto = papel.partition(f"/workshop/content/{WALLPAPER_ENGINE}/")
    item = ler_item(inicio + marca + resto.split("/")[0]) if marca else None
    return item.titulo if item else None


def sem_acento(texto):
    partes = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in partes if not unicodedata.combining(c))
