# SPDX-License-Identifier: GPL-3.0-or-later
"""Lê uma Steam de mentira, com itens bons e maliciosos: python3 testes/teste_steam.py"""

import json
import os
import sys
import tempfile

CASA = tempfile.mkdtemp()
os.environ["HOME"] = CASA
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from miragem import steam  # noqa: E402

RAIZ = os.path.join(CASA, ".local/share/Steam")
DISCO = os.path.join(CASA, 'disco "2"')
FLATPAK = os.path.join(CASA, ".var/app/com.valvesoftware.Steam/.local/share/Steam")
CONTEUDO = "steamapps/workshop/content/431960"


def item(base, numero, projeto, *arquivos):
    pasta = os.path.join(base, CONTEUDO, numero)
    os.makedirs(pasta)
    for arquivo in arquivos:
        open(os.path.join(pasta, arquivo), "w").close()
    with open(os.path.join(pasta, "project.json"), "w", encoding="utf-8") as f:
        f.write(projeto if isinstance(projeto, str) else json.dumps(projeto))
    return pasta


os.makedirs(os.path.join(RAIZ, "steamapps"))
os.makedirs(os.path.join(CASA, ".steam"))
os.symlink(RAIZ, os.path.join(CASA, ".steam/steam"))  # a mesma Steam por outro caminho
with open(os.path.join(RAIZ, "steamapps/libraryfolders.vdf"), "w", encoding="utf-8") as f:
    escapado = DISCO.replace(chr(34), chr(92) + chr(34))
    f.write(f'"libraryfolders" {{ "0" {{ "path" "{RAIZ}" }} "1" {{ "path" "{escapado}" }} }}')
segredo = os.path.join(CASA, "segredo.mp4")
open(segredo, "w").close()

bom = {"title": "Chuva", "type": "Video", "file": "a.mp4", "preview": "p.gif", "tags": ["Nature", "Unspecified"]}
item(RAIZ, "1", bom, "a.mp4", "p.gif")
item(DISCO, "2", {**bom, "title": "<b>Zebra</b>\n\u202eoã\x07 x", "tags": "Nature", "preview": "../1/p.gif"}, "a.mp4")
item(FLATPAK, "3", {"type": "video", "file": "a.mp4", "title": 7, "tags": [1, None, "Retro"]}, "a.mp4")
item(RAIZ, "4", {"type": "scene", "file": "scene.json"})
item(RAIZ, "5", {"type": "web", "file": "index.html"})
item(RAIZ, "6", {**bom, "file": segredo})
item(RAIZ, "7", {**bom, "file": "../../../../../../../../segredo.mp4"})
os.symlink(segredo, os.path.join(item(RAIZ, "8", {**bom, "file": "link.mp4"}), "link.mp4"))
item(RAIZ, "9", {**bom, "file": "a.sh"}, "a.sh")
item(RAIZ, "10", "{quebrado")
item(RAIZ, "11", "[" * 100000)
item(RAIZ, "12", "[]")
item(RAIZ, "13", {**bom, "file": ["a.mp4"]}, "a.mp4")
item(RAIZ, "14", {**bom, "file": "a\x00.mp4"})
os.makedirs(os.path.join(RAIZ, CONTEUDO, "15"))

itens, de_fora = steam.ler()
achados = {os.path.basename(os.path.dirname(i.video)): i for i in itens}
assert sorted(achados) == ["1", "2", "3"], sorted(achados)
assert de_fora == 2, de_fora
assert achados["1"].titulo == "Chuva" and achados["1"].previa.endswith("/1/p.gif")
assert achados["1"].categorias == (steam.CATEGORIAS["nature"],)
assert achados["2"].titulo == "<b>Zebra</b> oã x", repr(achados["2"].titulo)
assert achados["2"].previa is None and achados["2"].categorias == ()
assert achados["3"].titulo == "3" and achados["3"].categorias == (steam.CATEGORIAS["retro"],)
assert steam.titulo(achados["1"].video) == "Chuva" and steam.titulo("/a/b.mp4") is None
assert steam.sem_acento("Pôr do Sol") == "por do sol"
print("steam certa")
