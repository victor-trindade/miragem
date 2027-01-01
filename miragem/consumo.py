# SPDX-License-Identifier: GPL-3.0-or-later
"""Quanto o papel de parede gasta, e a página que mostra isso.

Tudo em porcentagem do computador inteiro. Os números vêm do /proc, só enquanto a janela
do Miragem está aberta. A própria janela conta em "outros programas".
"""

import os
import time
from collections import deque, namedtuple

from gi.repository import Gdk, GLib, Graphene, Gsk, Gtk

from miragem.idioma import _, numero

SEGUNDOS = 3
PONTOS = 100  # cinco minutos
ESCALAS = (1, 2, 5, 10, 20, 50, 100)
ROSA, LARANJA, CINZA = "#ff4f8b", "#ff9a5a", "#8f8f9c"

# Porcentagens do computador inteiro. As do processador são None na primeira leitura.
Leitura = namedtuple("Leitura", "mb total_mb memoria memoria_outros processador processador_outros")


def porcento(valor):
    """1.2% abaixo de 10, 45% acima: o Miragem costuma ser a parte pequena."""
    if 0 < valor < 0.1:
        return _("less than {number}%").format(number=numero(0.1, 1))
    return numero(valor, 1 if 0 < valor < 9.95 else 0) + "%"


def tamanho(mb):
    return numero(mb) + " MB" if mb < 1024 else numero(mb / 1024, 1) + " GB"


class Medidor:
    def __init__(self):
        self.historico = deque(maxlen=PONTOS)  # (% da memória, % do processador)
        self.anterior = None
        self.ultima = None

    @staticmethod
    def _computador():
        """Memória total e disponível em MB; tempo ocupado e total do processador."""
        memoria = {}
        with open("/proc/meminfo", encoding="ascii") as f:
            for linha in f:
                nome, valor = linha.split(":")
                memoria[nome] = int(valor.split()[0]) / 1024
                if nome == "MemAvailable":
                    break
        with open("/proc/stat", encoding="ascii") as f:
            # usuário, nice, sistema, parado, espera de disco, irq, softirq, steal
            tempos = [int(n) for n in f.readline().split()[1:9]]
        return memoria["MemTotal"], memoria["MemAvailable"], sum(tempos) - tempos[3] - tempos[4], sum(tempos)

    def ler(self, pid):
        """Leitura de agora; sem processo, a parte do Miragem é zero."""
        agora = time.monotonic()
        if self.anterior and self.anterior[0] == pid and agora - self.anterior[1] < 1:
            return self.ultima
        try:
            mb = usado = 0
            if pid:
                with open(f"/proc/{pid}/smaps_rollup", encoding="ascii") as f:
                    mb = next(int(linha.split()[1]) for linha in f if linha.startswith("Pss:")) / 1024
                with open(f"/proc/{pid}/stat", encoding="utf-8") as f:
                    campos = f.read().rpartition(")")[2].split()
                usado = int(campos[11]) + int(campos[12])
            total, disponivel, ocupado, tempo = self._computador()
        except (OSError, StopIteration):
            return None
        meu = outros = None
        if self.anterior and self.anterior[0] == pid and tempo > self.anterior[4]:
            _pid, _quando, usado_antes, ocupado_antes, tempo_antes = self.anterior
            passou = tempo - tempo_antes
            meu = min(100, max(0, 100 * (usado - usado_antes) / passou))
            outros = min(100 - meu, max(0, 100 * (ocupado - ocupado_antes) / passou - meu))
        self.anterior = (pid, agora, usado, ocupado, tempo)
        memoria = 100 * mb / total
        self.ultima = Leitura(
            mb, total, memoria, max(0, 100 * (total - disponivel) / total - memoria), meu, outros
        )
        if meu is not None:
            self.historico.append((memoria, meu))
        return self.ultima


def _cor(texto, alfa=1.0):
    cor = Gdk.RGBA()
    cor.parse(texto)
    cor.alpha = alfa
    return cor


class Barra(Gtk.Widget):
    """O computador inteiro: Miragem, outros programas e livre."""

    def __init__(self, cor):
        super().__init__(hexpand=True, height_request=16)
        self.cor = cor
        self.meu = self.outros = 0

    def mostrar(self, meu, outros):
        self.meu, self.outros = meu, outros
        self.queue_draw()

    def do_snapshot(self, tela):
        largura, altura = self.get_width(), self.get_height()
        canto = Gsk.RoundedRect()
        canto.init_from_rect(Graphene.Rect().init(0, 0, largura, altura), altura / 2)
        tela.push_rounded_clip(canto)
        tela.append_color(_cor(CINZA, 0.22), Graphene.Rect().init(0, 0, largura, altura))
        # A parte do Miragem é pequena; com menos que isto, ela sumiria na barra.
        meu = max(8, largura * self.meu / 100) if self.meu > 0 else 0
        outros = min(largura - meu, largura * self.outros / 100)
        tela.append_color(_cor(CINZA), Graphene.Rect().init(meu, 0, outros, altura))
        if meu:
            tela.append_color(_cor(self.cor), Graphene.Rect().init(0, 0, meu, altura))
        tela.pop()


class Grafico(Gtk.Widget):
    """Linha com a área preenchida; o ponto mais novo fica à direita."""

    def __init__(self, cor):
        super().__init__(hexpand=True, height_request=44)
        self.cor = cor
        self.valores = []
        self.teto = ESCALAS[0]

    def mostrar(self, valores):
        self.valores = list(valores)
        maior = max(self.valores, default=0)
        self.teto = next((e for e in ESCALAS if e >= maior * 1.1), 100)
        self.queue_draw()

    def do_snapshot(self, tela):
        largura, altura = self.get_width(), self.get_height()
        for y in (0, altura - 1):
            tela.append_color(_cor(CINZA, 0.3), Graphene.Rect().init(0, y, largura, 1))
        if len(self.valores) < 2:
            return
        passo = largura / (PONTOS - 1)
        inicio = largura - passo * (len(self.valores) - 1)
        pontos = [
            (inicio + i * passo, 2 + (altura - 4) * (1 - min(1, v / self.teto)))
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
        traco = Gsk.Stroke.new(2)
        traco.set_line_join(Gsk.LineJoin.ROUND)
        traco.set_line_cap(Gsk.LineCap.ROUND)
        tela.append_stroke(linha.to_path(), traco, _cor(self.cor))


def _texto(*classes, **opcoes):
    rotulo = Gtk.Label(**{"xalign": 0, "wrap": True, **opcoes})
    for classe in classes:
        rotulo.add_css_class(classe)
    return rotulo


class Cartao(Gtk.Box):
    def __init__(self, titulo, cor, classe):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.add_css_class("cartao-consumo")
        self.cor = cor
        self.valor = _texto("valor", classe, label="–")
        self.detalhe = _texto("detalhe")
        self.barra = Barra(cor)
        self.legenda = _texto("legenda-consumo")
        self.grafico = Grafico(cor)
        self.escala = _texto("nota", xalign=1, hexpand=True, wrap=False)
        topo = Gtk.Box(margin_top=6)
        topo.append(_texto("nota", label=_("Miragem, last 5 minutes"), wrap=False))
        topo.append(self.escala)
        for item in (
            _texto("titulo", label=titulo), self.valor, self.detalhe,
            self.barra, self.legenda, topo, self.grafico,
        ):
            self.append(item)

    def mostrar(self, meu, outros, detalhe, historico):
        self.valor.set_label(_("measuring…") if meu is None else porcento(meu))
        self.detalhe.set_label(detalhe)
        meu, outros = meu or 0, outros or 0
        self.barra.mostrar(meu, outros)
        partes = (
            (self.cor, "Miragem", meu), (CINZA, _("Others"), outros),
            (CINZA + "55", _("Free"), max(0, 100 - meu - outros)),
        )
        self.legenda.set_markup("   ".join(
            f'<span color="{cor}">●</span>\u00a0{nome}\u00a0{GLib.markup_escape_text(porcento(v)).replace(" ", chr(160))}'
            for cor, nome, v in partes
        ))
        self.grafico.mostrar(historico)
        self.escala.set_label(_("scale up to {number}%").format(number=self.grafico.teto))


class TelaConsumo(Gtk.ScrolledWindow):
    def __init__(self):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        self.onde = _texto("onde")
        self.memoria = Cartao(_("RAM"), ROSA, "ram")
        self.processador = Cartao(_("Processor"), LARANJA, "cpu")
        caixa = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=14,
            margin_top=6, margin_bottom=22, margin_start=16, margin_end=16,
        )
        nota = _texto("nota", label=_(
            # xgettext:no-python-format
            "100% is the whole computer. The chart only records while this window is open, "
            "and the window counts under Others."
        ))
        for item in (self.onde, self.memoria, self.processador, nota):
            caixa.append(item)
        self.set_child(caixa)

    def mostrar(self, leitura, historico, onde):
        self.onde.set_label(onde)
        if leitura is None:
            return
        self.memoria.mostrar(
            leitura.memoria, leitura.memoria_outros,
            _("{used} of {total}").format(
                used=tamanho(leitura.mb), total=tamanho(leitura.total_mb)
            ),
            [m for m, _p in historico],
        )
        self.processador.mostrar(
            leitura.processador, leitura.processador_outros,
            _("of all {number} cores together").format(number=os.cpu_count()), [p for _m, p in historico],
        )
