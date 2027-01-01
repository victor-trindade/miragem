# SPDX-License-Identifier: GPL-3.0-or-later
"""Ícone na bandeja do sistema (StatusNotifierItem), falado direto pelo D-Bus.

Com vídeo, vive dentro do motor. Com imagem estática não há motor, e este módulo roda
sozinho: python -m miragem.bandeja. Só usa Gio, sem GTK nem GStreamer, para pesar pouco.
"""

import logging
import os
import signal
import subprocess
import sys

from gi.repository import Gio, GLib

from miragem import comum, steam
from miragem.idioma import _

log = logging.getLogger("miragem")

VIGIA = "org.kde.StatusNotifierWatcher"
ITEM, MENU = "/StatusNotifierItem", "/MenuBar"
INTERFACES = Gio.DBusNodeInfo.new_for_xml("""
<node>
  <interface name="org.kde.StatusNotifierItem">
    <property name="Category" type="s" access="read"/>
    <property name="Id" type="s" access="read"/>
    <property name="Title" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="IconName" type="s" access="read"/>
    <property name="IconThemePath" type="s" access="read"/>
    <property name="ItemIsMenu" type="b" access="read"/>
    <property name="Menu" type="o" access="read"/>
    <method name="Activate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
    <method name="SecondaryActivate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
    <method name="ContextMenu"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
    <method name="Scroll"><arg type="i" direction="in"/><arg type="s" direction="in"/></method>
  </interface>
  <interface name="com.canonical.dbusmenu">
    <property name="Version" type="u" access="read"/>
    <property name="TextDirection" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="IconThemePath" type="as" access="read"/>
    <method name="GetLayout">
      <arg type="i" direction="in"/><arg type="i" direction="in"/><arg type="as" direction="in"/>
      <arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/>
    </method>
    <method name="GetGroupProperties">
      <arg type="ai" direction="in"/><arg type="as" direction="in"/>
      <arg type="a(ia{sv})" direction="out"/>
    </method>
    <method name="GetProperty">
      <arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="out"/>
    </method>
    <method name="Event">
      <arg type="i" direction="in"/><arg type="s" direction="in"/>
      <arg type="v" direction="in"/><arg type="u" direction="in"/>
    </method>
    <method name="EventGroup">
      <arg type="a(isvu)" direction="in"/><arg type="ai" direction="out"/>
    </method>
    <method name="AboutToShow"><arg type="i" direction="in"/><arg type="b" direction="out"/></method>
    <method name="AboutToShowGroup">
      <arg type="ai" direction="in"/><arg type="ai" direction="out"/><arg type="ai" direction="out"/>
    </method>
    <signal name="LayoutUpdated"><arg type="u"/><arg type="i"/></signal>
  </interface>
</node>""").interfaces

RAIZ, ABRIR, PAUSAR, PROXIMO, TROCAR, DESLIGAR, SEPARADOR, OCULTAR, VOLTAR = range(9)
PRIMEIRO_PAPEL = 100


def abrir_janela():
    ambiente = {k: v for k, v in os.environ.items() if k not in ("GDK_BACKEND", "MALLOC_ARENA_MAX")}
    subprocess.Popen(comum.comando("janela"), env=ambiente, start_new_session=True)


def mudar_config(**mudancas):
    comum.gravar_json(comum.CONFIG, {**comum.ler_config(), **mudancas})


class Bandeja:
    def __init__(self, conexao, pausado=None, alternar_pausa=None):
        """pausado e alternar_pausa são funções do motor; sem vídeo, ficam de fora."""
        self.conexao = conexao
        self.pausado, self.alternar_pausa = pausado, alternar_pausa
        self.revisao = 1
        self.papeis = []
        self.registros = [
            conexao.register_object(ITEM, INTERFACES[0], self._item, self._propriedade, None),
            conexao.register_object(MENU, INTERFACES[1], self._menu, self._propriedade, None),
        ]
        # O vigia some e volta quando a barra do sistema reinicia: registra de novo.
        self.vigia = Gio.bus_watch_name_on_connection(
            conexao, VIGIA, Gio.BusNameWatcherFlags.NONE, self._registrar, None
        )

    def _registrar(self, conexao, _nome, _dono):
        conexao.call(
            VIGIA, "/StatusNotifierWatcher", VIGIA, "RegisterStatusNotifierItem",
            GLib.Variant("(s)", (ITEM,)), None, Gio.DBusCallFlags.NONE, -1, None, None,
        )

    def remover(self):
        Gio.bus_unwatch_name(self.vigia)
        for registro in self.registros:
            self.conexao.unregister_object(registro)
        # A bandeja só esquece o ícone quando o dono sai do D-Bus ou avisa que sumiu.
        self.conexao.emit_signal(
            None, ITEM, "org.kde.StatusNotifierItem", "NewStatus", GLib.Variant("(s)", ("Passive",))
        )

    def atualizar(self):
        self.revisao += 1
        self.conexao.emit_signal(
            None, MENU, "com.canonical.dbusmenu", "LayoutUpdated",
            GLib.Variant("(ui)", (self.revisao, RAIZ)),
        )

    def _propriedade(self, _con, _de, _objeto, interface, nome):
        valores = {
            "Category": ("s", "ApplicationStatus"),
            "Id": ("s", "miragem"),
            "Title": ("s", "Miragem"),
            "Status": ("s", "Active" if interface.endswith("Item") else "normal"),
            "IconName": ("s", comum.APP_ID),
            "ItemIsMenu": ("b", False),
            _("Menu"): ("o", MENU),
            "Version": ("u", 3),
            "TextDirection": ("s", "ltr"),
            "IconThemePath": ("s", comum.ICONES) if interface.endswith("Item") else ("as", []),
        }
        return GLib.Variant(*valores[nome])

    def _item(self, _con, _de, _objeto, _interface, metodo, _dados, chamada):
        if metodo in ("Activate", "SecondaryActivate"):
            abrir_janela()
        chamada.return_value(None)

    # --- menu ---

    def _itens(self):
        """id -> (propriedades, filhos)"""
        config = comum.ler_config()
        # Congela a lista: o clique chega pelo número do item.
        self.papeis = comum.listar_papeis(config)
        da_steam = steam.eh_da_steam(config["papel"])
        if da_steam:  # da Steam, só o que está em uso: podem ser centenas
            self.papeis.insert(0, config["papel"])
        itens = {
            ABRIR: ({"label": _("Open Miragem")}, []),
            PROXIMO: ({"label": _("Next wallpaper"), "enabled": da_steam or len(self.papeis) > 1}, []),
            TROCAR: (
                {"label": _("Choose wallpaper"), "children-display": "submenu",
                 "enabled": bool(self.papeis)},
                [PRIMEIRO_PAPEL + i for i in range(len(self.papeis))],
            ),
            SEPARADOR: ({"type": "separator"}, []),
            OCULTAR: ({"label": _("Hide this icon")}, []),
            DESLIGAR: ({"label": _("Turn off")}, []),
        }
        if config["papel"] in config["parados"]:
            itens[VOLTAR] = ({"label": _("Back to video")}, [])
        if self.alternar_pausa:
            texto = _("Resume video") if self.pausado() else _("Pause video")
            itens[PAUSAR] = ({"label": texto}, [])
        for i, papel in enumerate(self.papeis):
            tipo = "" if comum.eh_estatico(config, papel) else "  (Live)"
            itens[PRIMEIRO_PAPEL + i] = ({
                "label": self._nome(papel).replace("_", "__") + tipo,
                "toggle-type": "radio",
                "toggle-state": int(papel == config["papel"]),
            }, [])
        ordem = [ABRIR, VOLTAR, PAUSAR, PROXIMO, TROCAR, SEPARADOR, OCULTAR, DESLIGAR]
        itens[RAIZ] = ({"children-display": "submenu"}, [i for i in ordem if i in itens])
        return itens

    @staticmethod
    def _nome(papel):
        return steam.titulo(papel) or comum.nome_do_arquivo(papel)

    @staticmethod
    def _variantes(propriedades):
        tipos = {str: "s", bool: "b", int: "i"}
        return {k: GLib.Variant(tipos[type(v)], v) for k, v in propriedades.items()}

    def _no(self, itens, numero, fundo):
        propriedades, filhos = itens[numero]
        ramos = [] if fundo == 0 else [
            GLib.Variant("(ia{sv}av)", self._no(itens, f, fundo - 1)) for f in filhos
        ]
        return numero, self._variantes(propriedades), ramos

    def _menu(self, _con, _de, _objeto, _interface, metodo, dados, chamada):
        dados = dados.unpack()
        resposta = None
        if metodo == "GetLayout":
            itens = self._itens()
            pai = dados[0] if dados[0] in itens else RAIZ
            resposta = GLib.Variant(
                "(u(ia{sv}av))", (self.revisao, self._no(itens, pai, dados[1]))
            )
        elif metodo == "GetGroupProperties":
            itens = self._itens()
            pedidos = [i for i in dados[0] if i in itens] or list(itens)
            resposta = GLib.Variant(
                "(a(ia{sv}))", ([(i, self._variantes(itens[i][0])) for i in pedidos],)
            )
        elif metodo == "GetProperty":
            propriedades = self._variantes(self._itens().get(dados[0], ({}, []))[0])
            resposta = GLib.Variant("(v)", (propriedades.get(dados[1], GLib.Variant("s", "")),))
        elif metodo == "Event":
            self._evento(dados[0], dados[1])
        elif metodo == "EventGroup":
            for numero, tipo, _valor, _hora in dados[0]:
                self._evento(numero, tipo)
            resposta = GLib.Variant("(ai)", ([],))
        elif metodo == "AboutToShow":
            resposta = GLib.Variant("(b)", (False,))
        elif metodo == "AboutToShowGroup":
            resposta = GLib.Variant("(aiai)", ([], []))
        chamada.return_value(resposta)

    def _evento(self, numero, tipo):
        if tipo != "clicked":
            return
        if numero == ABRIR:
            abrir_janela()
        elif numero == PAUSAR and self.alternar_pausa:
            self.alternar_pausa()
            self.atualizar()
        elif numero == PROXIMO and self.papeis:
            atual = comum.ler_config()["papel"]
            lista = self.papeis
            if steam.eh_da_steam(atual):
                lista = [i.video for i in steam.ler()[0]] or lista
            indice = lista.index(atual) + 1 if atual in lista else 0
            self._usar(lista[indice % len(lista)])
        elif numero == VOLTAR:
            config = comum.ler_config()
            mudar_config(parados=[v for v in config["parados"] if v != config["papel"]])
        elif numero == OCULTAR:
            # O papel de parede continua; o ícone volta pelos ajustes.
            mudar_config(bandeja=False)
        elif numero == DESLIGAR:
            mudar_config(ativo=False)
        elif 0 <= numero - PRIMEIRO_PAPEL < len(self.papeis):
            self._usar(self.papeis[numero - PRIMEIRO_PAPEL])

    @staticmethod
    def _usar(papel):
        mudar_config(papel=papel, monitores={})


def virar(modulo):
    """Troca este processo pelo outro módulo, para nunca haver dois ao mesmo tempo."""
    comando = comum.comando(modulo)
    os.execve(comando[0], comando, {**os.environ, **comum.AMBIENTE_MOTOR})


def main():
    logging.basicConfig(level=logging.INFO, format="miragem: %(message)s")
    conexao = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    if not comum.pedir_nome(conexao, comum.BANDEJA_ID):
        return
    bandeja = Bandeja(conexao)
    laco = GLib.MainLoop()
    inicial = comum.ler_config()

    def config_mudou():
        # Qualquer mudança é do motor: ele aplica e, se não sobrar vídeo, volta para cá.
        if comum.ler_config() != inicial:
            bandeja.remover()
            virar("motor")

    vigia = comum.vigiar_config(config_mudou)
    for sinal in (signal.SIGINT, signal.SIGTERM):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sinal, laco.quit)
    laco.run()
    vigia.cancel()


if __name__ == "__main__":
    sys.exit(main())
