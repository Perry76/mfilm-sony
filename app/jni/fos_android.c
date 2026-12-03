/* fos_android: M-Film's film OS on a Sony camera's Android (2.3) — the port layer the film OS
 * asks the camera for (fos.h's fos_port_*), as sim/sim.c gives it on a PC. Nothing here knows
 * Java: mfilm_jni.c joins it to the app. That keeps it testable on a PC (fos_android_test.c).
 *
 * The film OS runs in a thread of its own (mf_run, which blocks until it leaves); keys come from
 * the app (mf_key), each frame goes out as ARGB (mf_copy_frame) when mf_hooks.frame says it's
 * there, and loading a roll reaches the app through mf_hooks.action. */

#include <pthread.h>
#include <time.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dirent.h>
#include <sys/stat.h>
#include "fos.h"
#include "fos_ui.h"
#include "fos_dev.h"
#include "fos_android.h"

struct mf_hooks mf_hooks;

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static uint8_t screen[FOS_W * FOS_H];
static uint32_t pal[256];
static int dirty;

#define NKEYS 64
static int keys[NKEYS], khead, ktail;
static volatile int abort_flag;

static char card[256] = "/mnt/sdcard/";
static int battery = -1;
static struct fos_roll roll;
static int settings[FS_COUNT] = {
    [FS_HUD] = 1, [FS_LEDS] = 1, [FS_FOCUS] = 1, [FS_WIND] = 0,
    [FS_APKEYS] = 2, [FS_LENS_WIDE] = 6, [FS_FSTOP] = 10,
    [FS_STARTUP] = 0, [FS_PLAYLOCK] = 0, [FS_BOOTANIM] = 0, [FS_DEBUG] = 0, [FS_MODE] = 0,
    [FS_FILM] = 0, [FS_EXP] = 3, [FS_SCR_STD] = 1, [FS_SCR_FLIP] = -1, [FS_EXPSIM] = -1,
    [FS_HUD_STYLE] = 2, [FS_HUD_BATT] = 1, [FS_SIZE] = FOS_SIZE_S, [FS_STAMP] = 0, [FS_RECENT] = 0,
    [FS_FADE] = 1, [FS_CANON_OFF] = -1,
};

/* ---------------------------------------------------------------- the app's side */

/* the settings between runs of the app, as the Canon keeps them in ML's config: MFILM/SETTINGS.TXT
 * on the card, a line "setting value" each (FS_* numbers of this build); what it lacks stays at
 * its default */
static void settings_path(char *buf, int size) { snprintf(buf, size, "%sMFILM/SETTINGS.TXT", card); }

static void load_settings(void)
{
    char path[300], line[64];
    settings_path(path, sizeof(path));
    FILE *f = fopen(path, "r");
    if (!f) return;
    int n = 0;
    while (fgets(line, sizeof(line), f))
    {
        int s, v;
        if (line[0] == '#' || sscanf(line, "%d %d", &s, &v) != 2 || s < 0 || s >= FS_COUNT) continue;
        settings[s] = v;
        n++;
    }
    fclose(f);
    if (mf_hooks.log) { snprintf(line, sizeof(line), "settings: %d read", n); mf_hooks.log(line); }
}

void mf_save_settings(void)
{
    char path[300], dir[300];
    snprintf(dir, sizeof(dir), "%sMFILM", card);
    mkdir(dir, 0777);
    settings_path(path, sizeof(path));
    FILE *f = fopen(path, "w");
    if (!f) return;
    fprintf(f, "# M-Film for Sony %s: its settings, kept between runs (setting value)\n", MFILM_VERSION);
    for (int s = 0; s < FS_COUNT; s++) fprintf(f, "%d %d\n", s, settings[s]);
    fclose(f);
}

void mf_set_card(const char *root)
{
    snprintf(card, sizeof(card), "%s%s", root, root[0] && root[strlen(root) - 1] == '/' ? "" : "/");
    load_settings();
}

void mf_set_battery(int pct) { battery = pct; }

void mf_set_roll(int loaded, int number, int film, int exposures, int shot, int format, const char *loaded_at)
{
    pthread_mutex_lock(&lock);
    memset(&roll, 0, sizeof(roll));
    roll.loaded = loaded;
    roll.number = number;
    roll.film = film;
    roll.exposures = exposures;
    roll.shot = shot;
    roll.format = format;
    snprintf(roll.loaded_at, sizeof(roll.loaded_at), "%s", loaded_at ? loaded_at : "");
    pthread_mutex_unlock(&lock);
}

int mf_get(int s) { return s >= 0 && s < FS_COUNT ? settings[s] : 0; }
void mf_set(int s, int v) { if (s >= 0 && s < FS_COUNT) settings[s] = v; }

void mf_key(int k)
{
    pthread_mutex_lock(&lock);
    int next = (khead + 1) % NKEYS;
    if (next != ktail) { keys[khead] = k; khead = next; }
    pthread_mutex_unlock(&lock);
}

void mf_abort() { abort_flag = 1; }

static int inited;

void mf_run(int open)
{
    if (!inited) { fos_ui_init(); inited = 1; }
    abort_flag = 0;
    pthread_mutex_lock(&lock);
    khead = ktail = 0;
    pthread_mutex_unlock(&lock);
    fos_port_palette();
    fos_ui_run(open);
    mf_save_settings();                         /* what was changed in Home, for the next run */
}

/* the last frame as ARGB, W x H; index 0 is clear (LiveView shows through), as on the Canon's
 * screen. Returns 1 if there was a new one. */
int mf_copy_frame(uint32_t *argb)
{
    pthread_mutex_lock(&lock);
    int was = dirty;
    for (int i = 0; i < FOS_W * FOS_H; i++)
    {
        uint8_t k = screen[i];
        argb[i] = k ? 0xFF000000u | pal[k] : 0;
    }
    dirty = 0;
    pthread_mutex_unlock(&lock);
    return was;
}

/* ---------------------------------------------------------------- time, keys, the screen */

int fos_port_ms()
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int) (t.tv_sec * 1000 + t.tv_nsec / 1000000);
}

void fos_port_sleep(int ms)
{
    if (dirty && mf_hooks.frame) mf_hooks.frame();
    if (ms > 0) usleep((useconds_t) ms * 1000);
}

int fos_port_key()
{
    int k = FK_NONE;
    pthread_mutex_lock(&lock);
    if (ktail != khead) { k = keys[ktail]; ktail = (ktail + 1) % NKEYS; }
    pthread_mutex_unlock(&lock);
    return k;
}

int fos_port_abort() { return abort_flag; }

void fos_port_present(const uint8_t *rows, int pitch, int y0, int y1)
{
    pthread_mutex_lock(&lock);
    for (int y = y0; y < y1 && y < FOS_H; y++)
        memcpy(&screen[y * FOS_W], &rows[(y - y0) * pitch], FOS_W);
    dirty = 1;
    pthread_mutex_unlock(&lock);
}

/* the film OS's palette as it is: an LCD shows RGB, there is no Canon conversion to undo */
void fos_port_palette()
{
    pthread_mutex_lock(&lock);
    memcpy(pal, fos_pal, sizeof(pal));
    dirty = 1;
    pthread_mutex_unlock(&lock);
}

void fos_port_photo(const uint8_t (*p)[3], int n, int k)
{
    pthread_mutex_lock(&lock);
    for (int i = 1; i < 255; i++)
    {
        const uint8_t *c = i <= n ? p[i - 1] : i >= FOS_FIXED_BASE && i < FOS_FIXED_BASE + FOS_FIXED_N ?
                           fos_fixed_rgb[i - FOS_FIXED_BASE] : (const uint8_t *) "\0\0\0";
        pal[i] = (uint32_t) (c[0] * k >> 8) << 16 | (uint32_t) (c[1] * k >> 8) << 8 | (uint32_t) (c[2] * k >> 8);
    }
    dirty = 1;
    pthread_mutex_unlock(&lock);
}

/* ---------------------------------------------------------------- memory, the log */

void *fos_port_alloc(int size) { return malloc((size_t) size); }
void fos_port_free(void *p) { free(p); }

void fos_port_log(const char *msg)
{
    if (mf_hooks.log) mf_hooks.log(msg);
}

int fos_port_dev_cap() { return 0; }
void fos_port_stat(const struct fos_stat *s) { (void) s; }

/* ---------------------------------------------------------------- the card */

void *fos_port_open(const char *path, int write) { return fopen(path, write ? "wb" : "rb"); }
int  fos_port_read(void *f, void *buf, int size) { return (int) fread(buf, 1, (size_t) size, f); }
int  fos_port_write(void *f, const void *buf, int size) { return (int) fwrite(buf, 1, (size_t) size, f); }
int  fos_port_seek(void *f, int offset) { return fseek(f, offset, SEEK_SET); }
void fos_port_close(void *f) { if (f) fclose(f); }
const char *fos_port_card() { return card; }

int fos_port_list(const char *dir, int (*fn)(void *ctx, const char *name, int is_dir), void *ctx)
{
    DIR *d = opendir(dir);
    if (!d) return -1;
    struct dirent *e;
    int n = 0;
    while ((e = readdir(d)))
    {
        if (e->d_name[0] == '.') continue;
        char path[512];
        struct stat st;
        snprintf(path, sizeof(path), "%s/%s", dir, e->d_name);
        int is_dir = !stat(path, &st) && S_ISDIR(st.st_mode);
        n++;
        if (!fn(ctx, e->d_name, is_dir)) break;
    }
    closedir(d);
    return n;
}

int fos_port_mkdir(const char *path)
{
    struct stat st;
    if (!stat(path, &st)) return S_ISDIR(st.st_mode) ? 0 : -1;
    return mkdir(path, 0777);
}

int fos_port_remove(const char *path)
{
    struct stat st;
    if (stat(path, &st)) return 0;
    return remove(path) ? -1 : 0;
}

/* ---------------------------------------------------------------- the camera */

void fos_port_roll(struct fos_roll *r)
{
    pthread_mutex_lock(&lock);
    *r = roll;
    pthread_mutex_unlock(&lock);
}

int fos_port_get(int s) { return mf_get(s); }

void fos_port_set(int s, int v)
{
    mf_set(s, v);
    if (s == FS_SCR_STD || s == FS_SCR_SAT || s == FS_SCR_WARM || s == FS_SCR_BRIGHT) fos_port_palette();
}

void fos_port_action(int action, int a, int b)
{
    if (action == FA_LOAD)
    {
        /* the roll in the film OS's own state at once (its next screens show it); the app
         * starts the roll and its log */
        pthread_mutex_lock(&lock);
        roll.loaded = 1;
        roll.number++;
        roll.film = a;
        roll.exposures = fos_exposure_choices[fos_clamp(b, 0, FOS_NEXP - 1)];
        roll.format = fos_exposure_formats[fos_clamp(b, 0, FOS_NEXP - 1)];
        roll.shot = 0;
        roll.nrecent = 0;
        pthread_mutex_unlock(&lock);
    }
    else if (action == FA_REWIND)
        roll.loaded = 0;
    else if (action == FA_CANON_MENU)
        abort_flag = 1;                 /* "Canon's menu": back to the camera */
    if (mf_hooks.action) mf_hooks.action(action, a, b);
}

void fos_port_clock(char *buf, int size)
{
    time_t t = time(0);
    struct tm tm;
    localtime_r(&t, &tm);
    snprintf(buf, (size_t) size, "%02d:%02d", tm.tm_hour, tm.tm_min);
}

int fos_port_battery(int *exact)
{
    if (exact) *exact = battery >= 0;
    return battery;
}

int fos_port_lens_manual() { return 0; }
const char *fos_port_lens_name() { return ""; }
const char *fos_port_version() { return "0.2.4-sony"; }
const char *fos_port_model() { return "Sony ILCE-6500"; }
