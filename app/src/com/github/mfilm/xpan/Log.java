package com.github.mfilm.xpan;

import android.os.Environment;

import java.io.BufferedWriter;
import java.io.File;
import java.io.FileWriter;
import java.io.IOException;

/** A log on the memory card (MFILM/LOG.TXT), read on the PC after a test. */
final class Log {
    private static final long T0 = System.currentTimeMillis();

    private Log() {}

    static File file() {
        return new File(Environment.getExternalStorageDirectory(), "MFILM/LOG.TXT");
    }

    static synchronized void info(String msg) {
        try {
            File f = file();
            f.getParentFile().mkdirs();
            BufferedWriter w = new BufferedWriter(new FileWriter(f, true));
            w.append(String.format("%7d  %s", System.currentTimeMillis() - T0, msg));
            w.newLine();
            w.close();
        } catch (IOException e) {
            // nothing to be done: the card is full or not there
        }
    }

    static void error(String what, Throwable t) {
        info("ERROR " + what + ": " + t);
    }
}
