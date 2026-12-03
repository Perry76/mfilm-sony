package com.github.mfilm.xpan;

import android.os.Handler;

import java.io.File;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Which file the camera wrote for a frame: the picture folders are looked at before the shutter
 * and then a few times a second until something new is there (as M-Film on the Canon watches the
 * file number). The RAW file is the frame; a JPEG alone counts when the camera writes no RAW.
 */
final class ShotWatcher {
    interface Listener {
        void onFrame(File file, boolean raw);
    }

    private static final int POLL_MS = 300, LOOK_MS = 20000, JPEG_ALONE_MS = 2500;

    private final Handler handler = new Handler();
    private final Listener listener;
    private Set<String> known = new HashSet<String>();
    private long until;
    private final List<File> jpegs = new ArrayList<File>();
    private long jpegSince;
    private boolean running;

    ShotWatcher(Listener l) {
        listener = l;
    }

    /** the shutter is about to go: what is on the card now */
    void arm() {
        if (!running) {
            known = list();
            jpegs.clear();
            running = true;
            handler.postDelayed(poll, POLL_MS);
        }
        until = System.currentTimeMillis() + LOOK_MS;
    }

    void stop() {
        running = false;
        handler.removeCallbacks(poll);
    }

    private final Runnable poll = new Runnable() {
        public void run() {
            if (!running) return;
            long now = System.currentTimeMillis();
            List<File> fresh = new ArrayList<File>();
            for (String p : list())
                if (known.add(p)) fresh.add(new File(p));
            Collections.sort(fresh);
            boolean anyRaw = false;
            for (File f : fresh) {
                if (isRaw(f)) {
                    anyRaw = true;
                    listener.onFrame(f, true);
                } else {
                    if (jpegs.isEmpty()) jpegSince = now;
                    jpegs.add(f);
                }
            }
            if (anyRaw) jpegs.clear();          /* RAW + JPEG: the RAW is the frame */
            else if (!jpegs.isEmpty() && now - jpegSince > JPEG_ALONE_MS) {
                for (File f : jpegs) listener.onFrame(f, false);
                jpegs.clear();
            }
            if (now < until) handler.postDelayed(this, POLL_MS);
            else running = false;
        }
    };

    private static boolean isRaw(File f) {
        return f.getName().toUpperCase().endsWith(".ARW");
    }

    private static Set<String> list() {
        Set<String> out = new HashSet<String>();
        for (File d : Roll.pictureFolders()) {
            String[] names = d.list();
            if (names == null) continue;
            for (String n : names) {
                String u = n.toUpperCase();
                if (u.endsWith(".ARW") || u.endsWith(".JPG")) out.add(new File(d, n).getAbsolutePath());
            }
        }
        return out;
    }
}
