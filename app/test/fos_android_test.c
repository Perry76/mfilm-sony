/* The Sony port of the film OS (jni/fos_android.c) on a PC: the shelf opened, keys pressed as a
 * script says, the screen saved as PPM along the way, and the actions it asked the app for.
 *   fos_android_test FOSFONT.BIN FOSFILMS.BIN outdir "ms key; ms key; ...; ms shot; ms end"
 * keys: wl wr dl dr left right up down set info menu play */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "fos.h"
#include "fos_gfx.h"
#include "fos_android.h"

static uint32_t frame[FOS_W * FOS_H];
static uint8_t bg[FOS_W * FOS_H * 3];   /* FOS_BG: a 720 x 480 PPM where the screen is clear (LiveView) */
static int have_bg;
static const char *outdir;
static volatile int done;
static int frames;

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

static void on_frame(void) { frames++; }
static void on_action(int a, int x, int y) { printf("[%6d] action %d (%d, %d)%s\n", fos_port_ms() % 1000000, a, x, y, a == FA_LOAD ? "  <- load roll" : ""); fflush(stdout); }
static void on_log(const char *m) { printf("log: %s\n", m); }

static void *run(void *arg)
{
    (void) arg;
    mf_run(getenv("FOS_OPEN") ? atoi(getenv("FOS_OPEN")) : FOS_OPEN_SHELF);
    done = 1;
    printf("film OS left\n");
    return 0;
}

static void shot(const char *name)
{
    mf_copy_frame(frame);
    char path[512];
    snprintf(path, sizeof(path), "%s/%s.ppm", outdir, name);
    FILE *f = fopen(path, "wb");
    fprintf(f, "P6\n%d %d\n255\n", FOS_W, FOS_H);
    for (int i = 0; i < FOS_W * FOS_H; i++)
    {
        uint32_t c = frame[i];
        uint8_t px[3] = { (uint8_t) (c >> 16), (uint8_t) (c >> 8), (uint8_t) c };
        if (!(c >> 24))                     /* clear: LiveView shows (FOS_BG), or green */
        {
            if (have_bg) memcpy(px, bg + i * 3, 3);
            else { px[0] = 40; px[1] = 90; px[2] = 60; }
        }
        fwrite(px, 1, 3, f);
    }
    fclose(f);
}

static int key_of(const char *s)
{
    static const struct { const char *n; int k; } names[] = {
        { "left", FK_LEFT }, { "right", FK_RIGHT }, { "up", FK_UP }, { "down", FK_DOWN },
        { "wl", FK_WHEEL_L }, { "wr", FK_WHEEL_R }, { "dl", FK_DIAL_L }, { "dr", FK_DIAL_R },
        { "set", FK_SET }, { "menu", FK_MENU }, { "info", FK_INFO }, { "play", FK_PLAY },
    };
    for (unsigned i = 0; i < sizeof(names) / sizeof(names[0]); i++)
        if (!strcmp(s, names[i].n)) return names[i].k;
    return FK_NONE;
}

int main(int argc, char **argv)
{
    if (argc < 5) return 2;
    outdir = argv[3];
    int n;
    uint8_t *fonts = slurp(argv[1], &n);
    fos_gfx_init();
    if (!fos_fonts_load(fonts, n)) { fprintf(stderr, "fonts not usable\n"); return 1; }
    uint8_t *films = slurp(argv[2], &n);
    fos_films_load(films, n);
    printf("%d films\n", fos_nfilms);
    mf_hooks.frame = on_frame;
    mf_hooks.action = on_action;
    mf_hooks.log = on_log;
    mf_set_card(getenv("FOS_CARD") ? getenv("FOS_CARD") : "/tmp/card");
    mf_set_battery(76);
    /* FOS_ROLL="film_key number exposures shot xpan loaded-at": a roll in the camera */
    char key[32] = "", when[32] = "2026-12-01 12:00";
    int number = 3, exposures = 21, shot_n = 0, xpan = 1, film = 0;
    if (getenv("FOS_ROLL"))
    {
        char day[16] = "", clock[16] = "";
        sscanf(getenv("FOS_ROLL"), "%31s %d %d %d %d %15s %15s", key, &number, &exposures, &shot_n, &xpan, day, clock);
        if (day[0]) snprintf(when, sizeof(when), "%s %s", day, clock);
        for (int i = 0; i < fos_nfilms; i++)
            if (!strcmp(fos_films[i].key, key)) film = i;
        mf_set_roll(1, number, film, exposures, shot_n, xpan ? FOS_FMT_XPAN : FOS_FMT_135, when);
    }
    else
        mf_set_roll(0, 3, 0, 21, 0, FOS_FMT_XPAN, "");
    if (getenv("FOS_BG"))
    {
        FILE *f = fopen(getenv("FOS_BG"), "rb");
        int w = 0, h = 0, m = 0;
        if (f && fscanf(f, "P6 %d %d %d", &w, &h, &m) == 3 && w == FOS_W && h == FOS_H && fgetc(f) != EOF)
            have_bg = fread(bg, 1, sizeof(bg), f) == sizeof(bg);
        if (f) fclose(f);
        if (!have_bg) fprintf(stderr, "FOS_BG: not a %d x %d PPM\n", FOS_W, FOS_H);
    }

    pthread_t t;
    pthread_create(&t, 0, run, 0);
    int t0 = fos_port_ms();
    char *script = strdup(argv[4]);
    for (char *step = strtok(script, ";"); step; step = strtok(0, ";"))
    {
        int ms;
        char what[32];
        if (sscanf(step, " %d %31s", &ms, what) != 2) continue;
        while (fos_port_ms() - t0 < ms && !done) usleep(5000);
        if (!strcmp(what, "end")) break;
        if (!strncmp(what, "shot:", 5)) { shot(what + 5); continue; }
        int k = key_of(what);
        if (k != FK_NONE)
        {
            mf_key(k);
            if (k >= FK_LEFT && k <= FK_DOWN) { usleep(110000); mf_key(k | FK_RELEASE); }
        }
    }
    mf_abort();
    pthread_join(t, 0);
    printf("%d frames presented\n", frames);
    return 0;
}
