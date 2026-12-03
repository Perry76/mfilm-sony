/* The bridge between the Sony app (Java) and M-Film's own C code: the viewfinder HUD, with the
 * X-Pan mask, drawn by fos_hud.c into M-Film's 720 x 480 8-bit screen and handed to Java as ARGB
 * pixels for a transparent layer over Sony's LiveView. */
#include <jni.h>
#include <stdlib.h>
#include <string.h>
#include "fos.h"
#include "fos_gfx.h"

/* the port the film OS and the HUD ask of the camera is fos_android.c */

#define W 720
#define H 480
static uint8_t screen[W * H];
static uint8_t *font_blob;

/* M-Film's HUD palette as the simulator has it (hudtest.c): clear 0, white 1, black 2, red 8,
 * dark red 12, greys 38..79 */
static const struct fos_hud_palette *palette(void)
{
    static struct fos_hud_palette p = { 0, 2, 1, 8, 12, { 0 } };
    static int ready;
    if (!ready)
    {
        for (int i = 0; i <= 100; i++) p.gray[i] = (uint8_t) (38 + i * 41 / 100);
        ready = 1;
    }
    return &p;
}

static jint argb(int k)
{
    if (k == 0) return 0;                               /* clear: LiveView shows through */
    if (k == 1) return (jint) 0xFFFFFFFF;
    if (k == 2) return (jint) 0xFF000000;
    if (k == 8) return (jint) 0xFFF01E1E;
    if (k == 12) return (jint) 0xFF780C0C;
    if (k >= 38 && k <= 79) { int g = (k - 38) * 255 / 41; return (jint) (0xFF000000u | (unsigned) g << 16 | (unsigned) g << 8 | (unsigned) g); }
    return 0;
}

/* fonts: M-Film's FOSFONT.BIN, as the camera reads it from ML/DATA */
JNIEXPORT jboolean JNICALL Java_com_github_mfilm_xpan_Hud_init(JNIEnv *env, jclass cls, jbyteArray fonts)
{
    (void) cls;
    int n = (*env)->GetArrayLength(env, fonts);
    free(font_blob);
    font_blob = malloc((size_t) n);
    if (!font_blob) return JNI_FALSE;
    (*env)->GetByteArrayRegion(env, fonts, 0, n, (jbyte *) font_blob);
    fos_gfx_init();
    return fos_fonts_load(font_blob, n) ? JNI_TRUE : JNI_FALSE;
}

/* ---- the film OS (fos_android.c): run on a Java thread of its own (FilmOs.run), its frames and
 * actions back to Java (FilmOs.onFrame / onAction / onLog), called on that same thread */
#include "fos_android.h"

static JNIEnv *os_env;
static jclass os_class;
static jmethodID os_on_frame, os_on_action, os_on_log;

static void hook_frame(void) { if (os_env) (*os_env)->CallStaticVoidMethod(os_env, os_class, os_on_frame); }
static void hook_action(int a, int x, int y) { if (os_env) (*os_env)->CallStaticVoidMethod(os_env, os_class, os_on_action, a, x, y); }
static void hook_log(const char *m)
{
    if (!os_env) return;
    jstring s = (*os_env)->NewStringUTF(os_env, m);
    (*os_env)->CallStaticVoidMethod(os_env, os_class, os_on_log, s);
    (*os_env)->DeleteLocalRef(os_env, s);
}

JNIEXPORT void JNICALL Java_com_github_mfilm_xpan_FilmOs_prepare(JNIEnv *env, jclass cls, jstring card)
{
    if (!os_class)
    {
        os_class = (*env)->NewGlobalRef(env, cls);
        os_on_frame = (*env)->GetStaticMethodID(env, cls, "onFrame", "()V");
        os_on_action = (*env)->GetStaticMethodID(env, cls, "onAction", "(III)V");
        os_on_log = (*env)->GetStaticMethodID(env, cls, "onLog", "(Ljava/lang/String;)V");
        mf_hooks.frame = hook_frame;
        mf_hooks.action = hook_action;
        mf_hooks.log = hook_log;
    }
    const char *c = (*env)->GetStringUTFChars(env, card, 0);
    if (!os_env) { os_env = env; mf_set_card(c); os_env = 0; }  /* its log, on this thread */
    else mf_set_card(c);
    (*env)->ReleaseStringUTFChars(env, card, c);
}

JNIEXPORT void JNICALL Java_com_github_mfilm_xpan_FilmOs_run(JNIEnv *env, jclass cls, jint open)
{
    (void) cls;
    os_env = env;
    mf_run(open);
    os_env = 0;
}

JNIEXPORT void JNICALL Java_com_github_mfilm_xpan_FilmOs_save(JNIEnv *env, jclass cls) { (void) env; (void) cls; mf_save_settings(); }
JNIEXPORT void JNICALL Java_com_github_mfilm_xpan_FilmOs_key(JNIEnv *env, jclass cls, jint k) { (void) env; (void) cls; mf_key(k); }
JNIEXPORT void JNICALL Java_com_github_mfilm_xpan_FilmOs_abort(JNIEnv *env, jclass cls) { (void) env; (void) cls; mf_abort(); }
JNIEXPORT void JNICALL Java_com_github_mfilm_xpan_FilmOs_setBattery(JNIEnv *env, jclass cls, jint p) { (void) env; (void) cls; mf_set_battery(p); }
JNIEXPORT jint JNICALL Java_com_github_mfilm_xpan_FilmOs_get(JNIEnv *env, jclass cls, jint s) { (void) env; (void) cls; return mf_get(s); }
JNIEXPORT void JNICALL Java_com_github_mfilm_xpan_FilmOs_set(JNIEnv *env, jclass cls, jint s, jint v) { (void) env; (void) cls; mf_set(s, v); }

JNIEXPORT void JNICALL Java_com_github_mfilm_xpan_FilmOs_setRoll(JNIEnv *env, jclass cls, jboolean loaded, jint number,
                                                                 jint film, jint exposures, jint shot, jboolean xpan,
                                                                 jstring loadedAt)
{
    (void) cls;
    const char *s = (*env)->GetStringUTFChars(env, loadedAt, 0);
    mf_set_roll(loaded, number, film, exposures, shot, xpan ? FOS_FMT_XPAN : FOS_FMT_135, s);
    (*env)->ReleaseStringUTFChars(env, loadedAt, s);
}

JNIEXPORT jboolean JNICALL Java_com_github_mfilm_xpan_FilmOs_copyFrame(JNIEnv *env, jclass cls, jintArray out)
{
    (void) cls;
    jint *px = (*env)->GetIntArrayElements(env, out, 0);
    int was = mf_copy_frame((uint32_t *) px);
    (*env)->ReleaseIntArrayElements(env, out, px, 0);
    return was ? JNI_TRUE : JNI_FALSE;
}

/* the shelf's exposure choices (fos_film.c): how many frames, and whether X-Pan */
JNIEXPORT jint JNICALL Java_com_github_mfilm_xpan_FilmOs_choiceExposures(JNIEnv *env, jclass cls, jint i)
{
    (void) env; (void) cls;
    return fos_exposure_choices[fos_clamp(i, 0, FOS_NEXP - 1)];
}

JNIEXPORT jboolean JNICALL Java_com_github_mfilm_xpan_FilmOs_choiceXpan(JNIEnv *env, jclass cls, jint i)
{
    (void) env; (void) cls;
    return fos_exposure_formats[fos_clamp(i, 0, FOS_NEXP - 1)] == FOS_FMT_XPAN;
}

JNIEXPORT jint JNICALL Java_com_github_mfilm_xpan_FilmOs_choices(JNIEnv *env, jclass cls) { (void) env; (void) cls; return FOS_NEXP; }

/* ---- the films: M-Film's own list (the built-in ones and FOSFILMS.BIN, as the camera loads it),
 * so a roll log names its film with the key the darkroom knows */
static uint8_t *films_blob;

JNIEXPORT jint JNICALL Java_com_github_mfilm_xpan_Hud_loadFilms(JNIEnv *env, jclass cls, jbyteArray blob)
{
    (void) cls;
    int n = (*env)->GetArrayLength(env, blob);
    if (!films_blob)            /* kept: the films point into it */
    {
        films_blob = malloc((size_t) n);
        if (!films_blob) return fos_nfilms;
        (*env)->GetByteArrayRegion(env, blob, 0, n, (jbyte *) films_blob);
        fos_films_load(films_blob, n);
    }
    return fos_nfilms;
}

static jstring film_field(JNIEnv *env, jint i, int what)
{
    if (i < 0 || i >= fos_nfilms) return (*env)->NewStringUTF(env, "");
    const struct fos_film *f = &fos_films[i];
    const char *s = what == 0 ? f->key : what == 1 ? f->brand : what == 2 ? f->name : f->process;
    return (*env)->NewStringUTF(env, s ? s : "");
}

JNIEXPORT jstring JNICALL Java_com_github_mfilm_xpan_Hud_filmKey(JNIEnv *env, jclass cls, jint i) { (void) cls; return film_field(env, i, 0); }
JNIEXPORT jstring JNICALL Java_com_github_mfilm_xpan_Hud_filmBrand(JNIEnv *env, jclass cls, jint i) { (void) cls; return film_field(env, i, 1); }
JNIEXPORT jstring JNICALL Java_com_github_mfilm_xpan_Hud_filmName(JNIEnv *env, jclass cls, jint i) { (void) cls; return film_field(env, i, 2); }

JNIEXPORT jint JNICALL Java_com_github_mfilm_xpan_Hud_filmIso(JNIEnv *env, jclass cls, jint i)
{
    (void) env; (void) cls;
    return i >= 0 && i < fos_nfilms ? fos_films[i].box_iso : 0;
}

/* an f-number x 100 (Sony's ApertureInfo, 400 = f/4) as the nearest stop on M-Film's scale; 0 (no
 * lens that tells) as the widest */
static int fstop_index(int f100)
{
    int best = 0;
    if (f100 <= 0) return 0;
    for (int i = 1; i < fos_nfstops; i++)
        if (abs(fos_fstops[i] - f100) < abs(fos_fstops[best] - f100)) best = i;
    return best;
}

/* the HUD into out (W x H ARGB): style FOS_HUD_*, an X-Pan roll or not, the frame, the film, the
 * aperture set and the lens's widest (f-numbers x 100), the shutter as M-Film writes it ("125") */
JNIEXPORT void JNICALL Java_com_github_mfilm_xpan_Hud_draw(JNIEnv *env, jclass cls, jintArray out, jint style,
                                                           jboolean xpan, jint frame, jint exposures,
                                                           jstring film, jint fnumber, jint widest, jstring shutter)
{
    (void) cls;
    static char film_c[48];
    const char *f = (*env)->GetStringUTFChars(env, film, 0);
    strncpy(film_c, f, sizeof(film_c) - 1);
    (*env)->ReleaseStringUTFChars(env, film, f);

    struct fos_hud h;
    memset(&h, 0, sizeof(h));
    h.lit = 1;
    h.style = style;
    h.format = xpan ? FOS_FMT_XPAN : FOS_FMT_135;
    h.frame = frame;
    h.exposures = exposures;
    h.film = film_c;
    h.fstop = fstop_index(fnumber);
    h.widest = widest > 0 ? fstop_index(widest) : 0;
    if (h.widest > h.fstop) h.widest = h.fstop;
    h.focus_screen = 1;
    h.batt = -1;
    const char *s = (*env)->GetStringUTFChars(env, shutter, 0);
    strncpy(h.shutter, s, sizeof(h.shutter) - 1);
    (*env)->ReleaseStringUTFChars(env, shutter, s);

    memset(screen, palette()->clear, sizeof(screen));
    fos_hud_draw(screen, W, &h, palette());

    jint *px = (*env)->GetIntArrayElements(env, out, 0);
    for (int i = 0; i < W * H; i++) px[i] = argb(screen[i]);
    (*env)->ReleaseIntArrayElements(env, out, px, 0);
}
