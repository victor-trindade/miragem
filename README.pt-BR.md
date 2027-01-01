<p align="center"><img src="dados/icones/app.miragem.Miragem.svg" width="128" alt="Logo do Miragem"></p>
<h1 align="center">Miragem</h1>
<p align="center">Papéis de parede live e estáticos para Linux, num lugar só, gastando pouca memória.</p>
<p align="center"><a href="README.md">English</a> | <strong>Português</strong></p>

![Janela do Miragem](imagens/janela.png)

## O que ele faz

- Toca um vídeo (live) ou mostra uma imagem (estático) atrás das janelas e dos ícones.
- Reúne tudo numa biblioteca, com abas para ver só os live ou só os estáticos.
- Com imagem, aplica o papel de parede e fecha o reprodutor: só o ícone da bandeja fica aberto.
- Tem um ícone na bandeja para abrir, pausar, trocar e desligar. Dá para ocultar pelo próprio menu ou nos ajustes.
- Decodifica no processador ou, se você quiser, na placa de vídeo.
- Mostra o próprio consumo de memória e processador, com gráfico, num painel lateral.
- Alterna qualquer vídeo entre Live e Estático pelo botão direito: **Usar como imagem** deixa o vídeo parado no primeiro quadro, sem nada tocando, e **Voltar ao vídeo** desfaz. O arquivo não muda.
- Pausa quando uma janela maximizada ou em tela cheia cobre o monitor, ou quando a tela é bloqueada. Depois de 10 segundos parado, solta o vídeo da memória.
- Encaixa na tela de três jeitos: preencher (corta a sobra), ajustar à tela (mostra inteiro, com barras) ou esticar.
- Aceita um papel de parede diferente em cada monitor.
- Mostra os vídeos do Wallpaper Engine que a Steam já baixou, numa aba **Steam** com busca e categorias.
- No **modo leve**, toca uma cópia do vídeo com até 30 quadros por segundo, no tamanho do seu monitor. A cópia é criada uma vez, e o arquivo original não muda.
- Fala português e inglês, conforme o idioma do sistema.
- Sem som, não abre nenhuma conexão com o sistema de áudio.
- Usa o primeiro quadro do vídeo como imagem de fundo e devolve a sua imagem quando você desliga.

## Por que ele existe

O [Hidamari](https://github.com/jeffshee/hidamari) é a base e a inspiração deste projeto. O fork começou por causa do alto consumo de RAM em um computador específico (8 GB, NVIDIA, GNOME em X11): cerca de 5 GB depois de horas de uso. O mesmo computador também vinha desligando sozinho, sem relação confirmada com isso.

- **Causa do consumo:** nesse computador, cada religada do monitor criava um reprodutor novo sem encerrar o anterior.
- **Solução:** um motor único em GStreamer, com um reprodutor por monitor e liberação do pipeline quando o vídeo não está visível.

### Objetivos

- Uso de memória estável, mesmo ao religar monitores.
- Processador perto de 0% com a tela coberta ou bloqueada.
- Nenhuma conexão de áudio quando o som está desligado.
- Vídeos e imagens na mesma biblioteca.

### Problemas resolvidos no desenvolvimento

| Problema | Solução |
|---|---|
| Reprodutores acumulados ao religar o monitor | O anterior é encerrado antes de criar outro. Teste com 21 ciclos em [`teste_monitores.py`](testes/teste_monitores.py) |
| Memória crescendo a cada ciclo, por fragmentação do `malloc` entre threads | `MALLOC_ARENA_MAX=2` |
| `xvimagesink` recriando um quadro compartilhado a cada imagem | `direct-rendering=false` no decodificador |
| Custo de decodificar 1080p a 60 qps no processador | Modo leve: cópia em H.264 com até 30 qps, `fastdecode` e sem quadros B |
| Barras laterais, por causa do tamanho físico errado informado pelo monitor | `pixel-aspect-ratio=1/1` no sink e corte calculado pelo Miragem |

## Miragem ou Hidamari?

Os dois são livres, e a escolha depende do que você precisa.

- **Escolha o Hidamari** se você quer páginas da web ou vídeos de streaming no papel de parede, prefere instalar por Flatpak, ou quer que a placa de vídeo faça o trabalho sem configurar nada. É também um projeto mais antigo e usado por mais gente.
- **Escolha o Miragem** se o seu computador tem pouca memória, ou se você quer vídeos e imagens na mesma biblioteca.

## Quanto ele gasta

Medido em 31/12/2026 com o mesmo vídeo de 11 segundos (1080p, 60 quadros por segundo), num AMD FX-8350 com Ubuntu 24.04, GNOME em X11 e um monitor. A memória é a PSS, somada entre os processos do programa. O processador é a porcentagem do computador inteiro, com os 8 núcleos juntos, como na página Consumo.

| Situação | Memória | Processador |
|---|---|---|
| Miragem tocando, modo leve | 80 a 92 MB | cerca de 3% |
| Miragem tocando na placa de vídeo, modo leve | 170 a 230 MB, mais cerca de 160 MB na placa | 1 a 2% |
| Miragem com imagem, só o ícone na bandeja | 10 MB | perto de 0% |
| Miragem com imagem, sem o ícone | 0 | 0% |
| Miragem com o vídeo em repouso, atrás de uma janela maximizada | cerca de 60 MB | perto de 0% |

A medida na placa foi feita com uma GTX 970 e a versão 1.1. O Hidamari em Flatpak já usa a placa sem configurar nada: neste mesmo computador, ele gastou menos processador tocando (cerca de 2%) e mais memória (cerca de 407 MB).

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

Abra o **Miragem** no menu de aplicativos e clique num vídeo ou numa imagem. O Miragem cria a pasta `Miragem` na sua pasta pessoal, com `Vídeos` e `Imagens` dentro: o que você colocar ali, ou em qualquer outra subpasta que criar nela, entra na biblioteca na hora. Os vídeos de `Vídeos/Hidamari` e os papéis de parede do sistema aparecem sozinhos. Para usar outros, clique em **+** ou arraste os arquivos para a janela. O botão redondo sobre a imagem pausa e retoma o vídeo. O botão de menu, no alto, abre um painel lateral com um atalho para essa pasta e três páginas:

- **Consumo:** quanto da memória e do processador do computador vai para o Miragem, para os outros programas e quanto está livre. Mostra também um gráfico dos últimos 5 minutos e se o vídeo usa a placa ou o processador. O resumo no rodapé da janela também abre esta página.
- **Ajustes:** encaixe na tela, modo leve, placa de vídeo, pausa, som, abertura com o computador e ícone na bandeja.
- **Sobre:** versão, endereços e créditos.

![Ajustes do Miragem](imagens/ajustes.png)

Fechar a janela não para o papel de parede. Para parar, desligue a chave no canto superior esquerdo.

### Vídeos do Wallpaper Engine

Se você usa o Wallpaper Engine e a Steam já baixou wallpapers neste computador, o Miragem os encontra sozinho e mostra uma aba **Steam**. Não há nada para configurar nem login. Os arquivos da Steam são só lidos: nada é copiado, movido ou alterado, e o que for baixado depois aparece sozinho.

Só os wallpapers em vídeo tocam aqui. Os outros precisam do próprio programa Wallpaper Engine, e a aba diz quantos ficaram de fora.

![Aba Steam, com wallpapers de exemplo](imagens/steam.png)

### Decodificar na placa de vídeo

Vem desligado, porque poupa pouco processador e custa memória e energia. Numa GTX 970, a placa ficou em cerca de 48 W tocando o vídeo por ela, entre 25 e 49 W tocando pelo processador e em 20 W com o vídeo em pausa. Para usar, ligue **Decodificar na placa de vídeo** nos ajustes.

O `.deb` já instala junto o decodificador (`gstreamer1.0-plugins-bad`) e os drivers VA-API de Intel e AMD (`va-driver-all`). O driver da NVIDIA é o do próprio sistema. Quem instala pelo código precisa destes pacotes:

```bash
sudo apt install --no-install-recommends gstreamer1.0-plugins-bad va-driver-all
```

O Miragem escolhe sozinho, nesta ordem:

1. a placa, se ela decodifica o vídeo. O quadro fica nela até a tela, sem voltar para a RAM;
2. o processador, se faltar o decodificador, se a placa não aceitar o formato, se falhar ou se não responder em 8 segundos.

Os ajustes mostram qual está em uso e, se faltar algo, o que é. Com o modo leve ligado, a placa recebe a cópia em H.264, que quase toda placa decodifica.

![Tela de consumo](imagens/consumo.png)

## Traduções

O idioma segue o do sistema: português para quem usa o sistema em português e inglês para todos os outros. Para contribuir com outro idioma, copie [`idiomas/miragem.pot`](idiomas/miragem.pot) para `idiomas/<código>.po` (por exemplo, `es.po`), traduza com o [Poedit](https://poedit.net/) ou com um editor de texto e abra um pull request.

## Limites

- A decodificação na placa foi testada só em NVIDIA. Em Intel e AMD, por VA-API, ainda não foi testada.
- A aba Steam foi testada com arquivos de exemplo no formato do Wallpaper Engine, ainda não com uma coleção de verdade.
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
