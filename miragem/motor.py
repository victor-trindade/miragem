# SPDX-License-Identifier: GPL-3.0-or-later
"""Motor do Miragem: um processo só, que põe vídeos e imagens atrás das janelas.

Regras que o mantêm leve:
- um monitor tem no máximo uma Tela, e a Tela some junto com o monitor;
- só com imagens, aplica o fundo e termina, ou deixa só o ícone da bandeja;
- na placa ou no processador, a decodificação nunca traz quadros da placa para a RAM;
- mudo não abre conexão de som nenhuma;
- coberto por janela maximizada ou com a tela bloqueada, pausa e depois solta a memória.
"""

import ctypes
import json
import logging
import os
import signal
import subprocess
import sys

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("GdkX11", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Gst", "1.0")
gi.require_version("Wnck", "3.0")
from gi.repository import Gdk, GdkPixbuf, GdkX11, Gio, GLib, Gst, Gtk, Wnck  # noqa: F401

from miragem import comum, placa
from miragem.bandeja import Bandeja, virar
from miragem.idioma import _

log = logging.getLogger("miragem")

SEM_SOM = 0x1  # playbin: só vídeo
COM_SOM = 0x1 | 0x2 | 0x10  # vídeo, áudio e volume por software
SEM_CONVERSAO = 0x40  # deixa o quadro na placa até a saída
SEGUNDOS_ATE_REPOUSO = 10
SEGUNDOS_PARA_A_PLACA = 8
FIOS_DECODIFICADOR = 3
LIMITE_COPIAS_LEVES = 500 * 1024 * 1024

_gstvideo = ctypes.CDLL("libgstvideo-1.0.so.0")
_gstvideo.gst_video_overlay_set_window_handle.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
_gdk = ctypes.CDLL("libgdk-3.so.0")
_gdk.gdk_window_input_shape_combine_region.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_int] * 2
_cairo = ctypes.CDLL("libcairo.so.2")
_cairo.cairo_region_create.restype = ctypes.c_void_p
_cairo.cairo_region_destroy.argtypes = [ctypes.c_void_p]
_libc = ctypes.CDLL("libc.so.6")


def ignorar_cliques(janela):
    # Por ctypes para não exigir o pacote python3-gi-cairo.
    vazia = _cairo.cairo_region_create()
    _gdk.gdk_window_input_shape_combine_region(hash(janela), vazia, 0, 0)
    _cairo.cairo_region_destroy(vazia)


def criar_saida_de_video(nomes=("xvimagesink", "glimagesink", "ximagesink")):
    """Xv deixa a placa converter e ampliar a imagem; as outras são reserva."""
    preferida = os.environ.get("MIRAGEM_SAIDA")
    for nome in filter(None, (preferida, *nomes)):
        saida = Gst.ElementFactory.make(nome, None)
        if saida is None:
            continue
        pronto = saida.set_state(Gst.State.READY) != Gst.StateChangeReturn.FAILURE
        saida.set_state(Gst.State.NULL)
        if pronto:
            log.info(_("video output: %s"), nome)
            return saida
    raise RuntimeError(_("no video output available"))


class Moldura:
    """Janela do tamanho do monitor, atrás das outras e dos ícones."""

    def __init__(self, conector):
        self.conector = conector
        self.area = None
        self.janela = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
        self.janela.set_title(f"Miragem {conector}")
        self.janela.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
        self.janela.set_decorated(False)
        self.janela.set_accept_focus(False)
        self.janela.set_skip_taskbar_hint(True)
        self.janela.set_skip_pager_hint(True)
        self.janela.connect("delete-event", lambda *_: True)
        self.janela.realize()
        # Os cliques passam para a área de trabalho (ícones e menu do sistema).
        ignorar_cliques(self.janela.get_window())

    def posicionar(self, area):
        chave = (area.x, area.y, area.width, area.height)
        if chave == self.area:
            return
        self.area = chave
        self.janela.set_size_request(area.width, area.height)
        self.janela.resize(area.width, area.height)
        self.janela.move(area.x, area.y)
        self.redimensionou()

    def mostrar(self):
        self.janela.show_all()
        self.janela.get_window().lower()

    def redimensionou(self):
        pass

    def tocar(self):
        pass

    def pausar(self):
        pass

    def destruir(self):
        self.janela.destroy()


class TelaImagem(Moldura):
    """Imagem de um monitor que não é a mesma do fundo do sistema."""

    def __init__(self, conector):
        super().__init__(conector)
        self.imagem = Gtk.Image()
        self.janela.add(self.imagem)
        # Fundo preto para as barras de quem escolhe ver a imagem inteira.
        preto = Gdk.RGBA(0, 0, 0, 1)
        self.janela.override_background_color(Gtk.StateFlags.NORMAL, preto)
        self.original = self.ajuste = None

    def configurar(self, original, _video, _som, _volume, ajuste):
        if (original, ajuste) != (self.original, self.ajuste):
            self.original, self.ajuste = original, ajuste
            self.redimensionou()

    def redimensionou(self):
        if not self.original or not self.area:
            return
        largura, altura = self.area[2:]
        try:
            _formato, l, a = GdkPixbuf.Pixbuf.get_file_info(self.original)
            if self.ajuste == "esticar":
                l, a = largura, altura
            else:
                escolher = min if self.ajuste == "inteiro" else max
                escala = escolher(largura / l, altura / a)
                l, a = max(1, round(l * escala)), max(1, round(a * escala))
            inteira = GdkPixbuf.Pixbuf.new_from_file_at_scale(self.original, l, a, False)
        except (GLib.Error, TypeError, ZeroDivisionError) as e:
            log.warning(_("%s: the image did not open: %s"), self.conector, e)
            return
        visivel_l, visivel_a = min(l, largura), min(a, altura)
        x, y = (l - visivel_l) // 2, (a - visivel_a) // 2
        self.imagem.set_from_pixbuf(inteira.new_subpixbuf(x, y, visivel_l, visivel_a))
        self.mostrar()


class TelaVideo(Moldura):
    """O vídeo de um monitor."""

    def __init__(self, conector):
        super().__init__(conector)
        self.ao_repousar = lambda: None
        self.original = self.video = self.ajuste = None
        self.som = False
        self.volume = 50
        self.tocador = None
        self.posicao = 0
        self.tocando = False
        self.repouso_id = 0
        self.montando = False
        self.na_placa = False
        self.placa_nao_aceita = False
        self.decodificadores_da_placa = set()
        self.espera_placa = 0
        self.palco = None

        self.janela.set_app_paintable(True)
        self.janela.set_double_buffered(False)

    def redimensionou(self):
        self._ajustar_corte()

    def configurar(self, original, video, som, volume, ajuste):
        if self.tocador:
            self.tocador.set_property("volume", (volume / 100) ** 3)
        self.volume = volume
        if (video, som, ajuste) == (self.video, self.som, self.ajuste):
            return
        # Trocar para a cópia leve, o som ou o ajuste continua de onde estava.
        if original == self.original:
            self._guardar_posicao()
        else:
            self.posicao = 0
        if video != self.video:
            self.placa_nao_aceita = False
        self.original, self.video, self.som, self.ajuste = original, video, som, ajuste
        self._soltar()

    def tocar(self):
        self._cancelar_repouso()
        self.tocando = True
        if self.tocador is None:
            self._montar()
        elif not self.montando:
            self.tocador.set_state(Gst.State.PLAYING)

    def pausar(self):
        if not self.tocando:
            return
        self.tocando = False
        if self.tocador:
            self.tocador.set_state(Gst.State.PAUSED)
            self.repouso_id = GLib.timeout_add_seconds(SEGUNDOS_ATE_REPOUSO, self._repousar)

    def destruir(self):
        self._cancelar_repouso()
        self._soltar()
        super().destruir()

    # --- interno ---

    def _montar(self):
        if not self.video or not os.path.isfile(self.video):
            log.warning(_("%s: video not found: %s"), self.conector, self.video)
            self.janela.hide()
            return
        self.montando = True
        self.na_placa = placa.disponivel() and not self.placa_nao_aceita
        self.decodificadores_da_placa.clear()
        if self.na_placa:
            try:
                self.saida = criar_saida_de_video(("glimagesink",))
            except RuntimeError:
                placa.desistir(_("there is no OpenGL output"))
                self.na_placa = False
        if not self.na_placa:
            self.saida = criar_saida_de_video()
        # Pixels quadrados. Sem isto, a saída usa o tamanho
        # físico informado pela tela, muitas vezes errado, e deixa barras nas laterais.
        if self.saida.find_property("pixel-aspect-ratio"):
            Gst.util_set_object_arg(self.saida, "pixel-aspect-ratio", "1/1")
        # Quadros atrasados são descartados em vez de acumular.
        self.saida.set_property("qos", True)
        _gstvideo.gst_video_overlay_set_window_handle(
            hash(self.saida), (self._criar_palco() if self.na_placa else self.janela.get_window()).get_xid()
        )
        self.corte = None if self.na_placa else Gst.ElementFactory.make("videocrop", None)
        t = self.tocador = Gst.ElementFactory.make("playbin", None)
        t.set_property("uri", Gst.filename_to_uri(self.video))
        t.set_property(
            "flags", (COM_SOM if self.som else SEM_SOM) | (SEM_CONVERSAO if self.na_placa else 0)
        )
        t.set_property("volume", (self.volume / 100) ** 3)
        t.set_property("video-sink", self.saida)
        # No playbin, e não na saída: ele repassa o próprio valor para a saída.
        t.set_property("force-aspect-ratio", self.ajuste == "inteiro")
        if self.corte:
            t.set_property("video-filter", self.corte)
        t.connect("deep-element-added", self._ao_criar_elemento)
        if self.na_placa:
            t.connect("deep-element-removed", self._ao_tirar_elemento)
            self.espera_placa = GLib.timeout_add_seconds(SEGUNDOS_PARA_A_PLACA, self._placa_demorou)
        self.barramento = t.get_bus()
        self.barramento.add_signal_watch()
        self.barramento.connect("message", self._ao_receber)
        t.set_state(Gst.State.PAUSED)

    def _criar_palco(self):
        """Janela interna onde a placa desenha. Pode passar da borda, para cortar a sobra."""
        atributos = Gdk.WindowAttr()
        atributos.window_type = Gdk.WindowType.CHILD
        atributos.wclass = Gdk.WindowWindowClass.INPUT_OUTPUT
        atributos.width, atributos.height = self.area[2:]
        self.palco = Gdk.Window.new(self.janela.get_window(), atributos, 0)
        self.palco.show()
        self.palco.get_display().sync()
        return self.palco

    def _ao_tirar_elemento(self, _tocador, _pai, elemento):
        self.decodificadores_da_placa.discard(elemento.get_name())

    def _placa_demorou(self):
        self.espera_placa = 0
        self._voltar_ao_processador(_("the card did not respond in time"))
        return GLib.SOURCE_REMOVE

    def _voltar_ao_processador(self, falha=None):
        """Com falha, a placa sai de uso; sem, ela só não aceita este vídeo."""
        if falha:
            placa.desistir(falha)
        self.placa_nao_aceita = True
        self._soltar()
        if self.tocando:
            self._montar()

    def _ao_criar_elemento(self, _tocador, _pai, elemento):
        if self.na_placa and placa.eh_da_placa(elemento):
            self.decodificadores_da_placa.add(elemento.get_name())
        # Cada fio do decodificador guarda quadros inteiros na memória, e dividir o
        # trabalho também custa. A cópia leve toca com um fio só.
        if elemento.find_property("max-threads"):
            leve = self.video != self.original
            elemento.set_property("max-threads", 1 if leve else FIOS_DECODIFICADOR)
        # Decodificar direto na memória da saída Xv faz ela criar e destruir um
        # quadro compartilhado de 3 MB a cada imagem. Copiar sai bem mais barato.
        if elemento.find_property("direct-rendering"):
            elemento.set_property("direct-rendering", False)

    def _ao_receber(self, _barramento, msg):
        if self.tocador is None:
            return
        if msg.type == Gst.MessageType.ASYNC_DONE and self.montando:
            if self.na_placa and not self.decodificadores_da_placa:
                log.info(_("%s: the card cannot decode this format"), self.conector)
                self._voltar_ao_processador()
                return
            self._cancelar_espera_da_placa()
            self.montando = False
            self._ajustar_corte()
            # Busca em modo segmento: a repetição emenda sem recriar nada.
            self._buscar(Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE, self.posicao)
            self.mostrar()
            if self.tocando:
                self.tocador.set_state(Gst.State.PLAYING)
        elif msg.type == Gst.MessageType.SEGMENT_DONE:
            self._buscar(Gst.SeekFlags.NONE, 0)
        elif msg.type == Gst.MessageType.EOS:
            self._buscar(Gst.SeekFlags.FLUSH, 0)
        elif msg.type == Gst.MessageType.ERROR:
            erro, detalhe = msg.parse_error()
            log.error("%s: %s (%s)", self.conector, erro.message, detalhe)
            if self.na_placa:
                self._guardar_posicao()
                self._voltar_ao_processador(_("the card failed while playing the video"))
            else:
                self._soltar()

    def _buscar(self, opcoes, inicio):
        self.tocador.seek(
            1.0,
            Gst.Format.TIME,
            opcoes | Gst.SeekFlags.SEGMENT,
            Gst.SeekType.SET,
            inicio,
            Gst.SeekType.NONE,
            -1,
        )

    def _ajustar_corte(self):
        """Para preencher o monitor, corta as sobras em vez de achatar a imagem."""
        if self.na_placa and self.palco:
            self.palco.move_resize(0, 0, *self.area[2:])
        if self.tocador is None or self.ajuste != "preencher":
            return
        if not self.na_placa and self.corte is None:
            return
        caps = (self.saida if self.na_placa else self.corte).get_static_pad("sink").get_current_caps()
        if caps is None:
            return
        formato = caps.get_structure(0)
        l, a = formato.get_value("width"), formato.get_value("height")
        ok, num, den = formato.get_fraction("pixel-aspect-ratio")
        par = num / den if ok and den else 1
        proporcao = self.area[2] / self.area[3]
        if self.na_placa:
            # A imagem é desenhada maior que a janela, e a sobra fica de fora.
            largura, altura = self.area[2:]
            nova_l = max(largura, round(altura * l * par / a))
            nova_a = max(altura, round(largura * a / (l * par)))
            self.palco.move_resize((largura - nova_l) // 2, (altura - nova_a) // 2, nova_l, nova_a)
            return
        lados = topos = 0
        if l * par / a > proporcao:
            lados = int((l - a * proporcao / par) / 2) & ~1
        else:
            topos = int((a - l * par / proporcao) / 2) & ~1
        for nome, valor in (("left", lados), ("right", lados), ("top", topos), ("bottom", topos)):
            self.corte.set_property(nome, valor)

    def _cancelar_espera_da_placa(self):
        if self.espera_placa:
            GLib.source_remove(self.espera_placa)
            self.espera_placa = 0

    def _guardar_posicao(self):
        if self.tocador:
            ok, posicao = self.tocador.query_position(Gst.Format.TIME)
            if ok:
                self.posicao = posicao

    def _repousar(self):
        self.repouso_id = 0
        self._guardar_posicao()
        self._soltar()
        self.ao_repousar()
        return GLib.SOURCE_REMOVE

    def _cancelar_repouso(self):
        if self.repouso_id:
            GLib.source_remove(self.repouso_id)
            self.repouso_id = 0

    def _soltar(self):
        """Desfaz o reprodutor inteiro: decodificador, quadros e conexão de som."""
        self.montando = False
        self._cancelar_espera_da_placa()
        if self.tocador is None:
            return
        self.janela.hide()
        self.barramento.remove_signal_watch()
        self.tocador.set_state(Gst.State.NULL)
        self.tocador = self.saida = self.corte = self.barramento = None
        if self.palco:
            self.palco.destroy()
            self.palco = None
        _libc.malloc_trim(0)


class Janelas:
    """Diz quais monitores estão cobertos por janela maximizada ou em tela cheia."""

    def __init__(self, ao_mudar):
        self.ao_mudar = ao_mudar
        self.espera = 0
        self.tela = Wnck.Screen.get_default()
        self.tela.force_update()
        self.tela.connect("window-opened", self._abriu)
        self.tela.connect("window-closed", self._agendar)
        self.tela.connect("active-workspace-changed", self._agendar)
        for janela in self.tela.get_windows():
            self._ligar(janela)

    def _ligar(self, janela):
        # O sinal morre junto com a janela; não há lista para vazar.
        janela.connect("state-changed", self._agendar)
        janela.connect("geometry-changed", self._agendar)
        janela.connect("workspace-changed", self._agendar)

    def _abriu(self, _tela, janela):
        self._ligar(janela)
        self._agendar()

    def _agendar(self, *_):
        if not self.espera:
            self.espera = GLib.timeout_add(300, self._avisar)

    def _avisar(self):
        self.espera = 0
        self.ao_mudar()
        return GLib.SOURCE_REMOVE

    def cobre(self, area, escala):
        espaco = self.tela.get_active_workspace()
        for j in self.tela.get_windows():
            if j.is_minimized() or not (j.is_maximized() or j.is_fullscreen()):
                continue
            if j.get_window_type() in (Wnck.WindowType.DESKTOP, Wnck.WindowType.DOCK):
                continue
            if espaco and not j.is_visible_on_workspace(espaco):
                continue
            x, y, l, a = j.get_geometry()
            cx, cy = (x + l / 2) / escala, (y + a / 2) / escala
            if area.x <= cx < area.x + area.width and area.y <= cy < area.y + area.height:
                return True
        return False


class CopiasLeves:
    """Entrega a cópia leve do vídeo, ou o original enquanto a cópia não existe."""

    def __init__(self, ao_ficar_pronta):
        self.ao_ficar_pronta = ao_ficar_pronta
        self.processo = None
        self.recusados = set()

    def escolher(self, video, largura, altura):
        copia = comum.caminho_leve(video, largura, altura) if video else None
        if copia is None:
            return video
        if os.path.exists(copia):
            return copia
        # Uma conversão por vez; as outras são pedidas de novo quando esta acabar.
        if self.processo is None and copia not in self.recusados:
            log.info(_("preparing the light copy of %s"), video)
            self.processo = Gio.Subprocess.new(
                comum.comando("leve", video, copia, str(largura), str(altura)),
                Gio.SubprocessFlags.NONE,
            )
            self.processo.wait_async(None, self._terminou, copia)
        return video

    def _terminou(self, processo, resultado, copia):
        processo.wait_finish(resultado)
        self.processo = None
        if not os.path.exists(copia):
            self.recusados.add(copia)
        self._limpar(copia)
        self.ao_ficar_pronta()

    @staticmethod
    def _limpar(manter):
        pasta = os.path.dirname(manter)
        if not os.path.isdir(pasta):
            return
        total = 0
        for item in sorted(os.scandir(pasta), key=lambda i: i.stat().st_mtime, reverse=True):
            total += item.stat().st_size
            if total > LIMITE_COPIAS_LEVES and item.path != manter:
                os.remove(item.path)

    def parar(self):
        if self.processo:
            self.processo.send_signal(signal.SIGTERM)


class Fundo:
    """Cuida da imagem de fundo do GNOME e devolve a original ao desligar."""

    CHAVES = ("picture-uri", "picture-uri-dark", "picture-options", "primary-color")

    def __init__(self):
        fonte = Gio.SettingsSchemaSource.get_default()
        esquema = "org.gnome.desktop.background"
        tem = fonte is not None and fonte.lookup(esquema, True) is not None
        self.ajustes = Gio.Settings.new(esquema) if tem else None
        self.papel = self.opcao = None

    def usar(self, papel, ajuste):
        """Imagem vai direto para o fundo; de vídeo, vai o primeiro quadro."""
        if self.ajustes is None or (papel, ajuste) == (self.papel, self.opcao) or not os.path.isfile(papel):
            return
        self.papel, self.opcao = papel, ajuste
        if comum.eh_imagem(papel):
            self._aplicar(papel)
            return
        imagem = comum.caminho_imagem(os.path.join(comum.DIR_DADOS, "fundo"), papel)
        if os.path.exists(imagem):
            self._aplicar(imagem)
            return
        processo = Gio.Subprocess.new(
            comum.comando("quadro", papel, imagem), Gio.SubprocessFlags.STDERR_SILENCE
        )
        processo.wait_check_async(None, self._extraido, (papel, imagem))

    def _extraido(self, processo, resultado, dados):
        papel, imagem = dados
        try:
            processo.wait_check_finish(resultado)
        except GLib.Error as e:
            log.warning(_("no frame for the background: %s"), e.message)
            return
        if papel == self.papel:
            self._aplicar(imagem)
            pasta = os.path.dirname(imagem)
            for outro in os.listdir(pasta):
                if os.path.join(pasta, outro) != imagem:
                    os.remove(os.path.join(pasta, outro))

    def _atual(self):
        return {c: self.ajustes.get_string(c) for c in self.CHAVES}

    def _aplicar(self, imagem):
        estado = comum.ler_json(comum.ESTADO)
        atual = self._atual()
        # Se o fundo não é o que o Miragem pôs, foi a pessoa quem escolheu: é esse que volta.
        if atual != estado.get("aplicado"):
            estado["original"] = atual
        uri = GLib.filename_to_uri(imagem, None)
        opcao = comum.AJUSTES[self.opcao]
        estado["aplicado"] = dict(zip(self.CHAVES, (uri, uri, opcao, "#000000")))
        comum.gravar_json(comum.ESTADO, estado)
        for chave, valor in estado["aplicado"].items():
            self.ajustes.set_string(chave, valor)
        Gio.Settings.sync()

    def devolver(self):
        self.papel = self.opcao = None
        estado = comum.ler_json(comum.ESTADO)
        if self.ajustes is None or not estado:
            return
        if self._atual() == estado.get("aplicado"):
            for chave in self.CHAVES:
                uri = estado.get("original", {}).get(chave, "")
                # Quadro temporário do Hidamari não é o fundo original de ninguém.
                if not uri or "/hidamari/static-" in uri:
                    self.ajustes.reset(chave)
                else:
                    self.ajustes.set_string(chave, uri)
            Gio.Settings.sync()
        os.remove(comum.ESTADO)


class Motor:
    def __init__(self):
        self.config = comum.com_quadros(comum.ler_config())
        self.telas = {}
        self.espera_monitores = 0
        # Vem preenchido quando o motor recomeça no lugar.
        anterior = json.loads(os.environ.pop("MIRAGEM_ESTADO", "{}"))
        self.pausado = anterior.get("pausado", False)
        self.bloqueada = anterior.get("bloqueada", False)
        self.posicoes = anterior.get("posicoes", {})
        self.bandeja = None
        self.fundo = Fundo()
        self.copias = CopiasLeves(self._conferir_monitores)
        self.janelas = Janelas(self.atualizar_reproducao)

        tela = Gdk.Screen.get_default()
        tela.connect("monitors-changed", self._monitores_mudaram)
        tela.connect("size-changed", self._monitores_mudaram)

        self.vigia = comum.vigiar_config(self._reler_config)
        self.barramento = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        for nome in ("org.gnome.ScreenSaver", "org.cinnamon.ScreenSaver", "org.freedesktop.ScreenSaver"):
            self.barramento.signal_subscribe(
                None, nome, "ActiveChanged", None, None, Gio.DBusSignalFlags.NONE, self._bloqueio
            )
        self.barramento.register_object(
            comum.MOTOR_OBJETO, Gio.DBusNodeInfo.new_for_xml(comum.MOTOR_XML).interfaces[0],
            self._responder, None, None,
        )
        self.aplicar()

    def _responder(self, _con, _de, _obj, _interface, metodo, _dados, chamada):
        if metodo == "AlternarPausa":
            self.alternar_pausa()
            if self.bandeja:
                self.bandeja.atualizar()
            chamada.return_value(None)
            return
        if metodo == "Pausado":
            chamada.return_value(GLib.Variant("(b)", (self.pausado,)))
            return
        videos = [t for t in self.telas.values() if isinstance(t, TelaVideo) and t.tocador]
        onde = "" if not videos else "placa" if any(t.na_placa for t in videos) else "processador"
        chamada.return_value(GLib.Variant("(ss)", (onde, placa.motivo())))

    def aplicar(self):
        if not self.config["ativo"]:
            self.sair(devolver_fundo=True)
            return
        self._conferir_monitores()
        self._conferir_bandeja()
        if self.config["quadro_no_fundo"] or comum.eh_imagem(self.config["papel"]):
            self.fundo.usar(self.config["papel"], self.config["ajuste"])
        else:
            self.fundo.devolver()

    def _conferir_monitores(self):
        """Deixa exatamente uma Tela por monitor ligado, e nenhuma a mais."""
        display = Gdk.Display.get_default()
        self.monitores = {}
        for i in range(display.get_n_monitors()):
            monitor = display.get_monitor(i)
            area = monitor.get_geometry()
            if area.width > 0 and area.height > 0:
                self.monitores[monitor.get_model() or f"monitor-{i}"] = (
                    area,
                    monitor.get_scale_factor(),
                    monitor.is_primary() or display.get_n_monitors() == 1,
                )
        for conector in list(self.telas):
            if self._tipo_de_tela(conector) is not type(self.telas[conector]):
                self.telas.pop(conector).destruir()
        for conector, (area, escala, principal) in self.monitores.items():
            tipo = self._tipo_de_tela(conector)
            if tipo is None:
                continue
            original = video = comum.papel_do_monitor(self.config, conector)
            if self.config["modo_leve"] and tipo is TelaVideo:
                video = self.copias.escolher(video, area.width * escala, area.height * escala)
            tela = self.telas.get(conector)
            if tela is None:
                tela = self.telas[conector] = tipo(conector)
                novo = tipo is TelaVideo
                if novo:
                    tela.ao_repousar = self._video_repousou
            else:
                novo = False
            tela.posicionar(area)
            tela.configurar(
                original,
                video,
                principal and not self.config["mudo"] and self.config["volume"] > 0,
                self.config["volume"],
                self.config["ajuste"],
            )
            if novo:
                video, posicao = self.posicoes.pop(conector, (None, 0))
                if video == original:
                    tela.posicao = posicao
        self.atualizar_reproducao()

    def _video_repousou(self):
        """O driver da placa só devolve a memória dele quando o processo recomeça."""
        videos = {c: t for c, t in self.telas.items() if isinstance(t, TelaVideo)}
        if placa.disponivel() and not any(t.tocador for t in videos.values()):
            os.environ["MIRAGEM_ESTADO"] = json.dumps({
                "pausado": self.pausado,
                "bloqueada": self.bloqueada,
                "posicoes": {c: (t.original, t.posicao) for c, t in videos.items()},
            })
            self.sair()
            virar("motor")

    def _conferir_bandeja(self):
        if self.config["bandeja"] and not self.dispensavel():
            if self.bandeja is None:
                self.bandeja = Bandeja(self.barramento, lambda: self.pausado, self.alternar_pausa)
            else:
                self.bandeja.atualizar()
        elif self.bandeja:
            self.bandeja.remover()
            self.bandeja = None

    def alternar_pausa(self):
        self.pausado = not self.pausado
        self.barramento.emit_signal(
            None, comum.MOTOR_OBJETO, comum.MOTOR_ID, "PausaMudou",
            GLib.Variant("(b)", (self.pausado,)),
        )
        self.atualizar_reproducao()

    def _tipo_de_tela(self, conector):
        """Classe da tela do monitor, ou None se o fundo do sistema já basta."""
        if conector not in self.monitores:
            return None
        papel = comum.papel_do_monitor(self.config, conector)
        if not papel:
            return None
        if not comum.eh_imagem(papel):
            return TelaVideo
        return TelaImagem if papel != self.config["papel"] or not self.fundo.ajustes else None

    def dispensavel(self):
        """Só há a imagem do fundo do sistema: não sobra trabalho para o motor."""
        papeis = {self.config["papel"], *self.config["monitores"].values()} - {""}
        return not self.telas and all(p == self.config["papel"] and comum.eh_imagem(p) for p in papeis)

    def atualizar_reproducao(self):
        for conector, tela in self.telas.items():
            area, escala, _principal = self.monitores[conector]
            coberta = self.config["pausar_maximizado"] and self.janelas.cobre(area, escala)
            if self.bloqueada or self.pausado or coberta:
                tela.pausar()
            else:
                tela.tocar()

    def _monitores_mudaram(self, *_):
        # Uma troca de monitor gera vários avisos seguidos; basta conferir uma vez.
        if self.espera_monitores:
            GLib.source_remove(self.espera_monitores)
        self.espera_monitores = GLib.timeout_add(700, self._monitores_assentaram)

    def _monitores_assentaram(self):
        self.espera_monitores = 0
        self._conferir_monitores()
        return GLib.SOURCE_REMOVE

    def _reler_config(self):
        nova = comum.com_quadros(comum.ler_config())
        if nova != self.config:
            if nova["ativo"] and nova["placa"] != self.config["placa"]:
                # A escolha vale desde o início do GStreamer: recomeça o motor no lugar.
                self.sair()
                virar("motor")
            self.config = nova
            self.aplicar()
            if nova["ativo"] and self.dispensavel():
                self.sair()

    def _bloqueio(self, _con, _de, _obj, _interface, _sinal, dados):
        self.bloqueada = bool(dados.unpack()[0])
        self.atualizar_reproducao()

    def sair(self, devolver_fundo=False):
        for tela in self.telas.values():
            tela.destruir()
        self.telas.clear()
        self.copias.parar()
        if self.bandeja:
            self.bandeja.remover()
            self.bandeja = None
        if devolver_fundo:
            self.fundo.devolver()
        Gtk.main_quit()
        return GLib.SOURCE_REMOVE


def main():
    logging.basicConfig(level=logging.INFO, format="miragem: %(message)s")
    GLib.set_prgname("miragem")
    if not Gtk.init_check(sys.argv)[0]:
        sys.exit(_("miragem: no access to the display"))
    # Um motor por sessão. O nome também é como a janela sabe que ele está no ar.
    con = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    if not comum.pedir_nome(con, comum.MOTOR_ID):
        log.info(_("already running"))
        return
    config = comum.com_quadros(comum.ler_config())
    if not config["ativo"]:
        Fundo().devolver()
        return
    if config["placa"]:
        placa.preparar()
    Gst.init(None)
    placa.iniciar(config["placa"])
    motor = Motor()
    for sinal in (signal.SIGINT, signal.SIGTERM):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sinal, motor.sair)
    if not motor.dispensavel():
        Gtk.main()
    if motor.config["ativo"] and motor.config["bandeja"] and motor.dispensavel():
        virar("bandeja")


if __name__ == "__main__":
    main()
