# SPDX-License-Identifier: GPL-3.0-or-later
"""Janela do Miragem (GTK 4). Só grava a configuração; quem toca o vídeo é o motor.

Fechar a janela encerra este processo inteiro, e o motor continua sozinho.
"""

import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, GObject, Gtk, Pango

from miragem import VERSAO, comum, steam
from miragem.consumo import SEGUNDOS, Medidor, TelaConsumo, porcento
from miragem.idioma import _

CATEGORIAS_A_VISTA = 12

HIDAMARI = "https://github.com/jeffshee/hidamari"
MIRAGEM = "https://github.com/victor-trindade/miragem"


def autostart_ligado():
    return os.path.isfile(comum.AUTOSTART)


def ligar_autostart(ligar):
    if not ligar:
        if autostart_ligado():
            os.remove(comum.AUTOSTART)
        return
    os.makedirs(os.path.dirname(comum.AUTOSTART), exist_ok=True)
    programa = os.path.join(os.path.dirname(comum.DADOS), "miragem.sh")
    with open(comum.AUTOSTART, "w", encoding="utf-8") as f:
        f.write(
            "[Desktop Entry]\nType=Application\nName=Miragem\n"
            f'Exec="{programa}" --motor\nTryExec={programa}\nIcon={comum.APP_ID}\nNoDisplay=true\n'
            "X-GNOME-Autostart-Delay=3\n"
        )


class Cartao(Gtk.Box):
    """Um vídeo ou imagem da grade: miniatura, nome e selo de escolhido."""

    def __init__(self, papel, item=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.papel, self.item = papel, item  # item: dados da Steam
        nome = item.titulo if item else comum.nome_do_arquivo(papel)
        self.busca = steam.sem_acento(nome)
        self.add_css_class("cartao")
        self.set_cursor(Gdk.Cursor.new_from_name("pointer"))
        self.imagem = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
        self.imagem.set_overflow(Gtk.Overflow.HIDDEN)
        self.imagem.set_size_request(200, 138)
        camada = Gtk.Overlay(child=self.imagem)
        self.selo = Gtk.Image(
            icon_name="object-select-symbolic",
            halign=Gtk.Align.END,
            valign=Gtk.Align.START,
            visible=False,
        )
        self.selo.add_css_class("selo")
        camada.add_overlay(self.selo)
        self.estatico = False
        self.marca = Gtk.Label(label=_("Live"), halign=Gtk.Align.START, valign=Gtk.Align.START)
        self.marca.add_css_class("marca-live")
        camada.add_overlay(self.marca)
        self.aviso = Gtk.Label(label=_("Could not open"), visible=False)
        self.aviso.add_css_class("dim-label")
        camada.add_overlay(self.aviso)
        self.append(camada)
        rotulo = Gtk.Label(
            label=nome, ellipsize=Pango.EllipsizeMode.MIDDLE, max_width_chars=22,
            margin_bottom=3, margin_start=4, margin_end=4,
        )
        rotulo.add_css_class("nome")
        self.append(rotulo)
        self.set_tooltip_text(nome)

    def por_tipo(self, estatico):
        """Diz se o tipo mudou."""
        mudou, self.estatico = estatico != self.estatico, estatico
        self.marca.set_visible(not estatico)
        return mudou

    def marcar(self, escolhido):
        self.selo.set_visible(escolhido)
        (self.add_css_class if escolhido else self.remove_css_class)("escolhido")


def rolavel(conteudo):
    return Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, child=conteudo)


def pagina(titulo, conteudo, marca=None):
    """Página do painel lateral, com título e botão de voltar."""
    vista = Adw.ToolbarView(content=conteudo)
    vista.add_top_bar(Adw.HeaderBar(show_start_title_buttons=False, show_end_title_buttons=False))
    nova = Adw.NavigationPage(title=titulo, child=vista, tag=marca)
    nova.conteudo = conteudo
    return nova


class Janela(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Miragem", default_width=860, default_height=720)
        self.set_size_request(480, 420)
        self.config = comum.ler_config()
        self.cartoes = []
        self.monitor = None  # None: todos
        self.fila = ThreadPoolExecutor(max_workers=2)
        self.pid_motor = self.pid_bandeja = None
        self.linha_placa = self.tela_consumo = self.tela_ajustes = self.leitura = None
        self.onde = ""
        self.medidor = Medidor()
        self.pendente = self.pausado = False
        self.filtro = self.categoria = None
        self.itens_steam, self.de_fora = [], 0
        self.pastas_steam = []
        self.virando = set()
        self.capas_pedidas = set()
        self.procurado = ""
        self.menu = None  # opções abertas pelo botão direito
        self.espera_pastas = 0
        comum.criar_pastas()
        lembradas = comum.pastas_a_lembrar(self.config)
        if lembradas != self.config["pastas"]:
            self.config["pastas"] = lembradas
            comum.gravar_json(comum.CONFIG, self.config)
        self._montar()
        self._recarregar()
        self._ler_steam()

        self.vigias = [
            Gio.bus_watch_name(
                Gio.BusType.SESSION, comum.MOTOR_ID, Gio.BusNameWatcherFlags.NONE,
                self._motor_no_ar, self._motor_saiu,
            ),
            Gio.bus_watch_name(
                Gio.BusType.SESSION, comum.BANDEJA_ID, Gio.BusNameWatcherFlags.NONE,
                self._bandeja_no_ar, self._bandeja_saiu,
            ),
        ]
        sessao = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.sinal_pausa = sessao.signal_subscribe(
            comum.MOTOR_ID, comum.MOTOR_ID, "PausaMudou", comum.MOTOR_OBJETO, None,
            Gio.DBusSignalFlags.NONE, lambda *x: self._pausa_mudou(x[5].unpack()[0]),
        )
        # O menu da bandeja também muda a configuração.
        self.vigia_config = comum.vigiar_config(self._config_por_fora)
        self.vigias_pastas = self._vigiar_pastas()
        self.relogio = GLib.timeout_add_seconds(SEGUNDOS, self._mostrar_consumo)
        self.connect("close-request", self._fechar)
        if self.config["ativo"] and self.config["papel"]:
            comum.iniciar_motor()

    # --- montagem ---

    def _montar(self):
        barra = Adw.HeaderBar()
        self.chave = Gtk.Switch(
            valign=Gtk.Align.CENTER, active=self.config["ativo"],
            tooltip_text=_("Turn Miragem on or off"),
        )
        self.chave.connect("notify::active", self._ligar)
        barra.pack_start(self.chave)
        self.botao_menu = Gtk.ToggleButton(icon_name="open-menu-symbolic", tooltip_text=_("Menu"))
        barra.pack_end(self.botao_menu)
        adicionar = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=_("Add videos and images"))
        adicionar.connect("clicked", self._escolher_arquivos)
        barra.pack_end(adicionar)

        self.achados = Adw.Banner(button_label=_("See"))
        self.achados.connect("button-clicked", lambda *_x: self.abas["steam"].set_active(True))
        self.sumiu = Adw.Banner(
            title=_("The wallpaper in use is no longer on this computer. Choose another one")
        )

        # Destaque com o vídeo em uso.
        self.capa = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
        self.capa.set_overflow(Gtk.Overflow.HIDDEN)
        self.capa.set_size_request(-1, 260)
        legenda = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.END)
        legenda.add_css_class("legenda")
        self.titulo = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.titulo.add_css_class("titulo")
        self.estado = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.estado.add_css_class("estado")
        legenda.append(self.titulo)
        legenda.append(self.estado)
        self.destaque = Gtk.Overlay(child=self.capa)
        self.destaque.add_css_class("destaque")
        self.destaque.add_overlay(legenda)
        self.voltar = Gtk.Button(
            label=_("Back to video"), halign=Gtk.Align.END, valign=Gtk.Align.END,
            margin_end=18, margin_bottom=18, visible=False,
        )
        self.voltar.add_css_class("voltar-video")
        self.voltar.connect("clicked", lambda *_: self._voltar_ao_video(self._atual()))
        self.destaque.add_overlay(self.voltar)
        self.pausa = Gtk.Button(
            halign=Gtk.Align.END, valign=Gtk.Align.START, margin_end=14, margin_top=14, visible=False,
        )
        self.pausa.add_css_class("circular")
        self.pausa.add_css_class("pausa")
        self.pausa.connect("clicked", lambda *_: self._chamar_motor("AlternarPausa"))
        self.destaque.add_overlay(self.pausa)

        cabecalho = Gtk.Box(spacing=12, margin_top=8)
        rotulo = Gtk.Label(label=_("Library"), xalign=0, hexpand=True)
        rotulo.add_css_class("title-4")
        cabecalho.append(rotulo)
        filtros = Gtk.Box(valign=Gtk.Align.CENTER)
        filtros.add_css_class("linked")
        primeiro = None
        self.abas = {}
        for texto, filtro in (
            (_("All"), None), (_("Live"), "live"), (_("Static"), "estatico"), ("Steam", "steam"),
        ):
            opcao = Gtk.ToggleButton(label=texto, group=primeiro, active=primeiro is None)
            opcao.connect("toggled", self._filtrar, filtro)
            primeiro = primeiro or opcao
            self.abas[filtro] = opcao
            filtros.append(opcao)
        cabecalho.append(filtros)
        self.abas["steam"].set_visible(False)
        self.seletor = Gtk.DropDown(valign=Gtk.Align.CENTER, tooltip_text=_("Where to apply"))
        self.seletor.connect("notify::selected", self._trocou_monitor)
        cabecalho.append(self.seletor)
        lista = Gdk.Display.get_default().get_monitors()
        lista.connect("items-changed", lambda *_: self._listar_monitores())
        self._listar_monitores()

        self.grade = Gtk.FlowBox(
            homogeneous=True, column_spacing=12, row_spacing=12, min_children_per_line=2,
            max_children_per_line=4, selection_mode=Gtk.SelectionMode.NONE,
            activate_on_single_click=True, valign=Gtk.Align.START,
        )
        self.grade.add_css_class("videos")
        self.grade.set_filter_func(self._passa_no_filtro)
        teclas = Gtk.ShortcutController()
        teclas.add_shortcut(Gtk.Shortcut.new(
            Gtk.ShortcutTrigger.parse_string("Menu|<Shift>F10"),
            Gtk.CallbackAction.new(self._menu_pelo_teclado),
        ))
        self.grade.add_controller(teclas)
        self.grade.connect("child-activated", lambda _g, filho: self._usar(filho.get_child().papel))

        botao = Gtk.Button(label=_("Add videos and images"), halign=Gtk.Align.CENTER)
        botao.add_css_class("pill")
        botao.add_css_class("suggested-action")
        botao.connect("clicked", self._escolher_arquivos)
        self.vazio = Adw.StatusPage(
            icon_name="video-x-generic-symbolic", title=_("Nothing here yet"), child=botao,
            description=_("Add a video or an image, or drag the file onto this window."),
        )

        conteudo = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=14,
            margin_top=6, margin_bottom=24, margin_start=20, margin_end=20,
        )
        self._montar_steam()
        for item in (
            self.destaque, cabecalho, self.ferramentas, self.grade, self.nada_achado,
            self.so_no_engine, self.vazio,
        ):
            conteudo.append(item)
        rolagem = Gtk.ScrolledWindow(
            hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True,
            child=Adw.Clamp(child=conteudo, maximum_size=1040),
        )
        self.consumo = Gtk.Button(halign=Gtk.Align.CENTER, tooltip_text=_("See usage"))
        for classe in ("flat", "consumo", "rodape"):
            self.consumo.add_css_class(classe)
        self.consumo.connect("clicked", lambda *_: self._abrir_consumo())

        vista = Adw.ToolbarView(content=self._montar_painel(rolagem))
        vista.add_top_bar(barra)
        vista.add_bottom_bar(self.consumo)
        vista.add_top_bar(self.achados)
        vista.add_top_bar(self.sumiu)
        self.avisos = Adw.ToastOverlay(child=vista)
        self.set_content(self.avisos)

        solta = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        solta.connect("drop", lambda _t, valor, *_: self._adicionar(valor.get_files()) or True)
        self.add_controller(solta)

        # O fechamento automático do GTK prende o mouse: o clique direito em outro item se
        # perdia, e no X11 o menu podia ficar preso. Aqui a própria janela decide.
        clique = Gtk.GestureClick(button=0, propagation_phase=Gtk.PropagationPhase.CAPTURE)
        clique.connect("pressed", self._clique_com_menu)
        self.add_controller(clique)
        roda = Gtk.EventControllerScroll(
            flags=Gtk.EventControllerScrollFlags.BOTH_AXES,
            propagation_phase=Gtk.PropagationPhase.CAPTURE,
        )
        roda.connect("scroll", lambda *_: self._fechar_menu())
        self.add_controller(roda)
        teclado = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        teclado.connect("key-pressed", lambda _c, t, *_: t == Gdk.KEY_Escape and self._fechar_menu())
        self.add_controller(teclado)
        self.connect("notify::is-active", lambda *_: self._foco_mudou())

    def _montar_steam(self):
        """Busca, categorias e a explicação do que ficou de fora; só na aba Steam."""
        self.ferramentas = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, visible=False)
        self.busca = Gtk.SearchEntry(placeholder_text=_("Search by name"))
        self.busca.connect("search-changed", lambda *_x: self._filtrar_de_novo())
        self.ferramentas.append(self.busca)
        self.categorias = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=30,
            column_spacing=2, row_spacing=2,
        )
        self.categorias.add_css_class("categorias")
        self.ferramentas.append(self.categorias)
        self.nada_achado = Gtk.Label(label=_("No wallpaper with this name or category"), visible=False)
        self.nada_achado.add_css_class("dim-label")

        self.so_no_engine = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, visible=False)
        self.texto_de_fora = Gtk.Button(halign=Gtk.Align.CENTER, tooltip_text=_("See why"))
        self.texto_de_fora.add_css_class("flat")
        self.texto_de_fora.add_css_class("nota")
        explicacao = Gtk.Revealer(child=Gtk.Label(
            label=_(
                "They are animations made to run inside the Wallpaper Engine program itself. "
                "Miragem plays the ones that are videos."
            ),
            wrap=True, justify=Gtk.Justification.CENTER,
        ))
        explicacao.get_child().add_css_class("nota")
        self.texto_de_fora.connect(
            "clicked", lambda *_x: explicacao.set_reveal_child(not explicacao.get_reveal_child())
        )
        self.so_no_engine.append(self.texto_de_fora)
        self.so_no_engine.append(explicacao)

    # --- Steam ---

    def _ler_steam(self):
        """Lê fora da linha principal: a biblioteca pode ser grande e estar num disco lento."""
        def ler():
            pastas = steam.pastas()
            return pastas, steam.ler() if pastas else ([], 0)

        self.fila.submit(lambda: GLib.idle_add(self._steam_lida, *ler()))

    def _steam_lida(self, pastas, leitura):
        if pastas != self.pastas_steam:
            self.pastas_steam = pastas
            self._vigiar_de_novo()
        itens, de_fora = leitura
        if (itens, de_fora) != (self.itens_steam, self.de_fora):
            self.itens_steam, self.de_fora = itens, de_fora
            self._mostrar_steam()
            self._recarregar()
        return GLib.SOURCE_REMOVE

    def _mostrar_steam(self):
        quantos = len(self.itens_steam)
        self.abas["steam"].set_visible(quantos > 0)
        if not quantos and self.filtro == "steam":
            self.abas[None].set_active(True)
        contagem = Counter(c for i in self.itens_steam for c in i.categorias)
        if self.categoria not in contagem:
            self.categoria = None
        self.categorias.remove_all()
        primeiro = None
        for nome in (None, *(c for c, _n in contagem.most_common(CATEGORIAS_A_VISTA))):
            botao = Gtk.ToggleButton(label=nome or _("All categories"), group=primeiro)
            botao.set_active(nome == self.categoria)
            botao.connect("toggled", self._escolher_categoria, nome)
            primeiro = primeiro or botao
            self.categorias.append(botao)
        self.categorias.set_visible(bool(contagem))
        self.texto_de_fora.set_label(
            _("1 wallpaper is not shown because it only works in Wallpaper Engine") if self.de_fora == 1
            else _("{number} wallpapers are not shown because they only work in Wallpaper Engine").format(
                number=self.de_fora
            )
        )
        if quantos and not self.config["aviso_steam"]:
            self.achados.set_title(
                _("We found 1 Wallpaper Engine video") if quantos == 1
                else _("We found {number} Wallpaper Engine videos").format(number=quantos)
            )
            self.achados.set_revealed(True)
            self.config = {**comum.ler_config(), "aviso_steam": True}
            comum.gravar_json(comum.CONFIG, self.config)
        self._mostrar_ferramentas()

    def _escolher_categoria(self, botao, nome):
        if botao.get_active():
            self.categoria = nome
            self._filtrar_de_novo()

    def _mostrar_ferramentas(self):
        na_steam = self.filtro == "steam"
        self.ferramentas.set_visible(na_steam)
        self.so_no_engine.set_visible(na_steam and self.de_fora > 0)
        if na_steam:
            self.achados.set_revealed(False)
        self._filtrar_de_novo()

    def _filtrar_de_novo(self):
        self.procurado = steam.sem_acento(self.busca.get_text().strip())
        self.grade.invalidate_filter()
        self.nada_achado.set_visible(
            self.filtro == "steam" and not any(map(self._serve, self.cartoes))
        )

    def _montar_painel(self, conteudo):
        """Painel lateral com o menu; cada item abre ali mesmo, sem outra janela."""
        lista = Gtk.ListBox(
            selection_mode=Gtk.SelectionMode.NONE, valign=Gtk.Align.START,
            margin_top=6, margin_bottom=18, margin_start=14, margin_end=14,
        )
        lista.add_css_class("boxed-list")
        for icone, titulo, explicacao, abrir in (
            ("power-profile-performance-symbolic", _("Usage"), _("Memory and processor"), self._abrir_consumo),
            ("emblem-system-symbolic", _("Settings"), _("Screen fit, performance, sound and system"), self._abrir_ajustes),
            ("help-about-symbolic", _("About"), _("Version {number}").format(number=VERSAO), self._abrir_sobre),
        ):
            linha = Adw.ActionRow(title=titulo, subtitle=explicacao, activatable=True)
            linha.add_prefix(Gtk.Image(icon_name=icone))
            linha.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            linha.connect("activated", lambda _l, acao=abrir: acao())
            lista.append(linha)
        pastas = Gtk.ListBox(
            selection_mode=Gtk.SelectionMode.NONE, valign=Gtk.Align.START,
            margin_bottom=18, margin_start=14, margin_end=14,
        )
        pastas.add_css_class("boxed-list")
        linha = Adw.ActionRow(
            title=_("Open the Miragem folder"), activatable=True,
            subtitle=_("Put your videos and images there"),
        )
        linha.add_prefix(Gtk.Image(icon_name="folder-symbolic"))
        linha.connect("activated", lambda *_: self._abrir_pasta(comum.PASTA))
        pastas.append(linha)
        menu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        menu.append(lista)
        menu.append(pastas)
        self.paginas = Adw.NavigationView()
        self.paginas.add(pagina(_("Menu"), menu, "menu"))
        self.paginas.connect("popped", lambda *_: self._pagina_mudou())

        self.painel = Adw.OverlaySplitView(
            content=conteudo, sidebar=self.paginas, sidebar_position=Gtk.PackType.END,
            show_sidebar=False, min_sidebar_width=340, max_sidebar_width=380,
        )
        self.painel.bind_property(
            "show-sidebar", self.botao_menu, "active",
            GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE,
        )
        self.painel.connect("notify::show-sidebar", self._painel_mudou)
        # Janela estreita: o painel cobre o conteúdo em vez de espremer.
        estreita = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 940px"))
        estreita.add_setter(self.painel, "collapsed", True)
        self.add_breakpoint(estreita)
        return self.painel

    def _abrir_pagina(self, nova):
        self.paginas.replace([self.paginas.find_page("menu"), nova])
        self._pagina_mudou()
        self.painel.set_show_sidebar(True)
        self._mostrar_consumo()

    def _pagina_mudou(self):
        """Só a página à vista recebe números; fora dela, nada é consultado."""
        visivel = self.paginas.get_visible_page()
        atual = visivel and visivel.conteudo
        if atual is not self.tela_consumo:
            self.tela_consumo = None
        if atual is not self.tela_ajustes:
            self.tela_ajustes = self.linha_placa = None

    def _painel_mudou(self, *_):
        if not self.painel.get_show_sidebar():
            self.paginas.pop_to_tag("menu")
            self._pagina_mudou()

    def _listar_monitores(self):
        monitores = list(Gdk.Display.get_default().get_monitors())
        self.conectores = [None] + [m.get_connector() for m in monitores]
        self.seletor.set_model(
            Gtk.StringList.new([_("All monitors")] + [m.get_connector() or _("Monitor") for m in monitores])
        )
        self.seletor.set_visible(len(monitores) > 1)

    def _recarregar(self):
        self._fechar_menu()
        self.grade.remove_all()
        self.cartoes = []
        da_steam = {i.video: i for i in self.itens_steam}
        for papel in dict.fromkeys([*comum.listar_papeis(self.config), *da_steam]):
            cartao = Cartao(papel, da_steam.get(papel))
            cartao.por_tipo(comum.eh_estatico(self.config, papel))
            clique = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
            clique.connect("pressed", self._menu_do_cartao, cartao)
            cartao.add_controller(clique)
            self.cartoes.append(cartao)
            self.grade.append(cartao)
            self.fila.submit(self._miniatura, cartao)
        self.grade.set_visible(bool(self.cartoes))
        self.vazio.set_visible(not self.cartoes)
        self._refletir()

    def _vigiar_pastas(self):
        """Arquivo que entra ou sai das pastas aparece ou some da biblioteca sozinho."""
        vigias = []
        for pasta in (*comum.pastas(self.config), *self.pastas_steam):
            vigia = Gio.File.new_for_path(pasta).monitor_directory(
                Gio.FileMonitorFlags.WATCH_MOVES, None
            )
            vigia.connect("changed", self._pasta_mudou)
            vigias.append(vigia)
        return vigias

    def _pasta_mudou(self, *_):
        # Espera a cópia do arquivo terminar: cada pedaço gravado recomeça a contagem.
        if self.espera_pastas:
            GLib.source_remove(self.espera_pastas)
        self.espera_pastas = GLib.timeout_add(1000, self._reler_pastas)

    def _reler_pastas(self):
        self.espera_pastas = 0
        self._vigiar_de_novo()  # pode haver subpasta nova
        self._recarregar()
        self._ler_steam()
        return GLib.SOURCE_REMOVE

    def _vigiar_de_novo(self):
        for vigia in self.vigias_pastas:
            vigia.cancel()
        self.vigias_pastas = self._vigiar_pastas()

    def _filtrar(self, botao, filtro):
        if botao.get_active():
            self.filtro = filtro
            self._mostrar_ferramentas()

    def _passa_no_filtro(self, filho):
        return self._serve(filho.get_child())

    def _serve(self, cartao):
        if self.filtro is None:
            return True
        if self.filtro == "steam":
            return cartao.item is not None and self.procurado in cartao.busca and (
                self.categoria is None or self.categoria in cartao.item.categorias
            )
        return cartao.estatico == (self.filtro == "estatico")

    # --- miniaturas (fora da linha principal) ---

    def _imagem_de(self, papel):
        """Miniatura do item; de vídeo parado, o próprio quadro em uso."""
        if papel in self.config["parados"]:
            quadro = comum.quadro_parado(papel)
            if quadro and os.path.exists(quadro):
                return quadro
        return comum.caminho_imagem(comum.DIR_CACHE, papel)

    def _miniatura(self, cartao):
        if cartao.get_parent() is None:
            return  # a grade foi refeita, e o cartão novo tem o seu próprio pedido
        imagem, origem, largura = self._imagem_de(cartao.papel), cartao.papel, "960"
        if cartao.item and cartao.item.previa and not (imagem and os.path.exists(imagem)):
            origem, largura = cartao.item.previa, "480"  # mais rápido do que abrir o vídeo
            imagem = comum.caminho_imagem(comum.DIR_CACHE, origem)
        if imagem and not os.path.exists(imagem):
            subprocess.run(
                comum.comando("quadro", origem, imagem, largura),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=False,
            )
        GLib.idle_add(self._por_miniatura, cartao, imagem)

    def _fazer_capa(self, papel, imagem):
        subprocess.run(
            comum.comando("quadro", papel, imagem, "960"),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=False,
        )
        GLib.idle_add(lambda: self._refletir() and False)

    def _por_miniatura(self, cartao, imagem):
        if imagem and os.path.exists(imagem):
            # O tamanho natural da imagem é o que decide quantas colunas cabem.
            miniatura = GdkPixbuf.Pixbuf.new_from_file_at_scale(imagem, 240, -1, True)
            cartao.imagem.set_paintable(Gdk.Texture.new_for_pixbuf(miniatura))
        else:
            cartao.aviso.set_visible(True)
        self._refletir()
        return GLib.SOURCE_REMOVE

    # --- estado na tela ---

    def _atual(self):
        return comum.papel_do_monitor(self.config, self.monitor) if self.monitor else self.config["papel"]

    def _refletir(self):
        atual = self._atual()
        for cartao in self.cartoes:
            cartao.marcar(cartao.papel == atual)
            if cartao.por_tipo(comum.eh_estatico(self.config, cartao.papel)):
                self.grade.invalidate_filter()
                self.fila.submit(self._miniatura, cartao)
        existe = bool(atual) and os.path.isfile(atual)
        self.voltar.set_visible(existe and atual in self.config["parados"])
        self.destaque.set_visible(existe)
        if existe:
            self.titulo.set_label(steam.titulo(atual) or comum.nome_do_arquivo(atual))
            imagem = self._imagem_de(atual)
            if imagem and os.path.exists(imagem):
                self.capa.set_filename(imagem)
            elif imagem and steam.eh_da_steam(atual) and imagem not in self.capas_pedidas:
                # O cartão mostra a prévia, que é pequena; aqui vai um quadro do vídeo.
                self.capas_pedidas.add(imagem)
                self.capa.set_filename(None)
                self.fila.submit(self._fazer_capa, atual, imagem)
        self.sumiu.set_revealed(self.config["ativo"] and bool(atual) and not existe)
        self._mostrar_estado()

    def _chamar_motor(self, metodo, ao_responder=None):
        """Com o motor fechado, a chamada se perde sem efeito: não há o que pausar."""
        def respondeu(con, resultado):
            try:
                resposta = con.call_finish(resultado).unpack()
            except GLib.Error:
                return
            if ao_responder:
                ao_responder(*resposta)

        Gio.bus_get_sync(Gio.BusType.SESSION, None).call(
            comum.MOTOR_ID, comum.MOTOR_OBJETO, comum.MOTOR_ID, metodo, None, None,
            Gio.DBusCallFlags.NO_AUTO_START, 2000, None, respondeu,
        )

    def _pausa_mudou(self, pausado):
        self.pausado = pausado
        self._mostrar_estado()

    def _mostrar_estado(self):
        video = self.config["ativo"] and not comum.eh_estatico(self.config, self._atual())
        self.pausa.set_visible(video)
        texto = _("Resume video") if self.pausado else _("Pause video")
        self.pausa.set_icon_name(
            "media-playback-start-symbolic" if self.pausado else "media-playback-pause-symbolic"
        )
        self.pausa.set_tooltip_text(texto)
        self.pausa.update_property([Gtk.AccessibleProperty.LABEL], [texto])
        if not self.config["ativo"]:
            texto = _("Off")
        elif comum.eh_estatico(self.config, self._atual()):
            texto = _("Static wallpaper")
        elif self.pid_motor is None:
            texto = _("Starting")
        elif self.pausado:
            texto = _("Paused by you")
        elif self.config["pausar_maximizado"]:
            texto = _("Playing, pauses when a window fills the screen")
        else:
            texto = _("Playing")
        self.estado.set_label(texto)

    @staticmethod
    def _pid(conexao, dono):
        resposta = conexao.call_sync(
            "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
            "GetConnectionUnixProcessID", GLib.Variant("(s)", (dono,)), None,
            Gio.DBusCallFlags.NONE, -1, None,
        )
        return resposta.unpack()[0]

    def _motor_no_ar(self, conexao, _nome, dono):
        self.pid_motor = self._pid(conexao, dono)
        self._chamar_motor("Pausado", lambda pausado: self._pausa_mudou(pausado))
        self._mostrar_estado()
        self._mostrar_consumo()

    def _bandeja_no_ar(self, conexao, _nome, dono):
        self.pid_bandeja = self._pid(conexao, dono)
        self._mostrar_consumo()

    def _bandeja_saiu(self, *_):
        self.pid_bandeja = None
        self._mostrar_consumo()

    def _config_por_fora(self):
        nova = comum.ler_config()
        if nova != self.config:
            self.config = nova
            self.chave.set_active(nova["ativo"])
            self._refletir()

    def _motor_saiu(self, *_):
        self.pid_motor = None
        # O motor pode ter saído enquanto uma escolha nova era gravada.
        if self.pendente:
            self.pendente = False
            comum.iniciar_motor()
        self._mostrar_estado()
        self._mostrar_consumo()

    def _mostrar_consumo(self):
        leitura = self.medidor.ler(self.pid_motor or self.pid_bandeja)
        texto = _("Usage: nothing running now")
        if leitura and leitura.mb:
            texto = _("Usage: {memory} of memory")
            if leitura.processador is not None:
                texto = _("Usage: {memory} of memory and {processor} of processor")
            texto = texto.format(
                memory=porcento(leitura.memoria), processor=porcento(leitura.processador or 0)
            )
        self.consumo.set_label(texto)
        self.leitura = leitura
        self._atualizar_tela_consumo()
        self._perguntar_situacao()
        return GLib.SOURCE_CONTINUE

    def _atualizar_tela_consumo(self):
        if self.tela_consumo:
            self.tela_consumo.mostrar(self.leitura, self.medidor.historico, self._onde_toca())

    def _onde_toca(self):
        if self.pid_motor and self.onde == "placa":
            return _("The video is decoded on the graphics card")
        if self.pid_motor and self.onde == "processador":
            return _("The video is decoded on the processor")
        if self.pid_motor:
            return _("Video paused and out of memory")
        if self.pid_bandeja:
            return _("Static wallpaper: only the tray icon is running")
        return _("Nothing running now")

    def _abrir_consumo(self):
        self.tela_consumo = TelaConsumo()
        self._abrir_pagina(pagina(_("Usage"), self.tela_consumo))

    def _perguntar_situacao(self):
        """Com os ajustes ou o consumo abertos, pergunta onde o vídeo é decodificado."""
        if self.linha_placa is None and self.tela_consumo is None:
            return
        if not self.pid_motor:
            self._mostrar_placa("", "")
            return

        def respondeu(con, resultado):
            try:
                self._mostrar_placa(*con.call_finish(resultado).unpack())
            except GLib.Error:
                self._mostrar_placa("", "")

        Gio.bus_get_sync(Gio.BusType.SESSION, None).call(
            comum.MOTOR_ID, comum.MOTOR_OBJETO, comum.MOTOR_ID, "Situacao", None, None,
            Gio.DBusCallFlags.NO_AUTO_START, 2000, None, respondeu,
        )

    def _mostrar_placa(self, onde, motivo):
        self.onde = onde
        self._atualizar_tela_consumo()
        if self.linha_placa is None:
            return
        texto = _("Saves a little processor time, but uses more memory and makes the card draw more power")
        if self.config["placa"]:
            if motivo:
                texto = _("Using the processor: {reason}").format(reason=motivo)
            elif onde == "placa":
                texto = _("In use now.") + " " + texto
            elif onde == "processador":
                texto = _("Using the processor: the card cannot decode this video")
        self.linha_placa.set_subtitle(texto)

    # --- ações ---

    def _gravar(self, **mudancas):
        # Relê antes de gravar, para não desfazer o que mudou por fora.
        self.config = {**comum.ler_config(), **mudancas}
        comum.gravar_json(comum.CONFIG, self.config)
        if self.pid_motor is None:
            comum.iniciar_motor()
        else:
            self.pendente = True
        self._refletir()

    def _ligar(self, chave, _prop):
        if chave.get_active() != self.config["ativo"]:
            self._gravar(ativo=chave.get_active())

    def _trocou_monitor(self, seletor, _prop):
        indice = seletor.get_selected()
        self.monitor = self.conectores[indice] if indice < len(self.conectores) else None
        self._refletir()

    def _usar(self, papel, **mais):
        if self.monitor:
            monitores = {**self.config["monitores"], self.monitor: papel}
            self._gravar(ativo=True, monitores=monitores, papel=self.config["papel"] or papel, **mais)
        else:
            self._gravar(ativo=True, monitores={}, papel=papel, **mais)
        self.chave.set_active(True)

    def _usar_como_imagem(self, video):
        """O item passa de Live a Estático, parado no primeiro quadro. O arquivo não muda."""
        if video in self.virando:
            return
        self.virando.add(video)

        def terminou(imagem):
            self.virando.discard(video)
            if imagem:
                parados = [v for v in comum.ler_config()["parados"] if v != video and os.path.isfile(v)]
                self._usar(video, parados=[*parados, video])
            else:
                self._avisar(_("Could not take the image from this video"))
            return GLib.SOURCE_REMOVE

        self.fila.submit(lambda: GLib.idle_add(terminou, comum.gerar_quadro_parado(video)))

    def _voltar_ao_video(self, video):
        self._usar(video, parados=[v for v in comum.ler_config()["parados"] if v != video])

    def _escolher_arquivos(self, *_evento):
        filtro = Gtk.FileFilter(name=_("Videos and images"))
        for extensao in comum.VIDEOS + comum.IMAGENS:
            filtro.add_suffix(extensao[1:])
        dialogo = Gtk.FileDialog(title=_("Add videos and images"), default_filter=filtro)
        dialogo.open_multiple(self, None, self._escolheu)

    def _escolheu(self, dialogo, resultado):
        try:
            self._adicionar(list(dialogo.open_multiple_finish(resultado)))
        except GLib.Error as e:
            if e.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                return  # a pessoa fechou sem escolher
            print(f"miragem: {e.message}", file=sys.stderr)
            self._avisar(_("The file chooser did not open. Drag the files onto this window"))

    def _adicionar(self, arquivos):
        caminhos = [a.get_path() for a in arquivos]
        validos = [c for c in caminhos if c and c.lower().endswith(comum.VIDEOS + comum.IMAGENS)]
        if len(validos) < len(caminhos):
            self._avisar(_("Only videos and JPG, PNG or WebP images can be added"))
        existentes = comum.listar_papeis(self.config)
        novos = [c for c in dict.fromkeys(validos) if c not in existentes]
        if novos:
            self._gravar(extras=self.config["extras"] + novos)
            self._recarregar()
            if not self.config["papel"]:
                self._usar(novos[0])
        elif validos:
            self._avisar(_("Already in the library"))

    def _avisar(self, texto):
        self.avisos.add_toast(Adw.Toast(title=texto))

    def _foco_mudou(self):
        if not self.is_active():
            self._fechar_menu()
        elif self.pastas_steam != steam.pastas():  # instalou a Steam ou ligou outro disco
            self._ler_steam()

    def _fechar_menu(self):
        """Devolve False para o evento seguir adiante quando não havia menu."""
        if self.menu is None:
            return False
        menu, self.menu = self.menu, None
        menu.popdown()
        return True

    def _clique_com_menu(self, gesto, *_):
        evento = gesto.get_current_event()
        if self.menu is None or (evento and evento.get_surface() is not self.get_surface()):
            return  # sem menu, ou clique numa opção dele
        self._fechar_menu()
        # O clique comum só fecha; o direito segue e abre as opções do item onde caiu.
        if gesto.get_current_button() != Gdk.BUTTON_SECONDARY:
            gesto.set_state(Gtk.EventSequenceState.CLAIMED)

    def _menu_pelo_teclado(self, *_):
        foco = self.grade.get_focus_child()
        if foco is None:
            return False
        cartao = foco.get_child()
        self._menu_do_cartao(None, 1, cartao.get_width() / 2, cartao.get_height() / 2, cartao)
        return True

    def _menu_do_cartao(self, gesto, _n, x, y, cartao):
        self._fechar_menu()
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        menu = self.menu = Gtk.Popover(child=caixa, has_arrow=False, autohide=False)
        menu.add_css_class("menu")

        def item(texto, acao):
            botao = Gtk.Button(child=Gtk.Label(label=texto, xalign=0))
            botao.add_css_class("flat")
            botao.connect("clicked", lambda *_: (self._fechar_menu(), acao()))
            caixa.append(botao)

        item(_("Use as wallpaper"), lambda: self._usar(cartao.papel))
        if not cartao.estatico:
            item(_("Use as image"), lambda: self._usar_como_imagem(cartao.papel))
        elif not comum.eh_imagem(cartao.papel):
            item(_("Back to video"), lambda: self._voltar_ao_video(cartao.papel))
        item(_("Show in folder"), lambda: self._mostrar_na_pasta(cartao.papel))
        if cartao.papel in self.config["extras"]:
            item(_("Remove from list"), lambda: self._tirar(cartao.papel))
        area = Gdk.Rectangle()
        area.x, area.y, area.width, area.height = int(x), int(y), 1, 1
        menu.set_pointing_to(area)
        menu.set_parent(cartao)
        menu.connect("closed", lambda m: GLib.idle_add(m.unparent))
        menu.popup()
        if gesto is None:  # aberto pelo teclado: as setas e o Enter já valem
            caixa.get_first_child().grab_focus()

    def _abrir_pasta(self, pasta):
        comum.criar_pastas()
        Gtk.FileLauncher.new(Gio.File.new_for_path(pasta)).launch(self, None, None)

    def _mostrar_na_pasta(self, papel):
        Gtk.FileLauncher.new(Gio.File.new_for_path(papel)).open_containing_folder(self, None, None)

    def _tirar(self, papel):
        self._gravar(extras=[v for v in self.config["extras"] if v != papel])
        self._recarregar()
        self._avisar(_("Removed from the list. The file stays where it is"))

    # --- ajustes ---

    def _abrir_ajustes(self):
        ajustes = Adw.PreferencesPage()

        def chave(grupo, titulo, explicacao, ligado, ao_mudar):
            linha = Adw.SwitchRow(title=titulo, subtitle=explicacao, active=ligado)
            linha.connect("notify::active", lambda l, _p: ao_mudar(l.get_active()))
            grupo.add(linha)
            return linha

        def opcao(grupo, nome, titulo, explicacao):
            return chave(
                grupo, titulo, explicacao, self.config[nome], lambda v: self._gravar(**{nome: v})
            )

        consumo = Adw.PreferencesGroup(title=_("Performance"))
        opcao(consumo, "modo_leve", _("Light mode"),
              _("Plays a copy of the video at up to 30 frames per second. The original is not changed"))
        self.linha_placa = opcao(consumo, "placa", _("Decode on the graphics card"), "")
        self._mostrar_placa("", "")
        self._perguntar_situacao()
        opcao(consumo, "pausar_maximizado", _("Pause behind maximized windows"),
              _("The video stops when a window covers the monitor"))

        exibicao = Adw.PreferencesGroup(title=_("Display"))
        opcoes = list(comum.AJUSTES)
        ajuste = Adw.ComboRow(
            title=_("Screen fit"),
            model=Gtk.StringList.new([_("Fill"), _("Fit"), _("Stretch")]),
            selected=opcoes.index(self.config["ajuste"]),
        )
        explicacoes = (
            _("Covers the whole screen and crops the excess, without distortion."),
            _("Shows everything, without distortion, with black bars if there is space left."),
            _("Covers the whole screen without cropping, but may distort."),
        )

        def ajustar(linha, _prop=None):
            # Na própria linha, a explicação tomaria o lugar do nome da opção.
            exibicao.set_description(explicacoes[linha.get_selected()])
            if opcoes[linha.get_selected()] != self.config["ajuste"]:
                self._gravar(ajuste=opcoes[linha.get_selected()])

        ajustar(ajuste)
        ajuste.connect("notify::selected", ajustar)
        exibicao.add(ajuste)

        som = Adw.PreferencesGroup(title=_("Sound"))
        volume = Adw.ActionRow(title=_("Volume"), sensitive=not self.config["mudo"])
        regua = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
        regua.set_value(self.config["volume"])
        regua.set_size_request(200, -1)
        regua.connect("value-changed", self._volume)
        volume.add_suffix(regua)

        def som_ligado(ligado):
            volume.set_sensitive(ligado)
            self._gravar(mudo=not ligado)

        chave(som, _("Play the video sound"), _("When off, no audio connection is opened"),
              not self.config["mudo"], som_ligado)
        som.add(volume)

        sistema = Adw.PreferencesGroup(title=_("System"))
        chave(sistema, _("Start with the computer"), _("Only the wallpaper, without this window"),
              autostart_ligado(), ligar_autostart)
        opcao(sistema, "bandeja", _("Tray icon"),
              _("Quick menu in the system bar to open, pause, switch and turn off"))
        opcao(sistema, "quadro_no_fundo", _("Match the still background"),
              _("Uses the first frame of the video as the background image. Your own image returns when you turn Miragem off"))

        for grupo in (exibicao, consumo, som, sistema):
            ajustes.add(grupo)
        self.tela_ajustes = ajustes
        self._abrir_pagina(pagina(_("Settings"), ajustes))

    def _volume(self, regua):
        if getattr(self, "espera_volume", 0):
            GLib.source_remove(self.espera_volume)

        def aplicar():
            self.espera_volume = 0
            self._gravar(volume=int(regua.get_value()))
            return GLib.SOURCE_REMOVE

        self.espera_volume = GLib.timeout_add(200, aplicar)

    def _abrir_sobre(self):
        caixa = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=10,
            margin_top=10, margin_bottom=22, margin_start=18, margin_end=18,
        )
        caixa.append(Gtk.Image(icon_name=comum.APP_ID, pixel_size=112))
        nome = Gtk.Label(label="Miragem")
        nome.add_css_class("title-1")
        caixa.append(nome)
        for texto in (
            _("Version {number}").format(number=VERSAO),
            _("Video and image wallpapers in one place, using few resources."),
            _("Miragem was born from Hidamari, by Jeff Shee and contributors."),
        ):
            caixa.append(Gtk.Label(label=texto, wrap=True, justify=Gtk.Justification.CENTER))
        enderecos = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, margin_top=8)
        enderecos.add_css_class("boxed-list")
        for titulo, endereco in (
            (_("Miragem page"), MIRAGEM),
            (_("Report a problem"), MIRAGEM + "/issues"),
            (_("Hidamari, the original project"), HIDAMARI),
            (_("License: GPL-3.0 or later"), MIRAGEM + "/blob/main/COPYING"),
        ):
            linha = Adw.ActionRow(title=titulo, activatable=True)
            linha.add_suffix(Gtk.Image(icon_name="adw-external-link-symbolic"))
            linha.connect(
                "activated", lambda _l, e=endereco: Gtk.UriLauncher.new(e).launch(self, None, None)
            )
            enderecos.append(linha)
        caixa.append(enderecos)
        direitos = Gtk.Label(
            label=_("Hidamari © 2022 Jeff Shee and contributors\nMiragem © 2026 Victor Trindade"),
            wrap=True, justify=Gtk.Justification.CENTER,
        )
        direitos.add_css_class("nota")
        caixa.append(direitos)
        self._abrir_pagina(pagina(_("About"), rolavel(caixa)))

    def _fechar(self, *_):
        GLib.source_remove(self.relogio)
        for vigia in self.vigias:
            Gio.bus_unwatch_name(vigia)
        self.vigia_config.cancel()
        Gio.bus_get_sync(Gio.BusType.SESSION, None).signal_unsubscribe(self.sinal_pausa)
        for vigia in self.vigias_pastas:
            vigia.cancel()
        if self.espera_pastas:
            GLib.source_remove(self.espera_pastas)
        self.fila.shutdown(wait=False, cancel_futures=True)
        return False


class Aplicativo(Adw.Application):
    def __init__(self):
        super().__init__(application_id=comum.APP_ID)

    def do_startup(self):
        Adw.Application.do_startup(self)
        estilo = Gtk.CssProvider()
        estilo.load_from_path(os.path.join(comum.DADOS, "estilo.css"))
        tela = Gdk.Display.get_default()
        Gtk.StyleContext.add_provider_for_display(
            tela, estilo, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        Gtk.IconTheme.get_for_display(tela).add_search_path(comum.ICONES)
        for nome, teclas, acao in (
            ("fechar", ["<Control>w", "<Control>q"], self.quit),
            ("adicionar", ["<Control>o"], lambda: self.get_active_window()._escolher_arquivos()),
        ):
            a = Gio.SimpleAction.new(nome, None)
            a.connect("activate", lambda *_x, f=acao: f())
            self.add_action(a)
            self.set_accels_for_action(f"app.{nome}", teclas)

    def do_activate(self):
        (self.get_active_window() or Janela(self)).present()


def main():
    sys.exit(Aplicativo().run(sys.argv[:1]))


if __name__ == "__main__":
    main()
