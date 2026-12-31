# SPDX-License-Identifier: GPL-3.0-or-later
"""Liga e desliga um segundo monitor 21 vezes: era o que fazia o Hidamari acumular reprodutores.

Uso, numa sessão X11 (de preferência virtual): python3 testes/teste_monitores.py VIDEO
"""

import json
import os
import re
import sys
import tempfile
from types import SimpleNamespace

pasta = tempfile.mkdtemp()
os.environ.update(XDG_CONFIG_HOME=pasta, XDG_DATA_HOME=pasta, XDG_CACHE_HOME=pasta)
os.environ["GSETTINGS_BACKEND"] = "memory"
os.makedirs(f"{pasta}/miragem")
with open(f"{pasta}/miragem/config.json", "w") as f:
    json.dump({"video": os.path.abspath(sys.argv[1]), "modo_leve": False, "pausar_maximizado": False}, f)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from miragem import motor

GLib, Gtk, Gst = motor.GLib, motor.Gtk, motor.Gst


def monitor(nome, x):
    area = SimpleNamespace(x=x, y=0, width=640, height=720)
    return SimpleNamespace(
        get_geometry=lambda: area, get_model=lambda: nome,
        get_scale_factor=lambda: 1, is_primary=lambda: x == 0,
    )


class GdkFalso:
    """Gdk verdadeiro, com uma lista de monitores controlada pelo teste."""

    monitores = [monitor("A", 0)]
    Display = SimpleNamespace(
        get_default=lambda: SimpleNamespace(
            get_n_monitors=lambda: len(GdkFalso.monitores),
            get_monitor=lambda i: GdkFalso.monitores[i],
        )
    )

    def __getattr__(self, nome):
        return getattr(gdk, nome)


gdk, motor.Gdk = motor.Gdk, GdkFalso()


def medir():
    fios = len(os.listdir("/proc/self/task"))
    with open("/proc/self/smaps_rollup") as f:
        memoria = int(re.search(r"^Pss:\s+(\d+)", f.read(), re.M)[1]) // 1024
    return len(m.telas), fios, memoria


def esperar(segundos):
    GLib.timeout_add(int(segundos * 1000), Gtk.main_quit)
    Gtk.main()


Gst.init(None)
motor.SEGUNDOS_ATE_REPOUSO = 2
m = motor.Motor()
esperar(3)
inicio = medir()
for _ in range(21):
    GdkFalso.monitores = [monitor("A", 0), monitor("B", 640)]
    m._conferir_monitores()
    esperar(0.7)
    assert len(m.telas) == 2
    assert all(t.tocador for t in m.telas.values())
    GdkFalso.monitores = [monitor("A", 0)]
    m._conferir_monitores()
    esperar(0.5)
    assert len(m.telas) == 1
    print(medir()[2], end=" ", flush=True)
print("MB")
esperar(1)
fim = medir()
print("telas, fios, MB no início:", inicio)
print("telas, fios, MB no fim:   ", fim)
assert fim[0] == 1 and fim[1] <= inicio[1] + 2, "sobrou reprodutor"
assert fim[2] <= inicio[2] + 40, "a memória cresceu"

m._bloqueio(*[None] * 5, GLib.Variant("(b)", (True,)))
esperar(motor.SEGUNDOS_ATE_REPOUSO + 2)
print("tela bloqueada:           ", medir())
assert m.telas["A"].tocador is None, "não soltou o reprodutor"
posicao = m.telas["A"].posicao
m._bloqueio(*[None] * 5, GLib.Variant("(b)", (False,)))
esperar(1.5)
assert m.telas["A"].tocador and posicao > 0, "não voltou a tocar"

m.config["mudo"] = False
m._conferir_monitores()
assert m.telas["A"].som
m.sair()
print("tudo certo")
sys.stdout.flush()
os._exit(0)
