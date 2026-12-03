# M-Film Darkroom (PC, Windows)

The darkroom develops the rolls from your M-Film card on your PC, up to the sensor's full resolution. It works for Sony rolls shot with M-Film X-Pan for Sony, and for Canon cards with M-Film. It uses M-Film's own darkroom code (`fos_dev.c`) with its 68 film stocks.

**Step-by-step instructions are in the [manual, section 11](../docs/MANUAL.md#11-developing-on-your-pc).**

## In short

1. Install Python 3 from python.org and tick "Add python.exe to PATH". Then run:
   ```
   py -m pip install pillow rawpy
   ```
2. Double-click **`Start-Darkroom.bat`**. Your browser opens the darkroom at `http://127.0.0.1:8765/`. It only works on your own computer, and nothing goes to the internet. To stop, close the black window.
3. Read the card, select rolls, choose the film, aspect ratio and size, and click **Develop**. The prints go to `Pictures\M-Film Darkroom`.

The page speaks **English, Dutch, French and German**. It follows your browser's language; the menu at the top right changes it.

## Sizes

| Size | 3:2 | X-Pan 65:24 |
|---|---|---|
| Small | 720 × 480 | 720 × 266 |
| Medium | 1728 × 1152 | 1728 × 638 |
| Large | 2592 × 1728 | 2592 × 957 |
| Full, Sony a6500 | 6024 × 4024 | 6024 × 2224 |

## Other cameras

The darkroom also reads RAW files that do not belong to an M-Film roll, from any camera LibRaw supports: Sony `.ARW`, Canon `.CR2`, Nikon `.NEF`, Fujifilm `.RAF`, DNG and others. These are grouped by folder, day and camera, below the rolls. Choose a film to develop them.

## How it works

- `engine\mfilm-engine.exe` is M-Film's darkroom code with its PC program `devtest`, built for Windows. For the full-size prints, a PC-only extension keeps the whole sensor mosaic and demosaics it (Malvar-He-Cutler). After that, the picture goes through M-Film's film chain: exposure, halation, vignetting, the film's colour table and grain.
- RAW files that M-Film's engine does not read directly, such as Sony ARW, are read with LibRaw (rawpy). They go to the engine as an `.MFR` file holding the raw mosaic, with the camera's own black and white levels, white balance and colour matrix.
- The engine exposes each frame like a film scanner, to a fixed average brightness. A mostly dark frame will come out brighter than it looked on the camera.

Your RAW files on the card are never changed.
