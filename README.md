<img src="dados/icones/app.miragem.Miragem.svg" width="96" alt="Miragem logo">

# Miragem

English | [Português](README.pt-BR.md)

Video and image wallpapers for Linux, forked from [Hidamari](https://github.com/jeffshee/hidamari).

![Miragem window](imagens/en/janela.png)

## Features

- Videos and images in one library
- Pauses when a window covers the screen or the screen is locked
- A different wallpaper on each monitor
- Light mode, which plays a copy of the video at up to 30 frames per second
- Tray icon to open, pause, switch and turn off
- Wallpaper Engine videos already downloaded by Steam
- English and Portuguese, following the system language

## Screenshots

Steam tab, with sample wallpapers:

![Steam tab, with sample wallpapers](imagens/en/steam.png)

Settings:

![Miragem settings](imagens/en/ajustes.png)

Memory and processor usage:

![Usage page](imagens/en/consumo.png)

## Installation

For Ubuntu 24.04 or newer, and other Debian-based systems with libadwaita 1.5 or newer. Download the `.deb` from the [latest release](https://github.com/victor-trindade/miragem/releases/latest) and run, in the folder where you saved it:

```bash
sudo apt install ./miragem_*_all.deb
```

To uninstall, turn Miragem off, so that your original wallpaper comes back, and run `sudo apt remove miragem`.

### From source

```bash
sudo apt install python3-gi python3-pil gir1.2-gtk-3.0 gir1.2-adw-1 gir1.2-wnck-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-x gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-ugly gstreamer1.0-libav
git clone https://github.com/victor-trindade/miragem.git
cd miragem
./instalar.sh
```

This installs Miragem for your user only. To uninstall, run `./desinstalar.sh`.

## Usage

Open Miragem and click a video or an image. To add your own, use the **+** button, drag files onto the window, or put them in the `Miragem` folder inside your home folder. Right-click an item for more options. If Steam has downloaded Wallpaper Engine videos, they show up in the **Steam** tab. Closing the window does not stop the wallpaper: for that, use the switch in the top left corner.

Measurements and graphics card decoding are described in [Resource usage and graphics card](docs/usage.md).

## Limitations

- Tested only on GNOME with X11. On Wayland it runs through XWayland, untested.
- The Steam tab was tested only with sample files. Only video wallpapers play.
- On GNOME, the tray icon needs the AppIndicator extension, which Ubuntu already includes.
- Web pages and streaming videos are not supported. Hidamari supports both.

## Contributing

Report problems in the [issues](https://github.com/victor-trindade/miragem/issues).

### Translations

Copy [`idiomas/miragem.pot`](idiomas/miragem.pot) to `idiomas/<code>.po` (for example, `es.po`), translate it with [Poedit](https://poedit.net/) or a text editor, and open a pull request.

## Credits and license

Miragem is based on [Hidamari](https://github.com/jeffshee/hidamari) 3.7, by [Jeff Shee](https://github.com/jeffshee) and [contributors](https://github.com/jeffshee/hidamari/graphs/contributors). Thank you to everyone who made and maintains it. Since December 31, 2026, the player was rewritten in GStreamer and the interface in GTK 4, static images were added, and web pages, streaming and the Flatpak package were removed.

Licensed under [GPL-3.0 or later](COPYING), the same as Hidamari. Hidamari © 2022 Jeff Shee and contributors. Miragem modifications © 2026 Victor Trindade.
