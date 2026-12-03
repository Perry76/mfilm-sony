package com.github.mfilm.xpan;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Environment;

import com.github.ma1co.openmemories.framework.DateTime;

import java.io.BufferedWriter;
import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * The roll in the camera, kept across power cycles, and its log beside the pictures as M-Film's
 * filmroll.c writes it (DCIM/xxxMSDCF/ROLL_nnn.TXT), so the darkroom finds the film and the frame:
 *
 *   # ML film mode roll log (M-Film for Sony)
 *   roll = 001
 *   film = portra400
 *   exposures = 21
 *   format = xpan
 *   loaded = 2026-12-01 10:30:00
 *
 *   1  _DSC1416.ARW  2026-12-01 10:31:12  f/8
 *
 * The header is written with the first frame, so the film and the format can change until then.
 */
final class Roll {
    static final int XPAN_EXPOSURES = 21, FULL_EXPOSURES = 36;
    private static final Pattern LOG = Pattern.compile("ROLL_(\\d{3})\\.TXT", Pattern.CASE_INSENSITIVE);
    private static final Pattern DCIM_DIR = Pattern.compile("\\d{3}[A-Z0-9_]{5}");

    private final SharedPreferences prefs;
    boolean loaded;
    int number;
    String film;
    boolean xpan;
    int exposures;
    int shot;
    String loadedAt;
    String folder;              /* the DCIM folder its log is in, once it has one */

    Roll(Context c) {
        prefs = c.getSharedPreferences("roll", Context.MODE_PRIVATE);
        loaded = prefs.getBoolean("loaded", false);
        number = prefs.getInt("number", 0);
        film = prefs.getString("film", "portra400");
        xpan = prefs.getBoolean("xpan", true);
        exposures = prefs.getInt("exposures", XPAN_EXPOSURES);
        shot = prefs.getInt("shot", 0);
        loadedAt = prefs.getString("loadedAt", "");
        folder = prefs.getString("folder", "");
    }

    private void save() {
        prefs.edit().putBoolean("loaded", loaded).putInt("number", number).putString("film", film)
                .putBoolean("xpan", xpan).putInt("exposures", exposures).putInt("shot", shot)
                .putString("loadedAt", loadedAt).putString("folder", folder).commit();
    }

    boolean finished() {
        return loaded && shot >= exposures;
    }

    /** a new roll: the next number no log on the card has yet */
    void load(String filmKey, boolean asXpan) {
        load(filmKey, asXpan, asXpan ? XPAN_EXPOSURES : FULL_EXPOSURES);
    }

    /** a new roll of exposures frames, as the film shelf chose (36, 24, 12, or X-Pan 21, 13) */
    void load(String filmKey, boolean asXpan, int frames) {
        int max = 0;            /* the logs on the card count: an empty roll never left one */
        File[] dirs = dcim().listFiles();
        if (dirs != null)
            for (File d : dirs) {
                String[] names = d.isDirectory() ? d.list() : null;
                if (names == null) continue;
                for (String n : names) {
                    Matcher m = LOG.matcher(n);
                    if (m.matches()) max = Math.max(max, Integer.parseInt(m.group(1)));
                }
            }
        number = max % 999 + 1;
        film = filmKey;
        xpan = asXpan;
        exposures = frames > 0 ? frames : asXpan ? XPAN_EXPOSURES : FULL_EXPOSURES;
        shot = 0;
        loadedAt = now();
        folder = "";
        loaded = true;
        save();
        Log.info("roll " + number + " loaded: " + film + (xpan ? ", X-Pan " : ", ") + exposures + " exposures");
    }

    /** before the first frame the roll can still be another film or format */
    boolean setFilm(String filmKey) {
        if (shot > 0) return false;
        film = filmKey;
        save();
        return true;
    }

    boolean setXpan(boolean on) {
        if (shot > 0) return false;
        xpan = on;
        exposures = on ? XPAN_EXPOSURES : FULL_EXPOSURES;
        save();
        return true;
    }

    /** a frame the camera wrote (file in its DCIM folder), into the log */
    void record(File file, String fstop) {
        String dir = file.getParentFile().getAbsolutePath();
        if (shot == 0 || !dir.equals(folder)) {
            String note = shot == 0 ? "" : " - continued from the previous DCIM folder";
            folder = dir;
            append(header(note));
        }
        shot++;
        append(String.format(Locale.US, "%d  %s  %s  f/%s\n", shot, file.getName(), now(),
                fstop == null || fstop.length() == 0 ? "?" : fstop));
        save();
        Log.info("roll " + number + " frame " + shot + ": " + file.getName());
    }

    /** the roll out of the camera; rewound early if not all its frames were shot. An empty roll
     *  stays: finishing it would only use up a roll number. */
    void finish() {
        if (loaded && shot == 0) {
            Log.info("roll " + number + " is empty: it stays loaded");
            return;
        }
        if (loaded && shot > 0 && shot < exposures)
            append(String.format(Locale.US, "\n# rewound %s after %d of %d frames\n", now(), shot, exposures));
        Log.info("roll " + number + " finished at " + shot + "/" + exposures);
        loaded = false;
        save();
    }

    private String header(String note) {
        return String.format(Locale.US, "# ML film mode roll log (M-Film for Sony)%s\nroll = %03d\nfilm = %s\nexposures = %d\n%sloaded = %s\n\n",
                note, number, film, exposures, xpan ? "format = xpan\n" : "", loadedAt);
    }

    private void append(String text) {
        try {
            BufferedWriter w = new BufferedWriter(new FileWriter(new File(folder, String.format(Locale.US, "ROLL_%03d.TXT", number)), true));
            w.write(text);
            w.close();
        } catch (IOException e) {
            Log.error("roll log", e);
        }
    }

    static File dcim() {
        return new File(Environment.getExternalStorageDirectory(), "DCIM");
    }

    /** the camera's picture folders (100MSDCF, ...) */
    static File[] pictureFolders() {
        File[] dirs = dcim().listFiles();
        if (dirs == null) return new File[0];
        int n = 0;
        for (File d : dirs) if (d.isDirectory() && DCIM_DIR.matcher(d.getName()).matches()) n++;
        File[] out = new File[n];
        n = 0;
        for (File d : dirs) if (d.isDirectory() && DCIM_DIR.matcher(d.getName()).matches()) out[n++] = d;
        return out;
    }

    /** the camera's time, in its own time zone */
    static String now() {
        Calendar c;
        try {
            c = DateTime.getInstance().getCurrentTime();
        } catch (Throwable t) {
            c = Calendar.getInstance();
        }
        SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US);
        f.setTimeZone(c.getTimeZone());
        return f.format(c.getTime());
    }
}
