<div align="center">

# M-Film X-Pan for Sony

**Shoot your Sony like a film camera, panoramas included.**

An unofficial port of [M-Film](https://github.com/HNGSeries/mfilm-canon-film-simulation) to Sony cameras that run PlayMemories Camera Apps. It adds an X-Pan mode: 65:24 panoramas, like the Hasselblad XPan.<br>
Load a roll from a shelf of 68 film stocks, compose through a viewfinder HUD with the panorama mask, shoot the roll, then develop it on your computer.

**Tested on the Sony a6500.**

[Download](../../releases/latest) · [Manual](docs/MANUAL.md) · [Which cameras?](#which-cameras) · [Credits](#credits)

<img src="docs/screenshots/overview.jpg" alt="The film shelf, Home, Settings and the viewfinder HUD with the X-Pan mask" width="900">

</div>

---

## M-Film is made by HNGSeries

**M-Film is the work of [HNGSeries](https://github.com/HNGSeries).** It is a film camera's interface for Canon cameras that run Magic Lantern: the film shelf, the 68 film stocks, the viewfinder HUD, Home and the darkroom.

- The original M-Film for Canon: **https://github.com/HNGSeries/mfilm-canon-film-simulation**
- Follow M-Film: [Instagram @mfilm.official](https://www.instagram.com/mfilm.official/) · [Threads](https://www.threads.com/@mfilm.official) · [X](https://x.com/mfilm_official)
- Like it? [Buy the developer of M-Film a coffee](https://buy.stripe.com/7sY14p8d93QE5Ny5M58so02)

This Sony port runs M-Film's own C code inside a Sony camera app. The code covers the film shelf, Home and its pages, the HUD and the film list. The film looks come from M-Film's own darkroom code on your PC. On top of that, this project adds:

- a small Android layer that connects M-Film to the Sony camera;
- the X-Pan mode;
- a PC darkroom that reads Sony RAW files.

This project is not made by, or affiliated with, HNGSeries, Sony or Canon. Questions about this Sony port go to this repository's [issues](../../issues), not to M-Film.

---

## What it does

| | |
|---|---|
| **Film shelf** | 68 film stocks on four shelves: colour, slide, black & white and cine. Load a roll of 36 or 24 exposures, or an X-Pan roll of 21 or 13 panoramas (an XPan gets 21 frames from a 36 roll). |
| **X-Pan** | The viewfinder masks Live View to the 65:24 panorama, with frame lines. The camera records the whole sensor; the darkroom crops it to 65:24. |
| **Like film** | The camera's ISO is set to the film's box speed, for example ISO 400 for Portra 400. A frame counter counts down the roll, and a full roll starts the next one with the same film. |
| **Real exposure** | The HUD shows the aperture and shutter speed the camera is set to. P, A, S and M follow the mode dial, and the dials set the aperture and shutter. |
| **Four viewfinders** | Classic SLR, rangefinder, minimal, or clean. Switch between them with **C1**. |
| **Roll logs** | Every roll writes `ROLL_nnn.TXT` next to the photos. It records the film, the format and each frame with its aperture. |
| **PC darkroom** | Develops the rolls from the card with M-Film's darkroom code, at up to full sensor resolution (6024 × 2224 for an a6500 X-Pan frame). It can also make a contact sheet per roll. In English, Dutch, French and German. |

> **Where does the film look come from?** From the darkroom on your PC. The camera itself writes normal Sony RAW files (and JPEGs, if you shoot RAW & JPEG) plus the roll log. The darkroom reads both and develops each roll with its film, in 65:24 for X-Pan rolls. You can develop the same roll again with another film.

## Screenshots

| Film shelf | Loading a roll | Home |
|---|---|---|
| ![Film shelf](docs/screenshots/shelf-portra-xpan.png) | ![Loaded](docs/screenshots/shelf-loaded.png) | ![Home](docs/screenshots/home.png) |
| **Slide film** | **Black & white** | **Cine** |
| ![Slide](docs/screenshots/shelf-slide.png) | ![B&W](docs/screenshots/shelf-bw.png) | ![Cine](docs/screenshots/shelf-cine.png) |
| **HUD: classic, X-Pan** | **HUD: rangefinder, X-Pan** | **HUD: minimal, X-Pan** |
| ![Classic](docs/screenshots/hud-xpan-classic.png) | ![Rangefinder](docs/screenshots/hud-xpan-rangefinder.png) | ![Minimal](docs/screenshots/hud-xpan-minimal.png) |
| **HUD: clean, X-Pan** | **HUD: classic, 35 mm** | **Settings** |
| ![Clean](docs/screenshots/hud-xpan-clean.png) | ![35 mm](docs/screenshots/hud-35mm-classic.png) | ![Settings](docs/screenshots/settings.png) |

These screens were rendered on a PC by the app's own drawing code, the same code that runs on the camera, with a photo as Live View. On the camera they look the same, slightly smaller. To render them again, see [docs/BUILDING.md](docs/BUILDING.md).

## Download

On the [releases page](../../releases/latest):

- **`M-Film-X-Pan-Sony-0.9.apk`**: the camera app.
- **`M-Film-Darkroom-0.9-windows.zip`**: the PC darkroom, for Windows.

Install the app with [pmca-console](https://github.com/ma1co/Sony-PMCA-RE/releases/latest). The **[manual](docs/MANUAL.md)** explains every step: installing, shooting, the buttons, and developing.

## Which cameras?

The app runs on Sony cameras with **PlayMemories Camera Apps**. These are the Sony cameras that could install apps; Sony stopped this in 2018. That is not the whole Alpha line.

| | Cameras |
|---|---|
| ✅ **Tested** | **a6500** (ILCE-6500, firmware 1.04) |
| 🟡 **Should run, not tested yet** | a6300, a6000, a5100, a5000 · a7, a7R, a7S · a7 II, a7R II, a7S II. The app may also start on the RX100 III/IV/V, RX10 II/III, HX90V and QX1. |
| ❌ **Not possible** | a7 III, a7R III, a7R IV, a7 IV and later · a9, a1 · a6100, a6400, a6600, a6700 · a7C, ZV models. These cameras cannot install apps. |

**Untested cameras:** the app is built for the a6500's buttons: two dials, C1 and C2, and a mode dial with P/A/S/M. The a6000, a6300, a5000 and a5100 have fewer dials, and the full-frame bodies have different ones. The app should start on them and the film shelf should work, but some buttons may do nothing or something else. Tried it on another camera? Please tell us in an [issue](../../issues), and attach the app's log `MFILM/LOG.TXT` from the card. It lists every button press, so the buttons can be mapped for your camera.

## Building it yourself

Everything builds in Docker, and nothing needs installing on your computer: see [docs/BUILDING.md](docs/BUILDING.md). M-Film's code, with the X-Pan changes, is in the `mfilm` folder.

## License

**GPL-2.0**, the same as M-Film. See [LICENSE](LICENSE).

## Credits

- **[M-Film](https://github.com/HNGSeries/mfilm-canon-film-simulation) by [HNGSeries](https://github.com/HNGSeries).** It provides the film shelf, Home, the HUD, the 68 films and the darkroom code (GPL-2.0).
- **[OpenMemories-Framework](https://github.com/ma1co/OpenMemories-Framework) and [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) by ma1co.** They make apps on Sony cameras possible: the Sony API stubs and pmca-console.
- **[LibRaw](https://www.libraw.org/)** via **[rawpy](https://github.com/letmaik/rawpy)**, to read Sony RAW files in the darkroom.
- **[Barlow](https://github.com/jpt/barlow)** by Jeremy Tribby, the darkroom's typeface (SIL Open Font License).

## Disclaimer

This app is unofficial. pmca-console installs it through an unofficial route, not through Sony's app store. It has worked fine on an a6500, but you use it **at your own risk**, without any warranty (see the license). Sony, Alpha and PlayMemories are trademarks of Sony Group Corporation. Hasselblad and XPan are trademarks of Victor Hasselblad AB. Canon is a trademark of Canon Inc.
