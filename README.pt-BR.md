<img src="dados/icones/app.miragem.Miragem.svg" width="96" alt="Logo do Miragem">

# Miragem

[English](README.md) | Português

Papéis de parede em vídeo e em imagem para Linux, um fork do [Hidamari](https://github.com/jeffshee/hidamari).

![Janela do Miragem](imagens/janela.png)

## Recursos

- Vídeos e imagens na mesma biblioteca
- Pausa quando uma janela cobre a tela ou a tela é bloqueada
- Um papel de parede diferente em cada monitor
- Modo leve, que toca uma cópia do vídeo com até 30 quadros por segundo
- Ícone na bandeja para abrir, pausar, trocar e desligar
- Vídeos do Wallpaper Engine já baixados pela Steam
- Português e inglês, conforme o idioma do sistema

## Telas

Aba Steam, com wallpapers de exemplo:

![Aba Steam, com wallpapers de exemplo](imagens/steam.png)

Ajustes:

![Ajustes do Miragem](imagens/ajustes.png)

Consumo de memória e processador:

![Tela de consumo](imagens/consumo.png)

## Instalação

Para Ubuntu 24.04 ou mais novo, e outros sistemas baseados em Debian com libadwaita 1.5 ou mais nova. Baixe o `.deb` da [versão mais recente](https://github.com/victor-trindade/miragem/releases/latest) e, na pasta onde ele foi salvo, rode:

```bash
sudo apt install ./miragem_*_all.deb
```

Para desinstalar, desligue o Miragem, para o seu papel de parede original voltar, e rode `sudo apt remove miragem`.

### Pelo código-fonte

```bash
sudo apt install python3-gi python3-pil gir1.2-gtk-3.0 gir1.2-adw-1 gir1.2-wnck-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-x gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-ugly gstreamer1.0-libav
git clone https://github.com/victor-trindade/miragem.git
cd miragem
./instalar.sh
```

O Miragem é instalado só para o seu usuário. Para desinstalar, rode `./desinstalar.sh`.

## Uso

Abra o Miragem e clique num vídeo ou numa imagem. Para adicionar os seus, use o botão **+**, arraste os arquivos para a janela ou coloque-os na pasta `Miragem`, dentro da sua pasta pessoal. Clique com o botão direito num item para ver mais opções. Se a Steam já baixou vídeos do Wallpaper Engine, eles aparecem na aba **Steam**. Fechar a janela não para o papel de parede: para isso, use a chave no canto superior esquerdo.

As medições e a decodificação na placa de vídeo estão em [Consumo e placa de vídeo](docs/usage.pt-BR.md).

## Limitações

- Testado só no GNOME com X11. No Wayland, roda pelo XWayland, sem teste.
- A aba Steam foi testada só com arquivos de exemplo. Só os wallpapers em vídeo tocam.
- No GNOME, o ícone da bandeja precisa da extensão AppIndicator, que já vem no Ubuntu.
- Não toca páginas da web nem vídeos de streaming. O Hidamari toca os dois.

## Contribuir

Relate problemas nas [issues](https://github.com/victor-trindade/miragem/issues).

### Traduções

Copie [`idiomas/miragem.pot`](idiomas/miragem.pot) para `idiomas/<código>.po` (por exemplo, `es.po`), traduza com o [Poedit](https://poedit.net/) ou com um editor de texto e abra um pull request.

## Créditos e licença

O Miragem é baseado no [Hidamari](https://github.com/jeffshee/hidamari) 3.7, de [Jeff Shee](https://github.com/jeffshee) e [colaboradores](https://github.com/jeffshee/hidamari/graphs/contributors). Obrigado a quem fez e mantém o projeto. Desde 31 de dezembro de 2026, o reprodutor foi refeito em GStreamer e a interface em GTK 4, entraram as imagens estáticas e saíram as páginas da web, o streaming e o pacote Flatpak.

Licença [GPL-3.0 ou posterior](COPYING), a mesma do Hidamari. Hidamari © 2022 Jeff Shee e colaboradores. Modificações do Miragem © 2026 Victor Trindade.
