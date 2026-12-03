package com.github.mfilm.xpan;

/** M-Film's viewfinder HUD, drawn by its own C code (libmfilm.so: fos_hud.c and friends). */
public final class Hud {
    public static final int W = 720, H = 480;
    /** FOS_HUD_*: an SLR's finder, a small readout, a rangefinder's, nothing but the count */
    public static final int CLASSIC = 0, MINIMAL = 1, RANGEFINDER = 2, CLEAN = 3, STYLES = 4;

    static {
        System.loadLibrary("mfilm");
    }

    private Hud() {}

    /** M-Film's fonts (FOSFONT.BIN); false if they can't be used */
    public static native boolean init(byte[] fonts);

    /** M-Film's films: the built-in ones and FOSFILMS.BIN; returns how many there are */
    public static native int loadFilms(byte[] blob);
    /** film i's key as roll logs and the darkroom name it ("portra400") */
    public static native String filmKey(int i);
    public static native String filmBrand(int i);
    public static native String filmName(int i);
    public static native int filmIso(int i);

    /**
     * The HUD into argb (W x H pixels, transparent where LiveView shows through).
     * fnumber, widest: the aperture set and the lens's widest, f-numbers x 100 as Sony gives them
     * (400 = f/4; widest 0 if unknown), shown at the nearest stop of M-Film's scale;
     * shutter: as the HUD writes it ("125", "2\"").
     */
    public static native void draw(int[] argb, int style, boolean xpan, int frame, int exposures,
                                   String film, int fnumber, int widest, String shutter);
}
