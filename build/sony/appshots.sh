#!/usr/bin/env bash
# Screenshots of M-Film for Sony (the X-Pan app) as its screen shows them, 720 x 480: the film OS
# (jni/fos_android.c with M-Film's own UI code) driven by key scripts, and the viewfinder HUD as
# Hud.draw draws it, over pictures as LiveView. Run in the mfilm-build container:
#   docker run --rm -v "<this repository>:/proj" mfilm-build:0.2.4 bash /proj/build/sony/appshots.sh <bg dir> <out dir>
# <bg dir> holds 720 x 480 PPMs: facade.ppm (an X-Pan scene) and hall.ppm.
set -euo pipefail
BG="$1"; OUT="$2"
APP=/proj/app
FOS=/proj/mfilm/ml-dev/filmos
mkdir -p "$OUT" /tmp/shots
mkdir -p /tmp/card

FONTS=$APP/assets/FOSFONT.BIN
FILMS=$APP/assets/FOSFILMS.BIN
CF="-O2 -std=gnu99 -w -I$FOS -I$APP/jni -DMFILM_VERSION=\"0.2.4-sony\""
UI="$FOS/fos_hud.c $FOS/fos_gfx.c $FOS/fos_film.c $FOS/fos_ui.c $FOS/fos_shelf.c $FOS/fos_pages.c $FOS/fos_print.c $FOS/fos_nodark.c"
gcc $CF -o /tmp/shots/os "$APP/test/fos_android_test.c" "$APP/jni/fos_android.c" $UI -lpthread -lm
gcc $CF -o /tmp/shots/hud "$APP/test/hud_shot.c" $FOS/fos_hud.c $FOS/fos_gfx.c $FOS/fos_film.c -lm

png() { python3 -c "from PIL import Image; Image.open('$1').save('$2')"; rm -f "$1"; }

# the film OS: os <name> <script>, with FOS_OPEN / FOS_ROLL / FOS_BG from the caller
os() {
    rm -rf /tmp/card && mkdir -p /tmp/card
    /tmp/shots/os "$FONTS" "$FILMS" /tmp/shots "$2" > "/tmp/shots/$1.log" 2>&1 || true
    for p in /tmp/shots/*.ppm; do [ -e "$p" ] && png "$p" "$OUT/$1-$(basename "${p%.ppm}").png"; done
}

# the film shelf: an empty camera, X-Pan rolls offered
os shelf  "1500 shot:1-portra-xpan; 1700 wr; 2700 dr; 3600 shot:3-slide; 3800 dr; 4700 shot:4-bw; 4900 dr; 5800 shot:5-cine; 6000 dl; 6100 dl; 6200 dl; 7000 shot:2-ektar-xpan21; 7200 info; 7800 shot:6-exposures; 8000 info; 8600 shot:7-ektar-36; 8800 info; 9400 info; 9500 info; 10200 set; 10700 shot:8-loading; 11400 shot:9-loaded; 12000 end"

# Home with a roll in the camera, and its pages
FOS_OPEN=1 FOS_ROLL="portra400 12 21 5 1 2026-12-01 12:00" FOS_BG="$BG/facade.ppm" \
    os home "1500 shot:1-home; 1700 down; 2400 shot:2-change-film; 2600 down; 3300 shot:3-darkroom; 3500 down; 4200 shot:4-settings-chosen; 4400 set; 5300 shot:5-settings; 5500 menu; 6000 up; 6100 up; 6200 up; 6900 set; 7800 shot:6-roll; 8000 set; 8900 shot:7-finish-roll; 9100 end"

# the viewfinder HUD over LiveView: every style on an X-Pan roll, and the classic one on 35 mm
for st in 0:classic 1:minimal 2:rangefinder 3:clean; do
    /tmp/shots/hud "$FONTS" "$BG/facade.ppm" /tmp/shots/h.ppm "${st%%:*}" 1 5 21 "Portra 400" 800 350 250
    png /tmp/shots/h.ppm "$OUT/hud-xpan-${st##*:}.png"
done
/tmp/shots/hud "$FONTS" "$BG/hall.ppm" /tmp/shots/h.ppm 0 0 12 36 "Portra 800" 400 350 60
png /tmp/shots/h.ppm "$OUT/hud-35mm-classic.png"
ls "$OUT"
