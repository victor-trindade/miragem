# Resource usage and graphics card

[Back to the README](../README.md) | [Português](usage.pt-BR.md)

## How much it uses

Measured on December 31, 2026 with the same 11-second video (1080p, 60 frames per second), on an AMD FX-8350 with Ubuntu 24.04, GNOME on X11 and one monitor. Memory is PSS, added up across the processes of the program. Processor is the percentage of the whole computer, with all 8 cores together, as on the Usage page.

| Situation | Memory | Processor |
|---|---|---|
| Miragem playing, light mode | 80 to 92 MB | about 3% |
| Miragem playing on the graphics card, light mode | 170 to 230 MB, plus about 160 MB on the card | 1 to 2% |
| Miragem with an image, only the tray icon | 10 MB | close to 0% |
| Miragem with an image, without the icon | 0 | 0% |
| Miragem with the video at rest, behind a maximized window | about 60 MB | close to 0% |

The graphics card figures were measured with a GTX 970 and version 1.1.

## Decoding on the graphics card

It is off by default, because it saves little processor time and costs memory and power. On a GTX 970, the card drew about 48 W playing the video on the card, between 25 and 49 W playing on the processor, and 20 W with the video paused. To use it, turn on **Decode on the graphics card** in the settings.

The `.deb` already brings the decoder (`gstreamer1.0-plugins-bad`) and the VA-API drivers for Intel and AMD (`va-driver-all`). The NVIDIA driver is the one from your system. If you install from source, you need these packages:

```bash
sudo apt install --no-install-recommends gstreamer1.0-plugins-bad va-driver-all
```

Miragem chooses by itself, in this order:

1. the card, if it decodes the video. The frame stays there all the way to the screen, without going back to RAM;
2. the processor, if the decoder is missing, or if the card does not accept the format, fails, or does not respond within 8 seconds.

The settings show which one is in use and, if something is missing, what it is. With light mode on, the card receives the H.264 copy, which almost every card can decode.

![Usage page](../imagens/en/consumo.png)
