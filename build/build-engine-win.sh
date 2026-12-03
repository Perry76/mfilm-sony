#!/usr/bin/env bash
# Builds the PC darkroom's engine for Windows: M-Film's darkroom (fos_dev.c, the camera's own
# code) with its PC program devtest, cross-compiled with MinGW-w64, plus the film list and the
# films' colour tables from the 60D build. Run in the mfilm-build container:
#   docker run --rm -v "<this repository>:/proj" mfilm-build:0.2.4 bash /proj/build/build-engine-win.sh
set -euo pipefail
SIM=/proj/mfilm/ml-dev/filmos/sim
CARD=/proj/mfilm/ml-dev/out/fork-60D.111/ML          # first: cd mfilm && bash ml-dev/build_fork.sh 60D.111 (see docs/BUILDING.md)
OUT=/proj/darkroom/engine
mkdir -p "$OUT/DARKROOM"
VERSION=$(tr -d ' \r\n' < /proj/mfilm/VERSION)
cd "$SIM"
x86_64-w64-mingw32-gcc -O2 -std=gnu99 -Wall -Wno-unused-parameter -Wno-format-truncation \
    -include /proj/darkroom/engine-src/win_compat.h \
    -DFOS_DEV_TEST -DMFILM_VERSION="\"$VERSION\"" \
    -o "$OUT/mfilm-engine.exe" \
    devtest.c port_files.c films.c ../fos_dev.c ../fos_print.c ../fos_looks.c ../fos_film.c ../fos_gfx.c ../fos_jpeg.c \
    -static -lm -lpthread
cp "$CARD/data/FOSFILMS.BIN" "$OUT/"
cp "$CARD"/DARKROOM/LOOK*.LUT "$OUT/DARKROOM/"
x86_64-w64-mingw32-strip "$OUT/mfilm-engine.exe"
ls -la "$OUT" | head; echo "tables: $(ls "$OUT/DARKROOM" | wc -l)"
