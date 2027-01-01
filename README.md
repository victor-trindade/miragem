<p align="center"><img src="dados/icones/app.miragem.Miragem.svg" width="128" alt="Miragem logo"></p>
<h1 align="center">Miragem</h1>
<p align="center">Live and static wallpapers for Linux, in one place, using little memory.</p>
<p align="center"><strong>English</strong> | <a href="README.pt-BR.md">Português</a></p>

![Miragem window](imagens/en/janela.png)

## Why it exists

Miragem was born from a bug in [Hidamari](https://github.com/jeffshee/hidamari) 3.7: when the monitor turns off and on again, a new player is created and the previous one stays open, adding up memory each time ([issue 290](https://github.com/jeffshee/hidamari/issues/290)). On the computer where the fork started, it reached 21 players and about 5 GB after hours of use.

Miragem closes the previous player before opening another. In a [test](testes/teste_monitores.py) with 21 simulated reconnections, memory went from 91 to 97 MB.

## Light on memory

Playing the same video on the same computer, Miragem used about a quarter of the memory of Hidamari. This compares normal use, without the bug:

| Playing a 1080p, 60 frames per second video | Memory | Processor |
|---|---|---|
| **Miragem**, light mode | **80 to 92 MB** | about 3% |
| Hidamari 3.7 (Flatpak) | about 407 MB | about 2% |

With no video in sight, Miragem uses even less: about 60 MB behind a maximized window and 10 MB with an image and only the tray icon, with the processor close to 0%.

<sub>Measured on December 31, 2026 with both programs just opened, on an AMD FX-8350 with a GTX 970, Ubuntu 24.04 and GNOME on X11. Hidamari plays the original file on the graphics card, which is why it uses less processor. Miragem, in light mode, plays a copy at up to 30 frames per second on the processor. Numbers vary on other computers. More details in [Resource usage and graphics card](docs/usage.md).</sub>

The program shows its own usage, with a chart. In this example, the open window counts too:

![Usage page](imagens/en/consumo.png)

## What it does

- Plays a video (live) or shows an image (static) behind windows and icons, all in one library.
- Switches any video between Live and Static with a right click, without changing the file.
- Pauses when a window covers the monitor or the screen is locked, and releases the video from memory after 10 seconds.
- In **light mode**, plays a copy of the video at up to 30 frames per second, at the size of your monitor.
- Accepts a different wallpaper on each monitor.
- Has a tray icon to open, pause, switch and turn off.
- Shows the Wallpaper Engine videos that Steam has already downloaded.
- Gives your own background image back when you turn it off.
- Speaks English and Portuguese, following the system language.

## Install

For Ubuntu 24.04 or newer, and other Debian-based systems with libadwaita 1.5 or newer. Download the `.deb` from the [latest release](https://github.com/victor-trindade/miragem/releases/latest) and run, in the folder where you saved it:

```bash
sudo apt install ./miragem_*_all.deb
```

To remove it, turn Miragem off, so that your original wallpaper comes back, and run `sudo apt remove miragem`.

### From source

```bash
sudo apt install python3-gi python3-pil gir1.2-gtk-3.0 gir1.2-adw-1 gir1.2-wnck-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-x gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-ugly gstreamer1.0-libav
git clone https://github.com/victor-trindade/miragem.git
cd miragem
./instalar.sh
```

This installs Miragem for your user only. To remove it, run `./desinstalar.sh`; your videos stay where they are.

## Use

Open **Miragem** and click a video or an image. To use your own, click **+**, drag the files onto the window, or put them in the `Miragem` folder inside your home folder. Videos in `Videos/Hidamari` and the system wallpapers show up by themselves.

The round button over the image pauses and resumes the video. Closing the window does not stop the wallpaper: for that, turn off the switch in the top left corner. Screen fit, light mode, sound and the rest are in the settings:

![Miragem settings](imagens/en/ajustes.png)

### Wallpaper Engine videos

If Steam has already downloaded Wallpaper Engine wallpapers to this computer, Miragem finds them by itself and shows a **Steam** tab, with search and categories. Steam's files are only read, and only wallpapers that are videos play here.

![Steam tab, with sample wallpapers](imagens/en/steam.png)

## Limitations

- It does not play web pages or streaming videos. For those, use [Hidamari](https://github.com/jeffshee/hidamari).
- Tested only on GNOME with X11. On Wayland it runs through XWayland, untested.
- The Steam tab was tested with sample files, not yet with a real collection.
- On GNOME, the tray icon needs the AppIndicator extension, which Ubuntu already includes.

## Contributing

Found a problem? Tell us in the [issues](https://github.com/victor-trindade/miragem/issues).

### Translations

Copy [`idiomas/miragem.pot`](idiomas/miragem.pot) to `idiomas/<code>.po` (for example, `es.po`), translate it with [Poedit](https://poedit.net/) or a text editor, and open a pull request.

## Credits

Miragem is a fork of [Hidamari](https://github.com/jeffshee/hidamari) 3.7, created by [Jeff Shee](https://github.com/jeffshee) and [contributors](https://github.com/jeffshee/hidamari/graphs/contributors). The idea, the way it stays behind the windows and several solutions came from there, and the history of the original project is preserved in this repository.

Since December 31, 2026, the player was rewritten in GStreamer and the interface in GTK 4, static wallpapers were added, and web pages, streaming and the Flatpak package were removed.

Thank you to everyone who made and maintains Hidamari. If you like Miragem, leave a star there too.

## License

[GPL-3.0 or later](COPYING), the same as Hidamari. Hidamari © 2022 Jeff Shee and contributors. Miragem modifications © 2026 Victor Trindade.
