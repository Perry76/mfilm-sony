/* The Sony app's viewfinder HUD on a PC, drawn as Hud.draw (jni/mfilm_jni.c) draws it on the camera:
 * the same fields, palette and f-stop rounding, over a picture as LiveView.
 *   hud_shot FOSFONT.BIN liveview.ppm out.ppm style xpan frame exposures "film" fnumber100 widest100 shutter
 * liveview.ppm: 720 x 480 binary PPM; style 0..3 (classic, minimal, rangefinder, clean) */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "fos.h"
#include "fos_gfx.h"

#define W 720
#define H 480
static uint8_t screen[W * H];
static uint8_t lv[W * H * 3];

/* as fos_android.c: the only port the HUD and the film list ask for */
void *fos_port_alloc(int size) { return malloc((size_t) size); }
void fos_port_free(void *p) { free(p); }

static const struct fos_hud_palette *palette(void)
{
    static struct fos_hud_palette p = { 0, 2, 1, 8, 12, { 0 } };
    for (int i = 0; i <= 100; i++) p.gray[i] = (uint8_t) (38 + i * 41 / 100);
    return &p;
}

/* as mfilm_jni.c: index -> ARGB, 0 clear */
static uint32_t argb(int k)
{
    if (k == 0) return 0;
    if (k == 1) return 0xFFFFFFFFu;
    if (k == 2) return 0xFF000000u;
    if (k == 8) return 0xFFF01E1Eu;
    if (k == 12) return 0xFF780C0Cu;
    if (k >= 38 && k <= 79) { unsigned g = (unsigned) (k - 38) * 255 / 41; return 0xFF000000u | g << 16 | g << 8 | g; }
    return 0;
}

static int fstop_index(int f100)
{
    int best = 0;
    if (f100 <= 0) return 0;
    for (int i = 1; i < fos_nfstops; i++)
        if (abs(fos_fstops[i] - f100) < abs(fos_fstops[best] - f100)) best = i;
    return best;
}

static uint8_t *slurp(const char *path, int *n)
{
    FILE *f = fopen(path, "rb");
    if (!f) { perror(path); exit(1); }
    fseek(f, 0, SEEK_END); *n = (int) ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *b = malloc((size_t) *n);
    if (fread(b, 1, (size_t) *n, f) != (size_t) *n) exit(1);
    fclose(f);
    return b;
}

int main(int argc, char **argv)
{
    if (argc < 12) { fprintf(stderr, "usage: see the top of hud_shot.c\n"); return 2; }
    int n;
    uint8_t *fonts = slurp(argv[1], &n);
    fos_gfx_init();
    if (!fos_fonts_load(fonts, n)) { fprintf(stderr, "fonts not usable\n"); return 1; }

    FILE *f = fopen(argv[2], "rb");
    int w = 0, h = 0, m = 0;
    if (!f || fscanf(f, "P6 %d %d %d", &w, &h, &m) != 3 || w != W || h != H || fgetc(f) == EOF
        || fread(lv, 1, sizeof(lv), f) != sizeof(lv)) { fprintf(stderr, "%s: not a 720 x 480 PPM\n", argv[2]); return 1; }
    fclose(f);

    struct fos_hud hd;
    memset(&hd, 0, sizeof(hd));
    hd.lit = 1;
    hd.style = atoi(argv[4]);
    hd.format = atoi(argv[5]) ? FOS_FMT_XPAN : FOS_FMT_135;
    hd.frame = atoi(argv[6]);
    hd.exposures = atoi(argv[7]);
    hd.film = argv[8];
    hd.fstop = fstop_index(atoi(argv[9]));
    hd.widest = atoi(argv[10]) > 0 ? fstop_index(atoi(argv[10])) : 0;
    if (hd.widest > hd.fstop) hd.widest = hd.fstop;
    hd.focus_screen = 1;
    hd.batt = -1;
    strncpy(hd.shutter, argv[11], sizeof(hd.shutter) - 1);

    memset(screen, palette()->clear, sizeof(screen));
    fos_hud_draw(screen, W, &hd, palette());

    f = fopen(argv[3], "wb");
    fprintf(f, "P6\n%d %d\n255\n", W, H);
    for (int i = 0; i < W * H; i++)
    {
        uint32_t c = argb(screen[i]);
        uint8_t px[3] = { (uint8_t) (c >> 16), (uint8_t) (c >> 8), (uint8_t) c };
        if (!(c >> 24)) memcpy(px, lv + i * 3, 3);
        fwrite(px, 1, 3, f);
    }
    fclose(f);
    return 0;
}
