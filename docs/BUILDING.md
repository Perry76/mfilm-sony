# Building M-Film X-Pan for Sony

Everything builds in Docker, so you need nothing else on your computer. The commands below are for a shell at the top of this repository. On Windows, use Git Bash and replace `"$PWD"` with the full path.

```
git clone https://github.com/Perry76/mfilm-sony.git
cd mfilm-sony
```

`mfilm/` holds the source of [HNGSeries' M-Film](https://github.com/HNGSeries/mfilm-canon-film-simulation) 0.2.4 with the X-Pan changes:

- X-Pan rolls on the shelf;
- the panorama mask in the HUD;
- the 65:24 crop in the darkroom;
- the PC-only full-size and MFRAW paths of the PC darkroom.

The Sony app uses M-Film's sources from there as they are. M-Film's own README, licence and credits are in that folder too.

## The camera app

```
docker build -t sony-app-build:1 build/sony
docker run --rm -v "$PWD:/work" -v "$PWD/.keys:/keys" sony-app-build:1 \
    bash /work/build/sony/build-apk.sh /work/app /work/M-Film-X-Pan-Sony.apk
```

- **The image** contains Android 2.3.3 (API 10), build-tools 25.0.3, NDK r12b (GCC 4.9) and [OpenMemories-Framework](https://github.com/ma1co/OpenMemories-Framework). Its Sony API stubs are assembled with Jasmin. The build uses no Gradle.
- **`build-apk.sh`:** `aapt` → `javac` (Java 6) → `dx` → `ndk-build` (`libmfilm.so`, armeabi) → `zipalign` → `apksigner` (v1 signature, the only one Android 2.3 reads).
- **The signing key** goes in `/keys/debug.keystore`. It is made on the first build and **reused after that**. A camera only accepts an update signed with the same key as the installed app, so keep `.keys/` safe and private. To install your own build over a release, remove the released app from the camera first.

### What is in the app

| Part | Files |
|---|---|
| The app (Java) | `app/src/com/github/mfilm/xpan/`: Live View, keys and exposure (`XpanActivity`), the roll and its log (`Roll`), the film OS thread (`FilmOs`), the HUD overlay (`Hud`, `ScreenView`) |
| The bridge to M-Film (C) | `app/jni/mfilm_jni.c`: JNI for the HUD and the film list |
| M-Film's port for Sony | `app/jni/fos_android.c`: M-Film's `fos_port_*` layer for Android (keys, frames, settings file, clock, battery) |
| M-Film itself | `mfilm/ml-dev/filmos/`: `fos_ui`, `fos_shelf`, `fos_pages`, `fos_hud`, `fos_gfx`, `fos_film`, … (listed in `app/jni/Android.mk`) |
| Fonts and films | `app/assets/FOSFONT.BIN`, `FOSFILMS.BIN`, built from M-Film |

## Screenshots

`build/sony/appshots.sh` runs the app's film OS (`fos_android.c` with M-Film's UI code) and the HUD (as `Hud.draw` draws it) on a PC. It presses keys from a script and saves the screens as PNG:

```
docker build -t mfilm-build:0.2.4 build
docker run --rm -v "$PWD:/proj" mfilm-build:0.2.4 bash /proj/build/sony/appshots.sh /proj/<bg dir> /proj/<out dir>
```

`<bg dir>` holds two 720 × 480 PPM pictures that serve as Live View: `facade.ppm` (an X-Pan scene) and `hall.ppm`.

## The PC darkroom's engine

`darkroom/engine/mfilm-engine.exe` is M-Film's darkroom (`fos_dev.c`) with its PC program `devtest`, cross-compiled for Windows with MinGW-w64. The film tables come from an M-Film camera build:

```
docker run --rm -v "$PWD:/proj" -w /proj/mfilm mfilm-build:0.2.4 bash ml-dev/build_fork.sh 60D.111
docker run --rm -v "$PWD:/proj" mfilm-build:0.2.4 bash /proj/build/build-engine-win.sh
```

The darkroom itself (`darkroom/app/`) is plain Python. `server.py` serves the page, `rolls.py` reads the roll logs, `rawfiles.py` reads RAW files through rawpy/LibRaw, and `contact.py` makes the contact sheets.
