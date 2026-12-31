# SPDX-License-Identifier: GPL-3.0-or-later
"""Quanto o papel de parede gasta, e a tela que mostra isso.

Os números vêm do /proc, só enquanto a janela do Miragem está aberta. A própria janela
fica fora da conta.
"""

import os
import time
from collections import deque

from gi.repository import Adw, Gdk, Graphene, Gsk, Gtk

SEGUNDOS = 3
PONTOS = 100  # cinco minutos


class Medidor:
    def __init__(self):
        self.historico = deque(maxlen=PONTOS)  # (MB, % de um núcleo)
        self.anterior = None

    def ler(self, pid):
        """(MB, %) agora; a porcentagem é None na primeira leitura de um processo."""
        if not pid:
            self.anterior = None
            self.historico.append((0, 0))
            return 0, 0
        try:
            with open(f"/proc/{pid}/smaps_rollup", encoding="ascii") as f:
                kb = next(int(linha.split()[1]) for linha in f if linha.startswith("Pss:"))
            with open(f"/proc/{pid}/stat", encoding="utf-8") as f:
                campos = f.read().rpartition(")")[2].split()
        except (OSError, StopIteration):
            return None
        usado = (int(campos[11]) + int(campos[12])) / os.sysconf("SC_CLK_TCK")
        agora, parte = time.monotonic(), None
        if self.anterior and self.anterior[0] == pid:
            _pid, antes, usado_antes = self.anterior
            if agora - antes < 1:
                return kb / 1024, self.historico[-1][1] if self.historico else None
            parte = max(0, 100 * (usado - usado_antes) / (agora - antes))
        self.anterior = (pid, agora, usado)
        if parte is not None:
            self.historico.append((kb / 1024, parte))
        return kb / 1024, parte


def _cor(texto, alfa=1.0):
    cor = Gdk.RGBA()
    cor.parse(texto)
    cor.alpha = alfa
    return cor


class Grafico(Gtk.Widget):
    """Linha com a área preenchida; o ponto mais novo fica à direita."""

    def __init__(self, cor, piso):
        super().__init__(hexpand=True, height_request=72)
        self.cor, self.piso = cor, piso
        self.valores = []

    def mostrar(self, valores):
        self.valores = list(valores)
        self.queue_draw()

    def do_snapshot(self, tela):
        largura, altura = self.get_width(), self.get_height()
        fraca = _cor("#888888", 0.25)
        for parte in (0.0, 0.5, 1.0):
            y = round(parte * (altura - 1))
            tela.append_color(fraca, Graphene.Rect().init(0, y, largura, 1))
        if len(self.valores) < 2:
            return
        teto = max(self.piso, max(self.valores) * 1.15)
        passo = largura / (PONTOS - 1)
        inicio = largura - passo * (len(self.valores) - 1)
        pontos = [
            (inicio + i * passo, 2 + (altura - 4) * (1 - v / teto))
            for i, v in enumerate(self.valores)
        ]
        linha, area = Gsk.PathBuilder.new(), Gsk.PathBuilder.new()
        linha.move_to(*pontos[0])
        area.move_to(pontos[0][0], altura)
        area.line_to(*pontos[0])
        for ponto in pontos[1:]:
            linha.line_to(*ponto)
            area.line_to(*ponto)
        area.line_to(largura, altura)
        area.close()
        tela.append_fill(area.to_path(), Gsk.FillRule.WINDING, _cor(self.cor, 0.22))
        traco = Gsk.Stroke.new(2.5)
        traco.set_line_join(Gsk.LineJoin.ROUND)
        traco.set_line_cap(Gsk.LineCap.ROUND)
        tela.append_stroke(linha.to_path(), traco, _cor(self.cor))


def _texto(classe, **opcoes):
    rotulo = Gtk.Label(xalign=0, wrap=True, **opcoes)
    rotulo.add_css_class(classe)
    return rotulo


class TelaConsumo(Adw.Dialog):
    def __init__(self):
        super().__init__(title="Consumo", content_width=460)
        self.memoria, self.grafico_memoria, um = self._cartao("Memória RAM", "#ff4f8b", 100, "ram")
        self.processador, self.grafico_processador, dois = self._cartao(
            "Processador", "#ff9a5a", 50, "cpu"
        )
        self.onde = _texto("onde")
        caixa = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=14,
            margin_top=6, margin_bottom=22, margin_start=20, margin_end=20,
        )
        nota = _texto("nota", label="Últimos 5 minutos, enquanto o Miragem está aberto. "
                                    "Conta só o papel de parede, sem esta janela.")
        for item in (self.onde, um, dois, nota):
            caixa.append(item)
        vista = Adw.ToolbarView(content=caixa)
        vista.add_top_bar(Adw.HeaderBar())
        self.set_child(vista)

    def _cartao(self, titulo, cor, piso, classe):
        valor = _texto("valor", label="–")
        valor.add_css_class(classe)
        grafico = Grafico(cor, piso)
        cartao = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        cartao.add_css_class("cartao-consumo")
        for item in (_texto("titulo", label=titulo), valor, grafico):
            cartao.append(item)
        return valor, grafico, cartao

    def mostrar(self, leitura, historico, onde):
        megas, parte = leitura or (0, None)
        self.memoria.set_label(f"{megas:.0f} MB")
        self.processador.set_label("medindo…" if parte is None else f"{parte:.0f}% de um núcleo")
        self.grafico_memoria.mostrar(m for m, _p in historico)
        self.grafico_processador.mostrar(p for _m, p in historico)
        self.onde.set_label(onde)
