<p align="center"><img src="dados/icones/app.miragem.Miragem.svg" width="128" alt="Logo do Miragem"></p>
<h1 align="center">Miragem</h1>
<p align="center">Papéis de parede live e estáticos para Linux, num lugar só, gastando pouca memória.</p>
<p align="center"><a href="README.md">English</a> | <strong>Português</strong></p>

![Janela do Miragem](imagens/janela.png)

## Por que ele existe

O Miragem nasceu de um bug no [Hidamari](https://github.com/jeffshee/hidamari) 3.7: quando o monitor desliga e liga de novo, um reprodutor novo é criado e o anterior continua aberto, somando memória a cada vez ([issue 290](https://github.com/jeffshee/hidamari/issues/290)). No computador onde o fork começou, foram 21 reprodutores e cerca de 5 GB depois de horas de uso.

O Miragem encerra o reprodutor anterior antes de abrir outro. Em um [teste](testes/teste_monitores.py) com 21 religadas simuladas, a memória foi de 91 para 97 MB.

## Leve na memória

Tocando o mesmo vídeo no mesmo computador, o Miragem usou cerca de um quarto da memória do Hidamari. Esta é a comparação em uso normal, sem o bug:

| Tocando um vídeo 1080p de 60 quadros por segundo | Memória | Processador |
|---|---|---|
| **Miragem**, modo leve | **80 a 92 MB** | cerca de 3% |
| Hidamari 3.7 (Flatpak) | cerca de 407 MB | cerca de 2% |

Quando não há vídeo à vista, o Miragem gasta ainda menos: cerca de 60 MB com uma janela maximizada na frente e 10 MB com uma imagem, só com o ícone na bandeja, com o processador perto de 0%.

<sub>Medido em 31/12/2026 com os dois programas recém-abertos, num AMD FX-8350 com GTX 970, Ubuntu 24.04 e GNOME em X11. O Hidamari toca o arquivo original pela placa de vídeo, e por isso usa menos processador. O Miragem, no modo leve, toca pelo processador uma cópia com até 30 quadros por segundo. Em outros computadores os números mudam. Mais detalhes em [Consumo e placa de vídeo](docs/usage.pt-BR.md).</sub>

O programa mostra o próprio consumo, com gráfico. No exemplo, a janela aberta também entra na conta:

![Tela de consumo](imagens/consumo.png)

## O que ele faz

- Toca um vídeo (live) ou mostra uma imagem (estático) atrás das janelas e dos ícones, tudo na mesma biblioteca.
- Alterna qualquer vídeo entre Live e Estático pelo botão direito, sem mudar o arquivo.
- Pausa quando uma janela cobre o monitor ou a tela é bloqueada, e solta o vídeo da memória depois de 10 segundos.
- No **modo leve**, toca uma cópia do vídeo com até 30 quadros por segundo, no tamanho do seu monitor.
- Aceita um papel de parede diferente em cada monitor.
- Tem um ícone na bandeja para abrir, pausar, trocar e desligar.
- Mostra os vídeos do Wallpaper Engine que a Steam já baixou.
- Devolve a sua imagem de fundo quando você desliga.
- Fala português e inglês, conforme o idioma do sistema.

## Instalar

Para Ubuntu 24.04 ou mais novo, e outros sistemas baseados em Debian com libadwaita 1.5 ou mais nova. Baixe o `.deb` da [versão mais recente](https://github.com/victor-trindade/miragem/releases/latest) e, na pasta onde ele foi salvo, rode:

```bash
sudo apt install ./miragem_*_all.deb
```

Para remover, desligue o Miragem, para o seu papel de parede original voltar, e rode `sudo apt remove miragem`.

### Pelo código

```bash
sudo apt install python3-gi python3-pil gir1.2-gtk-3.0 gir1.2-adw-1 gir1.2-wnck-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-x gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-ugly gstreamer1.0-libav
git clone https://github.com/victor-trindade/miragem.git
cd miragem
./instalar.sh
```

A instalação vale só para o seu usuário. Para remover, rode `./desinstalar.sh`; os seus vídeos ficam onde estão.

## Usar

Abra o **Miragem** e clique num vídeo ou numa imagem. Para usar os seus, clique em **+**, arraste os arquivos para a janela ou coloque-os na pasta `Miragem`, na sua pasta pessoal. Os vídeos de `Vídeos/Hidamari` e os papéis de parede do sistema aparecem sozinhos.

O botão redondo sobre a imagem pausa e retoma o vídeo. Fechar a janela não para o papel de parede: para isso, desligue a chave no canto superior esquerdo. Encaixe na tela, modo leve, som e o resto ficam nos ajustes:

![Ajustes do Miragem](imagens/ajustes.png)

### Vídeos do Wallpaper Engine

Se a Steam já baixou wallpapers do Wallpaper Engine neste computador, o Miragem os encontra sozinho e mostra uma aba **Steam**, com busca e categorias. Os arquivos da Steam são só lidos, e só os wallpapers em vídeo tocam aqui.

![Aba Steam, com wallpapers de exemplo](imagens/steam.png)

## Limitações

- Não toca páginas da web nem vídeos de streaming. Para isso, use o [Hidamari](https://github.com/jeffshee/hidamari).
- Testado só no GNOME com X11. No Wayland, roda pelo XWayland, sem teste.
- A aba Steam foi testada com arquivos de exemplo, ainda não com uma coleção de verdade.
- No GNOME, o ícone da bandeja precisa da extensão AppIndicator, que já vem no Ubuntu.

## Contribuir

Achou um problema? Conte nas [issues](https://github.com/victor-trindade/miragem/issues).

### Traduções

Copie [`idiomas/miragem.pot`](idiomas/miragem.pot) para `idiomas/<código>.po` (por exemplo, `es.po`), traduza com o [Poedit](https://poedit.net/) ou com um editor de texto e abra um pull request.

## Créditos

O Miragem é um fork do [Hidamari](https://github.com/jeffshee/hidamari) 3.7, criado por [Jeff Shee](https://github.com/jeffshee) e [colaboradores](https://github.com/jeffshee/hidamari/graphs/contributors). A ideia, o modo de ficar atrás das janelas e várias soluções vieram de lá, e o histórico do projeto original está preservado neste repositório.

Desde 31 de dezembro de 2026, o reprodutor foi refeito em GStreamer e a interface em GTK 4, entraram os papéis de parede estáticos e saíram as páginas da web, o streaming e o pacote Flatpak.

Obrigado a quem fez e mantém o Hidamari. Se você gosta do Miragem, deixe também uma estrela lá.

## Licença

[GPL-3.0 ou posterior](COPYING), a mesma do Hidamari. Hidamari © 2022 Jeff Shee e colaboradores. Modificações do Miragem © 2026 Victor Trindade.
