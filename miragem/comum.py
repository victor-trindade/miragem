# SPDX-License-Identifier: GPL-3.0-or-later
"""Caminhos, configuração e utilidades sem dependência de interface."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile

from gi.repository import Gio, GLib

APP_ID = "app.miragem.Miragem"
MOTOR_ID = "app.miragem.Motor"
MOTOR_OBJETO = "/app/miragem/Motor"
MOTOR_XML = """<node><interface name="app.miragem.Motor">
<method name="Situacao"><arg type="s" direction="out"/><arg type="s" direction="out"/></method>
<method name="Pausado"><arg type="b" direction="out"/></method>
<method name="AlternarPausa"/>
<signal name="PausaMudou"><arg type="b"/></signal>
</interface></node>"""
BANDEJA_ID = "app.miragem.Bandeja"
AMBIENTE_MOTOR = {"GDK_BACKEND": "x11", "MALLOC_ARENA_MAX": "2"}

DADOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados")
ICONES = os.path.join(DADOS, "icones")

DIR_CONFIG = os.path.join(GLib.get_user_config_dir(), "miragem")
DIR_DADOS = os.path.join(GLib.get_user_data_dir(), "miragem")
DIR_CACHE = os.path.join(GLib.get_user_cache_dir(), "miragem")
CONFIG = os.path.join(DIR_CONFIG, "config.json")
ESTADO = os.path.join(DIR_CONFIG, "estado.json")
AUTOSTART = os.path.join(GLib.get_user_config_dir(), "autostart", f"{APP_ID}.desktop")

DIR_VIDEOS = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS) or GLib.get_home_dir()
DIR_IMAGENS = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or GLib.get_home_dir()


def _nome_local(pasta, padrao):
    """O nome da pasta no idioma do sistema, como Vídeos ou Videos."""
    return padrao if pasta == GLib.get_home_dir() else os.path.basename(pasta)


PASTA = os.path.join(GLib.get_home_dir(), "Miragem")
PASTA_VIDEOS = os.path.join(PASTA, _nome_local(DIR_VIDEOS, "Vídeos"))
PASTA_IMAGENS = os.path.join(PASTA, _nome_local(DIR_IMAGENS, "Imagens"))
# Onde a versão 1.4.0 guardava. Com arquivos, continuam valendo.
ANTIGAS = [p for p in (os.path.join(d, "Miragem") for d in (DIR_VIDEOS, DIR_IMAGENS)) if p != PASTA]
HIDAMARI = os.path.join(DIR_VIDEOS, "Hidamari")
FUNDOS = "/usr/share/backgrounds"
VIDEOS = (".mp4", ".m4v", ".mkv", ".webm", ".mov", ".avi", ".ogv")
IMAGENS = (".jpg", ".jpeg", ".png", ".webp")

# Ajuste à tela -> nome equivalente no GNOME
AJUSTES = {"preencher": "zoom", "inteiro": "scaled", "esticar": "stretched"}

PADRAO = {
    "ativo": True,
    "papel": "",  # vídeo ou imagem dos monitores sem escolha própria
    "monitores": {},  # conector -> vídeo ou imagem
    "pastas": [],  # pastas fora de ~/Miragem que já foram lidas
    "aviso_steam": False,  # já contou que achou os vídeos da Steam
    "extras": [],  # arquivos adicionados de fora das pastas
    "mudo": True,
    "volume": 50,
    "pausar_maximizado": True,
    "quadro_no_fundo": True,
    "ajuste": "preencher",  # preencher (corta a sobra), inteiro (com barras) ou esticar
    "bandeja": True,
    "parados": [],  # vídeos usados como imagem
    "modo_leve": True,  # toca uma cópia de até 30 quadros por segundo
    "placa": False,  # decodifica na placa de vídeo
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


def nome_do_arquivo(caminho):
    return os.path.splitext(os.path.basename(caminho))[0].replace("_", " ")


def _subpastas():
    try:
        nomes = sorted(n for n in os.listdir(PASTA) if not n.startswith("."))
    except OSError:
        return []
    pastas_ = [p for p in (os.path.join(PASTA, n) for n in nomes) if os.path.isdir(p)]
    return sorted(pastas_, key=lambda p: p != PASTA_VIDEOS)


def pastas(config):
    """Pastas da biblioteca que existem. Em ~/Miragem vale qualquer subpasta, com qualquer nome."""
    todas = [*_subpastas(), PASTA, *config["pastas"], *ANTIGAS, HIDAMARI, FUNDOS]
    return [p for p in dict.fromkeys(todas) if os.path.isdir(p)]


def pastas_a_lembrar(config):
    """Vídeos vira Videos se o sistema mudar de idioma; o caminho guardado continua valendo."""
    return list(dict.fromkeys(p for p in (*config["pastas"], *ANTIGAS, HIDAMARI) if os.path.isdir(p)))


def listar_papeis(config):
    achados = []
    for pasta in pastas(config):
        achados += [
            os.path.join(pasta, n)
            for n in sorted(os.listdir(pasta), key=str.lower)
            if n.lower().endswith(VIDEOS + IMAGENS)
        ]
    achados += [v for v in config["extras"] if v not in achados and os.path.isfile(v)]
    return achados


def eh_estatico(config, papel):
    """Imagem, ou vídeo que a pessoa escolheu usar como imagem."""
    return eh_imagem(papel) or papel in config["parados"]


def quadro_parado(video):
    """Onde fica o quadro de um vídeo usado como imagem."""
    return caminho_imagem(os.path.join(DIR_DADOS, "estaticos"), video)


def gerar_quadro_parado(video):
    """Tira o quadro se ainda não houver. Devolve o caminho, ou None se não deu."""
    imagem = quadro_parado(video)
    if imagem and not os.path.exists(imagem):
        try:
            subprocess.run(
                comando("quadro", video, imagem, "0", "claro"),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
    return imagem if imagem and os.path.exists(imagem) else None


def com_quadros(config):
    """A configuração como o motor a usa: vídeo parado vira o arquivo do quadro dele."""
    def trocar(papel):
        return (papel in config["parados"] and gerar_quadro_parado(papel)) or papel

    return {
        **config,
        "papel": trocar(config["papel"]),
        "monitores": {c: trocar(p) for c, p in config["monitores"].items()},
    }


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


def pedir_nome(conexao, nome):
    """Falso se outro processo já tem o nome no D-Bus; não entra na fila."""
    resposta = conexao.call_sync(
        "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "RequestName",
        GLib.Variant("(su)", (nome, 4)), None, Gio.DBusCallFlags.NONE, -1, None,
    )
    return resposta.unpack()[0] == 1


def criar_pastas():
    # Com alguma subpasta, não cria outro par: o idioma do sistema pode ter mudado.
    for pasta in () if _subpastas() else (PASTA_VIDEOS, PASTA_IMAGENS):
        try:
            os.makedirs(pasta, exist_ok=True)
        except OSError:
            pass  # sem permissão ou sem espaço: a biblioteca segue com as outras
    for pasta in ANTIGAS:
        try:
            os.rmdir(pasta)  # só tira se estiver vazia
        except OSError:
            pass


def vigiar_config(ao_mudar):
    """Chama ao_mudar quando a configuração é gravada. Guarde o retorno."""
    os.makedirs(DIR_CONFIG, exist_ok=True)
    vigia = Gio.File.new_for_path(DIR_CONFIG).monitor_directory(
        Gio.FileMonitorFlags.WATCH_MOVES, None
    )
    espera = 0

    def avisar():
        nonlocal espera
        espera = 0
        ao_mudar()
        return GLib.SOURCE_REMOVE

    def mudou(_vigia, arquivo, outro, _evento):
        nonlocal espera
        if CONFIG in (arquivo.get_path(), outro.get_path() if outro else None) and not espera:
            espera = GLib.timeout_add(150, avisar)

    vigia.connect("changed", mudou)
    return vigia


def comando(modulo, *args):
    return [sys.executable, "-m", f"miragem.{modulo}", *args]


def iniciar_motor():
    subprocess.Popen(
        comando("motor"),
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        env={**os.environ, **AMBIENTE_MOTOR},
    )
