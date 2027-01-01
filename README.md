<p align="center"><img src="dados/icones/app.miragem.Miragem.svg" width="128" alt="Miragem logo"></p>
<h1 align="center">Miragem</h1>
<p align="center">Live and static wallpapers for Linux, in one place, using little memory.</p>
<p align="center"><strong>English</strong> | <a href="README.pt-BR.md">Português</a></p>

![Miragem window](imagens/en/janela.png)

## What it does

- Plays a video (live) or shows an image (static) behind windows and icons.
- Keeps everything in one library, with tabs to see only live or only static wallpapers.
- With an image, it applies the wallpaper and closes the player: only the tray icon stays open.
- Has a tray icon to open, pause, switch and turn off. You can hide it from its own menu or in the settings.
- Decodes on the processor or, if you prefer, on the graphics card.
- Shows its own memory and processor usage, with a chart, in a side panel.
- Switches any video between Live and Static with a right click: **Use as image** leaves the video still on its first frame, with nothing playing, and **Back to video** undoes it. The file is not changed.
- Pauses when a maximized or full screen window covers the monitor, or when the screen is locked. After 10 seconds paused, it releases the video from memory.
- Fits the screen in three ways: fill (crops the excess), fit (shows everything, with bars) or stretch.
- Accepts a different wallpaper on each monitor.
- Shows the Wallpaper Engine videos that Steam has already downloaded, in a **Steam** tab with search and categories.
- In **light mode**, plays a copy of the video at up to 30 frames per second, at the size of your monitor. The copy is created once, and the original file is not changed.
- Speaks English and Portuguese, following the system language.
- With sound off, opens no connection to the audio system.
- Uses the first frame of the video as the background image and gives your own image back when you turn it off.

## Why it exists

[Hidamari](https://github.com/jeffshee/hidamari) is the foundation and the inspiration of this project. The fork started because of high RAM usage on one specific computer (8 GB, NVIDIA, GNOME on X11): about 5 GB after hours of use. The same computer had also been shutting down by itself, with no confirmed relation to this.

- **Cause of the usage:** on that computer, each time the monitor was turned back on, a new player was created without closing the previous one.
- **Solution:** a single GStreamer engine, with one player per monitor, that releases the pipeline when the video is not visible.

### Goals

- Stable memory usage, even when monitors are turned off and on.
- Processor close to 0% with the screen covered or locked.
- No audio connection when sound is off.
- Videos and images in the same library.

### Problems solved during development

| Problem | Solution |
|---|---|
| Players piling up when the monitor is turned back on | The previous one is closed before another is created. Tested with 21 cycles in [`teste_monitores.py`](testes/teste_monitores.py) |
| Memory growing on each cycle, from `malloc` fragmentation across threads | `MALLOC_ARENA_MAX=2` |
| `xvimagesink` recreating a shared frame for every image | `direct-rendering=false` on the decoder |
| Cost of decoding 1080p at 60 fps on the processor | Light mode: an H.264 copy at up to 30 fps, `fastdecode` and no B-frames |
| Side bars, caused by the wrong physical size reported by the monitor | `pixel-aspect-ratio=1/1` on the sink and cropping calculated by Miragem |

## Miragem or Hidamari?

Both are free software, and the choice depends on what you need.

- **Choose Hidamari** if you want web pages or streaming videos as your wallpaper, prefer to install with Flatpak, or want the graphics card to do the work with nothing to set up. It is also an older project, used by more people.
- **Choose Miragem** if your computer has little memory, or if you want videos and images in the same library.

## How much it uses

Measured on December 31, 2026 with the same 11-second video (1080p, 60 frames per second), on an AMD FX-8350 with Ubuntu 24.04, GNOME on X11 and one monitor. Memory is PSS, added up across the processes of the program. Processor is the percentage of the whole computer, with all 8 cores together, as on the Usage page.

| Situation | Memory | Processor |
|---|---|---|
| Miragem playing, light mode | 80 to 92 MB | about 3% |
| Miragem playing on the graphics card, light mode | 170 to 230 MB, plus about 160 MB on the card | 1 to 2% |
| Miragem with an image, only the tray icon | 10 MB | close to 0% |
| Miragem with an image, without the icon | 0 | 0% |
| Miragem with the video at rest, behind a maximized window | about 60 MB | close to 0% |

The graphics card figures were measured with a GTX 970 and version 1.1. Hidamari on Flatpak already uses the card with nothing to set up: on this same computer, it used less processor while playing (about 2%) and more memory (about 407 MB).

## Install

### .deb package

For Ubuntu 24.04 or newer, and other Debian-based systems with libadwaita 1.5 or newer:

1. Download the `.deb` file from the [latest release](https://github.com/victor-trindade/miragem/releases/latest).
2. In the folder where you saved it, run:

```bash
sudo apt install ./miragem_*_all.deb
```

To remove it: `sudo apt remove miragem`. Turn Miragem off first, so that your original wallpaper comes back.

### From source, without sudo for the program

```bash
sudo apt install python3-gi python3-pil gir1.2-gtk-3.0 gir1.2-adw-1 gir1.2-wnck-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-x gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-ugly gstreamer1.0-libav
git clone https://github.com/victor-trindade/miragem.git
cd miragem
./instalar.sh
```

This installs it only for your user. To remove it, run `./desinstalar.sh`; your videos stay where they are.

## Use

Open **Miragem** from the applications menu and click a video or an image. Miragem creates a `Miragem` folder in your home folder, with `Videos` and `Pictures` inside (named in your system language): whatever you put there, or in any other subfolder you create in it, shows up in the library right away. Videos in `Videos/Hidamari` and the system wallpapers show up by themselves. To use others, click **+** or drag the files onto the window. The round button over the image pauses and resumes the video. The menu button at the top opens a side panel with a shortcut to that folder and three pages:

- **Usage:** how much of the computer's memory and processor goes to Miragem, to other programs, and how much is free. It also shows a chart of the last 5 minutes and whether the video uses the card or the processor. The summary at the bottom of the window opens this page too.
- **Settings:** screen fit, light mode, graphics card, pausing, sound, starting with the computer and the tray icon.
- **About:** version, links and credits.

![Miragem settings](imagens/en/ajustes.png)

Closing the window does not stop the wallpaper. To stop it, turn off the switch in the top left corner.

### Wallpaper Engine videos

If you use Wallpaper Engine and Steam has already downloaded wallpapers to this computer, Miragem finds them by itself and shows a **Steam** tab. There is nothing to set up and no login. Steam's files are only read: nothing is copied, moved or changed, and new downloads show up by themselves.

Only wallpapers that are videos play here. The others need the Wallpaper Engine program itself, and the tab says how many were left out.

![Steam tab, with sample wallpapers](imagens/en/steam.png)

### Decoding on the graphics card

It is off by default, because it saves little processor time and costs memory and power. On a GTX 970, the card drew about 48 W playing the video on the card, between 25 and 49 W playing on the processor, and 20 W with the video paused. To use it, turn on **Decode on the graphics card** in the settings.

The `.deb` already brings the decoder (`gstreamer1.0-plugins-bad`) and the VA-API drivers for Intel and AMD (`va-driver-all`). The NVIDIA driver is the one from your system. If you install from source, you need these packages:

```bash
sudo apt install --no-install-recommends gstreamer1.0-plugins-bad va-driver-all
```

Miragem chooses by itself, in this order:

1. the card, if it decodes the video. The frame stays there all the way to the screen, without going back to RAM;
2. the processor, if the decoder is missing, or if the card does not accept the format, fails, or does not respond within 8 seconds.

The settings show which one is in use and, if something is missing, what it is. With light mode on, the card receives the H.264 copy, which almost every card can decode.

![Usage page](imagens/en/consumo.png)

## Translations

The language follows your system: Portuguese on systems in Portuguese, and English on all others. To contribute another language, copy [`idiomas/miragem.pot`](idiomas/miragem.pot) to `idiomas/<code>.po` (for example, `es.po`), translate it with [Poedit](https://poedit.net/) or a text editor, and open a pull request.

## Limits

- Decoding on the card was tested only on NVIDIA. On Intel and AMD, through VA-API, it has not been tested yet.
- The Steam tab was tested with sample files in the Wallpaper Engine format, not yet with a real collection.
- On GNOME, the tray icon needs the AppIndicator extension, which already comes with Ubuntu.
- Tested only on GNOME on X11. On Wayland it runs through XWayland and has not been tested.
- Without Xv or OpenGL, the Stretch option shows bars on the video.
- It does not play web pages or streaming videos, which Hidamari does.

## Credits

Miragem is a fork of [Hidamari](https://github.com/jeffshee/hidamari), created by [Jeff Shee](https://github.com/jeffshee) and [contributors](https://github.com/jeffshee/hidamari/graphs/contributors). The idea, the way it stays behind the windows and several solutions came from there, and the history of the original project is preserved in this repository.

Thank you to everyone who made and maintains Hidamari. If you like Miragem, leave a star there too.

### What changed from Hidamari 3.7

Changes made from December 31, 2026 onwards:

- player rewritten in GStreamer, replacing VLC, in a single process;
- a different way of handling monitors turned on and off while the program is open;
- static wallpapers in the same library;
- light mode, rest with the screen covered or locked, and pausing per monitor;
- tray icon rewritten, with no separate process while a video is playing;
- interface rewritten in GTK 4 and libadwaita;
- web pages, streaming and the Flatpak package removed;
- new name and logo.

## License

[GPL-3.0 or later](COPYING), the same as Hidamari. Hidamari © 2022 Jeff Shee and contributors. Miragem modifications © 2026 Victor Trindade.
