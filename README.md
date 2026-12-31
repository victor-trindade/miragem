<p align="center"><img src="dados/icones/app.miragem.Miragem.svg" width="128" alt="Logo do Miragem"></p>
<h1 align="center">Miragem</h1>
<p align="center">Papéis de parede live e estáticos para Linux, num lugar só, gastando pouca memória.<br><em>Lightweight video and image wallpapers for Linux, forked from Hidamari.</em></p>

![Janela do Miragem](imagens/janela.png)

## O que ele faz

- Toca um vídeo (live) ou mostra uma imagem (estático) atrás das janelas e dos ícones.
- Reúne tudo numa biblioteca, com abas para ver só os live ou só os estáticos.
- Com imagem, aplica o papel de parede e fecha o reprodutor: só o ícone da bandeja fica aberto.
- Tem um ícone na bandeja para abrir, pausar, trocar e desligar. Dá para esconder nos ajustes.
- Pausa quando uma janela maximizada ou em tela cheia cobre o monitor, ou quando a tela é bloqueada. Depois de 10 segundos parado, solta o vídeo da memória.
- Encaixa na tela de três jeitos: preencher (corta a sobra), ajustar à tela (mostra inteiro, com barras) ou esticar.
- Aceita um papel de parede diferente em cada monitor.
- No **modo leve**, toca uma cópia do vídeo com até 30 quadros por segundo, no tamanho do seu monitor. A cópia é criada uma vez, e o arquivo original não muda.
- Sem som, não abre nenhuma conexão com o sistema de áudio.
- Usa o primeiro quadro do vídeo como imagem de fundo e devolve a sua imagem quando você desliga.

## Por que ele existe

O Miragem começou com o [Hidamari](https://github.com/jeffshee/hidamari), que mostrou como é bom ter um vídeo como papel de parede no Linux. Este fork nasceu do uso dele num computador com 8 GB de memória, e de gostar da ideia.

Tudo começou com o alto consumo de memória. O computador vinha desligando sozinho e, numa verificação do que estava aberto, o papel de parede ocupava cerca de 5 dos 8 GB, depois de horas ligado. Nada indica que os desligamentos vinham daí, mas a memória era um problema claro para resolver.

Era um caso específico daquele computador, com aquele monitor e aquela placa de vídeo: cada vez que o monitor era religado, o vídeo começava de novo sem encerrar o anterior. Investigar isso levou à vontade de experimentar outro caminho, com um reprodutor menor e pensado para máquinas com pouca memória. No meio do trabalho, o projeto virou também uma central para papéis de parede live e estáticos.

### Objetivos

- **Gastar pouco.** Um vídeo por monitor, num processo só.
- **Trabalhar só quando aparece.** Se uma janela cobre o papel de parede, o vídeo para e sai da memória.
- **Não ocupar o som à toa.** Papel de parede sem som não abre conexão de áudio.
- **Ficar num lugar só.** Vídeos e imagens na mesma biblioteca, com uma janela simples.

### Obstáculos no caminho

- **Religar o monitor.** O reprodutor antigo precisa fechar antes de o novo abrir. O teste [`testes/teste_monitores.py`](testes/teste_monitores.py) repete isso 21 vezes e confere que tudo volta ao mesmo tamanho.
- **A memória que não voltava.** Nas primeiras versões do Miragem, ela crescia um pouco a cada religada, porque o sistema guardava pedaços soltos para cada tarefa. Limitar essas reservas segurou o crescimento.
- **O processador.** Sem a ajuda da placa de vídeo, tocar 1080p a 60 quadros por segundo pesa. O modo leve cria uma cópia mais fácil de tocar, com até 30 quadros.
- **As barras nas laterais.** O monitor informava um tamanho físico errado, e o Miragem desenhava o vídeo com 1800 dos 1920 pixels de largura. Ele passou a ignorar essa medida, e daí saíram as opções de encaixe na tela.

## Miragem ou Hidamari?

Os dois são livres, e a escolha depende do que você precisa.

- **Escolha o Hidamari** se você quer páginas da web ou vídeos de streaming no papel de parede, prefere instalar por Flatpak, ou quer que a placa de vídeo faça o trabalho sem configurar nada. É também um projeto mais antigo e usado por mais gente.
- **Escolha o Miragem** se o seu computador tem pouca memória, ou se você quer vídeos e imagens na mesma biblioteca.

## Quanto ele gasta

Medido em 31/12/2026 com o mesmo vídeo de 11 segundos (1080p, 60 quadros por segundo), num AMD FX-8350 com Ubuntu 24.04, GNOME em X11 e um monitor. A memória é a PSS, somada entre os processos do programa. O processador é a porcentagem de **um** núcleo.

| Situação | Memória | Processador |
|---|---|---|
| Miragem tocando, modo leve | 80 a 92 MB | 25% |
| Miragem com imagem, só o ícone na bandeja | 10 MB | perto de 0% |
| Miragem com imagem, sem o ícone | 0 | 0% |
| Miragem com o vídeo em repouso, atrás de uma janela maximizada | cerca de 60 MB | perto de 0% |

O Miragem decodifica o vídeo no processador, a menos que o GStreamer do sistema tenha um decodificador da placa de vídeo instalado. O Hidamari em Flatpak já usa a placa: neste mesmo computador, ele gastou menos processador tocando (17%) e mais memória (cerca de 407 MB).

## Instalar

### Pacote .deb

Para Ubuntu 24.04 ou mais novo, e outros sistemas baseados em Debian com libadwaita 1.5 ou mais nova:

1. Baixe o arquivo `.deb` da [versão mais recente](https://github.com/victor-trindade/miragem/releases/latest).
2. Na pasta onde ele foi salvo, rode:

```bash
sudo apt install ./miragem_*_all.deb
```

Para remover: `sudo apt remove miragem`. Desligue o Miragem antes, para o seu papel de parede original voltar.

### Pelo código, sem sudo para o programa

```bash
sudo apt install python3-gi python3-pil gir1.2-gtk-3.0 gir1.2-adw-1 gir1.2-wnck-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-x gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-ugly gstreamer1.0-libav
git clone https://github.com/victor-trindade/miragem.git
cd miragem
./instalar.sh
```

A instalação vale só para o seu usuário. Para remover, rode `./desinstalar.sh`; os seus vídeos ficam onde estão.

## Usar

Abra o **Miragem** no menu de aplicativos e clique num vídeo ou numa imagem. Os vídeos de `Vídeos/Miragem` e `Vídeos/Hidamari`, as imagens de `Imagens/Miragem` e os papéis de parede do sistema aparecem sozinhos. Para usar outros, clique em **+** ou arraste os arquivos para a janela. Nos ajustes ficam o encaixe na tela, o modo leve, a pausa, o som, a abertura com o computador e o ícone na bandeja.

![Ajustes do Miragem](imagens/ajustes.png)

Fechar a janela não para o papel de parede. Para parar, desligue a chave no canto superior esquerdo.

## Limites

- No GNOME, o ícone da bandeja precisa da extensão AppIndicator, que já vem no Ubuntu.
- Testado só no GNOME em X11. No Wayland, roda pelo XWayland e não foi testado.
- Sem Xv nem OpenGL, a opção Esticar mostra barras no vídeo.
- Não toca páginas da web nem vídeos de streaming, que o Hidamari toca.

## Créditos

O Miragem é um fork do [Hidamari](https://github.com/jeffshee/hidamari), criado por [Jeff Shee](https://github.com/jeffshee) e [colaboradores](https://github.com/jeffshee/hidamari/graphs/contributors). A ideia, o modo de ficar atrás das janelas e várias soluções vieram de lá, e o histórico do projeto original está preservado neste repositório.

Obrigado a quem fez e mantém o Hidamari. Se você gosta do Miragem, deixe também uma estrela lá.

### O que mudou em relação ao Hidamari 3.7

Mudanças feitas a partir de 31 de dezembro de 2026:

- reprodutor refeito em GStreamer, no lugar do VLC, num processo só;
- outro modo de tratar monitores ligados e desligados com o programa aberto;
- papéis de parede estáticos na mesma biblioteca;
- modo leve, repouso com a tela coberta ou bloqueada e pausa por monitor;
- ícone na bandeja refeito, sem processo separado enquanto há vídeo;
- interface refeita em GTK 4 e libadwaita;
- remoção das páginas da web, do streaming e do pacote Flatpak;
- nome e logo novos.

## Licença

[GPL-3.0 ou posterior](COPYING), a mesma do Hidamari. Hidamari © 2022 Jeff Shee e colaboradores. Modificações do Miragem © 2026 Victor Trindade.
