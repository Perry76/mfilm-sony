# M-Film X-Pan for Sony: manual

This manual covers installing the app, shooting with it and developing your rolls. It is written for the **a6500**. On other cameras the steps are the same, but some buttons may differ (see [Which cameras?](../README.md#which-cameras)).

**Contents**

1. [What you need](#1-what-you-need)
2. [Set up the camera](#2-set-up-the-camera)
3. [Install the app](#3-install-the-app)
4. [Start the app and load a roll](#4-start-the-app-and-load-a-roll)
5. [Shooting](#5-shooting)
6. [Buttons](#6-buttons)
7. [The viewfinder HUD](#7-the-viewfinder-hud)
8. [Home and Settings](#8-home-and-settings)
9. [Changing and finishing a roll](#9-changing-and-finishing-a-roll)
10. [What the app writes on the card](#10-what-the-app-writes-on-the-card)
11. [Developing on your PC](#11-developing-on-your-pc)
12. [Updating and removing the app](#12-updating-and-removing-the-app)
13. [Troubleshooting](#13-troubleshooting)
14. [Limitations](#14-limitations)

---

## 1. What you need

- A Sony camera with PlayMemories Camera Apps. The a6500 is tested; see the [camera list](../README.md#which-cameras).
- A **USB cable that carries data**. Some cables only charge.
- A computer with **Windows** or **macOS** to install the app. Developing needs **Windows** for now.
- From the [releases page](../../../releases/latest):
  - `M-Film-X-Pan-Sony-0.9.apk`, the camera app;
  - `M-Film-Darkroom-0.9-windows.zip`, the darkroom.
- **pmca-console**, the tool that installs apps on Sony cameras: download it from [Sony-PMCA-RE releases](https://github.com/ma1co/Sony-PMCA-RE/releases/latest). On Windows take `pmca-console-…-win.exe`; on macOS take the `osx` version.
- To develop: **Python 3** for Windows from [python.org](https://www.python.org/downloads/).

## 2. Set up the camera

Do this once, in the camera's **MENU**:

| Setting | Where (a6500) | Set to | Why |
|---|---|---|---|
| **USB Connection** | Setup (toolbox) → USB Connection | **Mass Storage** | pmca-console needs it to find the camera. |
| **Quality / File Format** | Camera Settings 1 → Quality | **RAW** or **RAW & JPEG** | The darkroom develops RAW files. JPEG-only frames are logged but cannot be developed. |
| **Date/Time** | Setup → Date/Time Setup | the correct date and time | The roll logs and the prints use it. |

## 3. Install the app

1. Charge the battery. Insert a memory card.
2. Put `M-Film-X-Pan-Sony-0.9.apk` and pmca-console in **the same folder**, for example `Downloads`.
3. Connect the camera to the computer with the USB cable and switch the camera on. It shows a USB connection screen.
4. Close any app that grabs cameras or cards, such as Photos, Lightroom, Dropbox or Google Drive.
5. Open a command window in that folder.
   - **Windows:** open the folder in File Explorer, type `cmd` in the address bar and press Enter.
   - **macOS:** open Terminal and type `cd ~/Downloads`.
6. Type the install command. Replace the program name with the name of the file you downloaded.

   **Windows:**
   ```
   pmca-console-v0.18-win.exe install -f M-Film-X-Pan-Sony-0.9.apk
   ```
   **macOS:**
   ```
   chmod +x pmca-console-v0.18-osx
   ./pmca-console-v0.18-osx install -f M-Film-X-Pan-Sony-0.9.apk
   ```
7. The camera switches to an install screen. pmca-console shows the upload and install progress and ends with **`Task completed successfully`**. This takes about a minute.
8. Disconnect the cable.

On macOS, Sony's camera driver may be needed for Mass Storage mode, and macOS may block the program the first time. Open it once with right-click → Open. See the [Sony-PMCA-RE readme](https://github.com/ma1co/Sony-PMCA-RE) for details.

> **Test the connection first?** Run `pmca-console-v0.18-win.exe install` without `-f …`. It finds the camera, switches it to install mode and installs nothing.

## 4. Start the app and load a roll

1. On the camera: **MENU → Application** (the suitcase icon) **→ Application List → M-Film X-Pan**.
2. The first time, the **film shelf** opens.

   ![Film shelf](screenshots/shelf-portra-xpan.png)

3. **Choose a film:** turn the **control wheel** or press **◀ ▶**.
4. **Change shelf:** turn the **control dial** or press **▲ ▼**. There are four shelves: Colour, Slide, B&W and Cine.
5. **Choose the roll:** press **Fn** to cycle through:
   - **21 XPAN**: 21 panoramas, an XPan's count on a 36 roll;
   - **13 XPAN**: 13 panoramas, an XPan's count on a 24 roll;
   - **36** and **24**: normal 3:2 frames.

   ![Exposures](screenshots/shelf-exposures.png)

6. Press the **centre button** to load the roll.

   ![Loaded](screenshots/shelf-loaded.png)

7. The app returns to Live View with the HUD, ready to shoot. The camera's **ISO is now the film's box speed**, for example ISO 400 for Portra 400.

## 5. Shooting

- **Half-press** the shutter to focus. **Press fully** to take a frame. The frame counter in the HUD counts up: `5/21` means the next frame is number 5 of 21.
- **The mode dial works:** P, A, S and M set the camera's exposure mode, and the HUD shows the aperture and shutter speed the camera uses.
  - **M:** the **control dial** (top) sets the shutter speed and the **control wheel** sets the aperture.
  - **A:** both set the aperture.
  - **S:** both set the shutter speed.
  - **P:** the camera chooses both.
- **ISO is fixed** to the film's speed, as on a film camera. To shoot at another speed, load a different film. For example, to shoot at ISO 3200 load T-MAX P3200.
- **X-Pan:** only the bright band between the black bars ends up in the panorama. The camera still records the whole 3:2 frame. The darkroom crops it to 65:24, and you can also develop it as 3:2 later.
- **End of the roll:** when the roll is full, the next frame starts a new roll with the same film and the same roll size.

![The HUD with an X-Pan roll](screenshots/hud-xpan-classic.png)

## 6. Buttons

**While shooting (Live View with the HUD):**

| Button | Does |
|---|---|
| Shutter, half-press | Focus |
| Shutter, full press | Take a frame |
| Mode dial | P / A / S / M |
| Control dial (top) | M: shutter speed · A: aperture · S: shutter speed |
| Control wheel (back) | M: aperture · A: aperture · S: shutter speed |
| **C1** | Next viewfinder style. The app remembers the choice. |
| **C2** | Open the film shelf |
| **MENU** | Open M-Film's Home |
| **Trash** | Leave the app. The roll stays in the camera. |

**In the film shelf, Home and the settings:**

| Button | Does |
|---|---|
| Control wheel, ◀ ▶ | Choose (film, item, value) |
| Control dial, ▲ ▼ | Change shelf, or move up and down |
| Centre button | **SET**: load, open, toggle |
| **Fn** | **INFO**: roll size on the shelf; Settings from Home |
| **MENU** | Back |
| Shutter, half-press | Back to shooting straight away |
| Trash | Back to shooting |

The hints at the bottom of each screen use M-Film's Canon names: **SET** is the centre button and **INFO** is **Fn**.

## 7. The viewfinder HUD

Press **C1** to cycle through the four viewfinders:

| Classic | Rangefinder |
|---|---|
| ![Classic](screenshots/hud-xpan-classic.png) | ![Rangefinder](screenshots/hud-xpan-rangefinder.png) |
| An SLR's: aperture scale on the right, red LED readout below. | Bright frame lines, with the readout in one line below. |
| **Minimal** | **Clean** |
| ![Minimal](screenshots/hud-xpan-minimal.png) | ![Clean](screenshots/hud-xpan-clean.png) |
| A small readout in the corner. | Nothing but the frame and, after each shot, the count. |

Each readout shows the shutter speed (`250` means 1/250 s), the aperture, the frame count and the film. On an X-Pan roll, Live View is masked to 65:24 and labelled **X-PAN 65:24**.

## 8. Home and Settings

Press **MENU** while shooting to open Home:

![Home](screenshots/home.png)

- **The roll:** the film, the format and how many frames are left. Open it to see the roll and to finish it.
- **Change film:** finishes the roll in the camera first, then opens the shelf.
- **Darkroom:** M-Film for Canon develops in the camera. The Sony version develops on your PC instead (see [section 11](#11-developing-on-your-pc)).
- **Settings** (or **Fn**):

![Settings](screenshots/settings.png)

| Setting | On Sony |
|---|---|
| **Viewfinder** | The HUD style, the same as **C1**. |
| Print size, Date stamp | No effect on Sony: choose these in the PC darkroom. |
| Film mode, Manual lens, Advanced | These come from M-Film for Canon, and most of them have no effect on Sony yet. |

The app keeps its settings on the memory card, in `MFILM/SETTINGS.TXT`.

## 9. Changing and finishing a roll

- **A full roll** starts the next roll with the same film when you shoot the next frame.
- **To change film mid-roll**, use Home → **Change film** or press **C2** and load another roll. The roll in the camera is finished ("rewound") at the frame it reached, and its log says so.
- **To finish a roll**, open Home → the roll → **SET**. You get a choice:

  ![Finish roll](screenshots/finish-roll.png)

  "Develop now" finishes the roll; develop it on your PC afterwards. "New roll" finishes it and opens the shelf.
- **Leaving the app** (trash button) or switching the camera off keeps the roll. When you start the app again, you carry on where you were.

## 10. What the app writes on the card

| File | What |
|---|---|
| `DCIM/100MSDCF/_DSC1234.ARW` (and `.JPG`) | Your photos, as the camera always writes them. |
| `DCIM/100MSDCF/ROLL_012.TXT` | The roll log: film, roll size, X-Pan or not, and every frame with its file, time and aperture. |
| `MFILM/SETTINGS.TXT` | The app's settings. |
| `MFILM/LOG.TXT` | What the app did, including every button press. Attach it when you report a problem. |

A roll log looks like this:

```
# ML film mode roll log (M-Film for Sony)
roll = 008
film = velvia100
exposures = 21
format = xpan
loaded = 2026-12-01 12:00:27

1  _DSC1448.ARW  2026-12-01 12:00:38  f/8
2  _DSC1449.ARW  2026-12-01 12:00:42  f/4
```

**Keep the `ROLL_*.TXT` files next to the photos** until you have developed the rolls. If you copy the card to your computer, copy the whole `DCIM` folder.

## 11. Developing on your PC

The darkroom runs on your PC as a page in your browser. Nothing is uploaded: the page only works on your own computer.

**Once:**

1. Install **Python 3** from [python.org](https://www.python.org/downloads/). During setup, tick **"Add python.exe to PATH"**.
2. Open a command window and type:
   ```
   py -m pip install pillow rawpy
   ```
3. Unzip `M-Film-Darkroom-0.9-windows.zip`, for example into `Documents\M-Film Darkroom`.

**Each time:**

1. Put the memory card in the card reader, or copy the card's `DCIM` folder to your PC.
2. Double-click **`Start-Darkroom.bat`**. A black window opens (that is the darkroom; close it to stop), and your browser shows the darkroom. It speaks English, Dutch, French or German: it follows your browser's language, and the menu at the top right changes it.
3. The card is found automatically. Otherwise type the folder that holds `DCIM` and click **Read card**.
4. The **M-Film rolls are at the top**, each as a strip of negatives with its film. Below them are any photos shot without the app, grouped by day.
5. Click a roll to select it; you can select several. Then choose in the panel:
   - **Film:** *As shot* develops each roll with its own film. Or pick any of the 68 films.
   - **Aspect ratio:** *As the roll* gives X-Pan rolls 65:24 and the others 3:2. *X-Pan 65:24* or *3:2* forces one for all.
   - **Size:** *Small* 720, *Medium* 1728, *Large* 2592 or *Full* (the whole sensor).
   - **Contact sheet per roll:** makes a contact sheet per roll.
   - **Date stamp in the corner:** adds a date stamp.
6. Click **Develop**. The prints go to `Pictures\M-Film Darkroom`, one folder per roll, for example `ROLL_008 Velvia100 XPAN`. Your RAW files are never changed.

An a6500 X-Pan print at full size is 6024 × 2224 pixels.

## 12. Updating and removing the app

- **Update:** install the new `.apk` the same way as in [section 3](#3-install-the-app). Your roll and settings stay.
- **Remove:** delete the app in the camera's **MENU → Application** section, through the Application List's app management. Removing the app does not touch your photos or roll logs.

## 13. Troubleshooting

| Problem | Try |
|---|---|
| pmca-console does not find the camera | Set **USB Connection** to **Mass Storage**. Try another cable (it must carry data) and another USB port. Close photo and sync apps. Make sure the camera is switched on. |
| pmca-console shows an error but the app is in the Application List | The install worked; the error came at the end. Start the app. |
| The HUD shows `f/?` or no aperture | The lens has no electronic contacts, for example an adapted manual lens. The camera cannot tell the app the aperture. The photos are fine. |
| Photos look darker or brighter than expected | ISO is fixed to the film's speed. In P, A or S the camera adjusts the shutter or aperture. In M you set both yourself, as with film. |
| The darkroom shows no rolls | Choose the card itself, or the folder that holds `DCIM`. Check that the `ROLL_*.TXT` files are still next to the photos. |
| A frame shows as grey or "no RAW" in the darkroom | It was shot as JPEG only. Set the camera to RAW or RAW & JPEG. |
| `Start-Darkroom.bat` closes at once, or says Python is missing | Install Python 3 with "Add to PATH", then run `py -m pip install pillow rawpy`. |
| A button does nothing (not an a6500) | Send `MFILM/LOG.TXT` in an [issue](../../../issues). It shows the codes your camera's buttons send. |

## 14. Limitations

- Developing happens on the PC only, and the darkroom is Windows only for now.
- There is no exposure compensation and no program shift yet.
- ISO always follows the film, so there is no Auto ISO.
- Only the a6500 is tested.
