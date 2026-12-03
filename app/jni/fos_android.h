/* fos_android: M-Film's film OS on a Sony camera's Android: what the app sees of it. */
#ifndef FOS_ANDROID_H
#define FOS_ANDROID_H
#include <stdint.h>

struct mf_hooks
{
    void (*frame)(void);                        /* a new frame is there (mf_copy_frame) */
    void (*action)(int action, int a, int b);   /* FA_LOAD, FA_REWIND, ... (fos.h) */
    void (*log)(const char *msg);
};
extern struct mf_hooks mf_hooks;

void mf_set_card(const char *root);             /* the memory card's root; reads the settings kept there */
void mf_save_settings(void);                    /* the settings onto the card (mf_run does at its end) */
void mf_set_battery(int pct);                   /* < 0: not known */
void mf_set_roll(int loaded, int number, int film, int exposures, int shot, int format, const char *loaded_at);
int  mf_get(int setting);                       /* FS_* (fos.h) */
void mf_set(int setting, int value);
void mf_key(int fk);                            /* FK_* (fos.h), | FK_RELEASE when let go */
void mf_abort(void);                            /* leave the film OS (half-shutter, the app going) */
void mf_run(int open);                          /* FOS_OPEN_*: runs until the film OS leaves */
int  mf_copy_frame(uint32_t *argb);             /* FOS_W x FOS_H; 1 if it was new */

#endif
