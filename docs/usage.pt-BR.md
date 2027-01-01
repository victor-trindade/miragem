# Consumo e placa de vídeo

[Voltar ao README](../README.pt-BR.md) | [English](usage.md)

## Quanto ele gasta

Medido em 31/12/2026 com o mesmo vídeo de 11 segundos (1080p, 60 quadros por segundo), num AMD FX-8350 com Ubuntu 24.04, GNOME em X11 e um monitor. A memória é a PSS, somada entre os processos do programa. O processador é a porcentagem do computador inteiro, com os 8 núcleos juntos, como na página Consumo.

| Situação | Memória | Processador |
|---|---|---|
| Miragem tocando, modo leve | 80 a 92 MB | cerca de 3% |
| Miragem tocando na placa de vídeo, modo leve | 170 a 230 MB, mais cerca de 160 MB na placa | 1 a 2% |
| Miragem com imagem, só o ícone na bandeja | 10 MB | perto de 0% |
| Miragem com imagem, sem o ícone | 0 | 0% |
| Miragem com o vídeo em repouso, atrás de uma janela maximizada | cerca de 60 MB | perto de 0% |

A medida na placa foi feita com uma GTX 970 e a versão 1.1.

## Decodificar na placa de vídeo

Vem desligado, porque poupa pouco processador e custa memória e energia. Numa GTX 970, a placa ficou em cerca de 48 W tocando o vídeo por ela, entre 25 e 49 W tocando pelo processador e em 20 W com o vídeo em pausa. Para usar, ligue **Decodificar na placa de vídeo** nos ajustes.

O `.deb` já instala junto o decodificador (`gstreamer1.0-plugins-bad`) e os drivers VA-API de Intel e AMD (`va-driver-all`). O driver da NVIDIA é o do próprio sistema. Quem instala pelo código precisa destes pacotes:

```bash
sudo apt install --no-install-recommends gstreamer1.0-plugins-bad va-driver-all
```

O Miragem escolhe sozinho, nesta ordem:

1. a placa, se ela decodifica o vídeo. O quadro fica nela até a tela, sem voltar para a RAM;
2. o processador, se faltar o decodificador, se a placa não aceitar o formato, se falhar ou se não responder em 8 segundos.

Os ajustes mostram qual está em uso e, se faltar algo, o que é. Com o modo leve ligado, a placa recebe a cópia em H.264, que quase toda placa decodifica.

![Tela de consumo](../imagens/consumo.png)
