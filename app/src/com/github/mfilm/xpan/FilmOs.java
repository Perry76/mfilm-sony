package com.github.mfilm.xpan;

import android.os.Handler;
import android.os.Looper;

/**
 * M-Film's film OS (the film shelf, Home and its pages), its own C code with a port for this
 * camera (jni/fos_android.c). It runs on a thread of its own until it leaves; its frames and what
 * it asks of the camera reach the app on the UI thread through the Listener.
 */
public final class FilmOs {
    /* FOS_OPEN_* (fos.h) */
    public static final int OPEN_SHELF = 0, OPEN_HOME = 1;
    /* FK_* (fos.h) */
    public static final int FK_LEFT = 1, FK_RIGHT = 2, FK_UP = 3, FK_DOWN = 4, FK_WHEEL_L = 5, FK_WHEEL_R = 6,
            FK_SET = 7, FK_MENU = 8, FK_INFO = 9, FK_PLAY = 10, FK_HOME = 11, FK_DIAL_L = 12, FK_DIAL_R = 13,
            FK_RELEASE = 0x100;
    /* FA_* (fos.h) */
    public static final int FA_LOAD = 0, FA_REWIND = 1, FA_REAPPLY = 2, FA_CANON_MENU = 3;
    /* FS_* (fos.h): the settings the app reads back (values checked against fos.h with a compiler) */
    public static final int FS_FILM = 12, FS_EXP = 13, FS_HUD_STYLE = 20;

    interface Listener {
        void onFilmOsFrame();
        void onFilmOsAction(int action, int a, int b);
        void onFilmOsLeft();
    }

    private static final Handler ui = new Handler(Looper.getMainLooper());
    private static Listener listener;
    private static Thread thread;

    private FilmOs() {}

    static native void prepare(String cardRoot);
    static native void run(int open);
    static native void key(int fk);
    static native void abort();
    static native void setBattery(int pct);
    static native int get(int setting);
    static native void set(int setting, int value);
    /** the settings onto the card (MFILM/SETTINGS.TXT); prepare reads them, a run saves them at its end */
    static native void save();
    static native void setRoll(boolean loaded, int number, int film, int exposures, int shot, boolean xpan, String loadedAt);
    static native boolean copyFrame(int[] argb);
    static native int choiceExposures(int choice);
    static native boolean choiceXpan(int choice);
    static native int choices();

    static boolean running() {
        return thread != null;
    }

    /** opens the film OS on screen open; l hears of its frames, actions and when it has gone */
    static void start(final int open, Listener l) {
        if (thread != null) return;
        listener = l;
        thread = new Thread(new Runnable() {
            public void run() {
                try {
                    FilmOs.run(open);
                } catch (Throwable t) {
                    Log.error("film OS", t);
                }
                ui.post(new Runnable() {
                    public void run() {
                        thread = null;
                        if (listener != null) listener.onFilmOsLeft();
                    }
                });
            }
        }, "film OS");
        thread.start();
    }

    /* from the C side, on the film OS's thread */
    static void onFrame() {
        ui.post(frame);
    }

    private static final Runnable frame = new Runnable() {
        public void run() {
            if (listener != null) listener.onFilmOsFrame();
        }
    };

    static void onAction(final int action, final int a, final int b) {
        ui.post(new Runnable() {
            public void run() {
                if (listener != null) listener.onFilmOsAction(action, a, b);
            }
        });
    }

    static void onLog(String msg) {
        Log.info("film OS: " + msg);
    }
}
