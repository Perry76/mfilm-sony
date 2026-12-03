package com.github.mfilm.xpan;

import android.app.Activity;
import android.content.Intent;
import android.content.IntentFilter;
import android.hardware.Camera;
import android.os.BatteryManager;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.view.KeyEvent;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.View;
import android.widget.FrameLayout;

import com.github.ma1co.openmemories.framework.DisplayManager;
import com.sony.scalar.hardware.CameraEx;
import android.util.Pair;
import com.sony.scalar.sysutil.ScalarInput;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;

/**
 * M-Film for Sony, version 0.4: M-Film's own film OS (the film shelf, Home and its pages) and its
 * viewfinder HUD with the X-Pan mask, both M-Film's C code, over Sony's LiveView; a roll in the
 * camera with its log beside the pictures, which the PC darkroom develops.
 *
 * Shooting: shutter a frame, C1 the HUD's look, C2 the film shelf, Menu M-Film's Home, trash leaves
 * (the roll stays in the camera). In the film OS: wheel / arrows as M-Film's dial, Enter SET,
 * Fn INFO, Menu MENU, the front dial the shelves; half-press or trash back to shooting.
 */
public class XpanActivity extends Activity implements SurfaceHolder.Callback, ShotWatcher.Listener, FilmOs.Listener {
    /* the exposure the camera is set to, as its listeners tell it: f-numbers x 100, the shutter as
     * M-Film writes it; f/4 1/125 until the camera has said */
    private int fnumber = 400, widest = 0;
    private boolean fKnown;         /* the camera told an aperture (not a lens without contacts) */
    private String shutter = "125";

    private SurfaceHolder holder;
    private CameraEx camera;
    private DisplayManager displayManager;
    private ScreenView hudView, osView;
    private boolean hudReady;
    private int style = Hud.RANGEFINDER;

    private Roll roll;
    private ShotWatcher watcher;
    private int films;
    private int film;               /* index into M-Film's films */

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        Log.info("create, version 0.9");
        FrameLayout root = new FrameLayout(this);
        SurfaceView surface = new SurfaceView(this);
        holder = surface.getHolder();
        holder.setType(SurfaceHolder.SURFACE_TYPE_PUSH_BUFFERS);
        hudView = new ScreenView(this);
        osView = new ScreenView(this);
        osView.setVisibility(View.GONE);
        FrameLayout.LayoutParams fill = new FrameLayout.LayoutParams(FrameLayout.LayoutParams.FILL_PARENT, FrameLayout.LayoutParams.FILL_PARENT);
        root.addView(surface, fill);
        root.addView(hudView, new FrameLayout.LayoutParams(fill));
        root.addView(osView, new FrameLayout.LayoutParams(fill));
        setContentView(root);

        try {
            hudReady = Hud.init(readAsset("FOSFONT.BIN"));
            films = Hud.loadFilms(readAsset("FOSFILMS.BIN"));
            FilmOs.prepare(Environment.getExternalStorageDirectory().getAbsolutePath());
            int s = FilmOs.get(FilmOs.FS_HUD_STYLE);        /* the HUD's look as last chosen */
            if (s >= 0 && s < Hud.STYLES) style = s;
            Log.info("hud: fonts " + (hudReady ? "loaded" : "NOT usable") + ", " + films + " films");
        } catch (Throwable t) {
            Log.error("init", t);
        }

        roll = new Roll(this);
        if (!roll.loaded) roll.load("portra400", true);
        film = filmIndex(roll.film);
        watcher = new ShotWatcher(this);
        redraw();
        if (roll.shot == 0) openFilmOs(FilmOs.OPEN_SHELF);
    }

    @Override
    protected void onResume() {
        super.onResume();
        Log.info("resume: roll " + roll.number + ", " + roll.film + ", " + roll.shot + "/" + roll.exposures);
        try {
            displayManager = DisplayManager.create(this);
            displayManager.setColorDepth(DisplayManager.ColorDepth.LOW);     /* as Sony's LiveView apps */
        } catch (Throwable t) {
            Log.error("display manager", t);
        }
        notifyAppInfo();
        try {
            camera = CameraEx.open(0, null);
        } catch (Throwable t) {
            Log.error("camera open", t);
        }
        followModeDial();
        setFilmIso();
        watchExposure();
        holder.addCallback(this);
    }

    /**
     * The roll's film speed on the camera, as loading a film sets it on a film camera: the box ISO
     * of M-Film's film, at the nearest speed the camera has (no Auto ISO, so M is manual).
     */
    private void setFilmIso() {
        if (camera == null || films <= 0) return;
        int want = Hud.filmIso(film);
        if (want <= 0) return;
        try {
            CameraEx.ParametersModifier now = camera.createParametersModifier(camera.getNormalCamera().getParameters());
            int iso = want;
            java.util.List<?> speeds = now.getSupportedISOSensitivities();
            if (speeds != null && !speeds.isEmpty()) {
                double best = Double.MAX_VALUE;
                for (Object o : speeds) {
                    int s = ((Integer) o).intValue();
                    if (s <= 0) continue;                       /* Auto */
                    double d = Math.abs(Math.log((double) s / want));
                    if (d < best) { best = d; iso = s; }
                }
            }
            if (now.getISOSensitivity() == iso) return;
            Camera.Parameters p = camera.createEmptyParameters();
            camera.createParametersModifier(p).setISOSensitivity(iso);
            camera.getNormalCamera().setParameters(p);
            Log.info("film ISO " + want + ": camera at ISO " + iso + " (was " + now.getISOSensitivity() + ")");
        } catch (Throwable t) {
            Log.error("film ISO " + want, t);
        }
    }

    // ---------------------------------------------------------------- exposure mode and dials

    /* an app owns the camera's keys: the mode dial and the dials do nothing unless it acts on them */
    private String sceneMode = "";
    private final Handler handler = new Handler();

    /** the camera's exposure mode as its mode dial is set: P, A, S, M; Auto and the rest as P */
    private void followModeDial() {
        if (camera == null) return;
        int dial = -1;
        try {
            dial = ScalarInput.getKeyStatus(ScalarInput.ISV_KEY_MODE_DIAL).status;
        } catch (Throwable t) {
            Log.error("mode dial", t);
        }
        String mode;
        switch (dial) {
            case ScalarInput.ISV_KEY_MODE_MANUAL: mode = CameraEx.ParametersModifier.SCENE_MODE_MANUAL_EXPOSURE; break;
            case ScalarInput.ISV_KEY_MODE_AEA: mode = CameraEx.ParametersModifier.SCENE_MODE_APERTURE_PRIORITY; break;
            case ScalarInput.ISV_KEY_MODE_AES: mode = CameraEx.ParametersModifier.SCENE_MODE_SHUTTER_PRIORITY; break;
            default: mode = CameraEx.ParametersModifier.SCENE_MODE_PROGRAM_AUTO; break;
        }
        if (mode.equals(sceneMode)) return;
        try {
            Camera.Parameters p = camera.createEmptyParameters();
            p.setSceneMode(mode);
            camera.getNormalCamera().setParameters(p);
            sceneMode = mode;
            Log.info("mode dial " + dial + ": " + mode);
        } catch (Throwable t) {
            Log.error("scene mode " + mode, t);
        }
        /* the camera settles its exposure for the mode a moment later */
        handler.postDelayed(new Runnable() {
            public void run() {
                readExposure();
                redraw();
            }
        }, 300);
    }

    private boolean manual() { return CameraEx.ParametersModifier.SCENE_MODE_MANUAL_EXPOSURE.equals(sceneMode); }
    private boolean aperturePriority() { return CameraEx.ParametersModifier.SCENE_MODE_APERTURE_PRIORITY.equals(sceneMode); }
    private boolean shutterPriority() { return CameraEx.ParametersModifier.SCENE_MODE_SHUTTER_PRIORITY.equals(sceneMode); }

    /**
     * The dials, as on Sony's own M: dial 1 the shutter, dial 2 the aperture; in A both the aperture,
     * in S both the shutter; nothing in P. Clockwise: a smaller aperture, a faster shutter.
     */
    private void turnDial(int sc) {
        if (camera == null) return;
        boolean cw = sc == ScalarInput.ISV_DIAL_1_CLOCKWISE || sc == ScalarInput.ISV_DIAL_2_CLOCKWISE;
        boolean dial1 = sc == ScalarInput.ISV_DIAL_1_CLOCKWISE || sc == ScalarInput.ISV_DIAL_1_COUNTERCW;
        boolean aperture = aperturePriority() || (manual() && !dial1);
        boolean shutterDial = shutterPriority() || (manual() && dial1);
        try {
            if (aperture) {
                if (cw) camera.incrementAperture(); else camera.decrementAperture();
            } else if (shutterDial) {
                if (cw) camera.decrementShutterSpeed(); else camera.incrementShutterSpeed();
            }
        } catch (Throwable t) {
            Log.error("dial", t);
        }
    }

    // ---------------------------------------------------------------- the exposure, for the HUD

    /** what the camera is set to now, then every change of aperture or shutter speed */
    private void watchExposure() {
        if (camera == null) return;
        readExposure();
        try {
            /* what a frame was actually given, also in P, A and S: the HUD shows it after the shot */
            camera.setExposureCompleteListener(new CameraEx.ExposureCompleteListener() {
                public void onDone(int status, final CameraEx.ExposureInfo info, CameraEx c) {
                    runOnUiThread(new Runnable() {
                        public void run() {
                            if (info == null) return;
                            Log.info("exposed: FNo " + info.FNo + ", shutter " + info.ShutterSpeedNumber + "/"
                                     + info.ShutterSpeedDeanom + ", ISO " + info.IsoSpeedRate);
                            if (info.FNo > 0) { fnumber = info.FNo; fKnown = true; }
                            shutter = shutterText(info.ShutterSpeedNumber, info.ShutterSpeedDeanom, shutter);
                            redraw();
                        }
                    });
                }
            });
        } catch (Throwable t) {
            Log.error("exposure complete listener", t);
        }
        try {
            camera.setApertureChangeListener(new CameraEx.ApertureChangeListener() {
                public void onApertureChange(final CameraEx.ApertureInfo info, CameraEx c) {
                    runOnUiThread(new Runnable() {
                        public void run() {
                            if (info.currentAperture > 0) fKnown = true;
                            int f = info.currentAperture > 0 ? info.currentAperture : fnumber;
                            int w = info.currentAvailableMin > 0 ? info.currentAvailableMin : widest;
                            if (f == fnumber && w == widest) return;
                            logChange("aperture " + info.currentAperture + " (" + info.currentAvailableMin + ".." + info.currentAvailableMax + ")");
                            fnumber = f;
                            widest = w;
                            redraw();
                        }
                    });
                }
            });
            camera.setShutterSpeedChangeListener(new CameraEx.ShutterSpeedChangeListener() {
                public void onShutterSpeedChange(final CameraEx.ShutterSpeedInfo info, CameraEx c) {
                    runOnUiThread(new Runnable() {
                        public void run() {
                            String s = shutterText(info.currentShutterSpeed_n, info.currentShutterSpeed_d, shutter);
                            if (s.equals(shutter)) return;
                            logChange("shutter " + info.currentShutterSpeed_n + "/" + info.currentShutterSpeed_d);
                            shutter = s;
                            redraw();
                        }
                    });
                }
            });
        } catch (Throwable t) {
            Log.error("exposure listeners", t);
        }
    }

    /* the first changes the camera reports, into the log: enough to see what it does in each mode */
    private int changesLogged;

    private void logChange(String what) {
        if (changesLogged++ < 1000) Log.info("camera: " + what + " [" + sceneMode + "]");
    }

    /** the aperture and shutter speed the camera is set to now */
    private void readExposure() {
        if (camera == null) return;
        try {
            CameraEx.ParametersModifier p = camera.createParametersModifier(camera.getNormalCamera().getParameters());
            int f = p.getAperture();
            if (f > 0) { fnumber = f; fKnown = true; }
            Pair<?, ?> s = p.getShutterSpeed();
            if (s != null) shutter = shutterText((Integer) s.first, (Integer) s.second, shutter);
            Log.info("exposure: f " + fnumber + ", shutter " + shutter);
        } catch (Throwable t) {
            Log.error("exposure read", t);
        }
    }

    /** an f-number x 100 as a roll log writes it: "4", "5.6" */
    static String fstopText(int f100) {
        return f100 % 100 == 0 ? String.valueOf(f100 / 100) : String.format(java.util.Locale.US, "%.1f", f100 / 100.0);
    }

    /** a shutter speed n/d seconds as M-Film's HUD writes it: "125" for 1/125, "2\"", "0.5\"" */
    static String shutterText(int n, int d, String otherwise) {
        if (n <= 0 || d <= 0) return otherwise;
        if (n == 1 && d > 1) return String.valueOf(d);
        if (n % d == 0) return (n / d) + "\"";
        if (n < d && d % n == 0) return String.valueOf(d / n);
        double v = (double) n / d;
        return (v < 10 ? String.format(java.util.Locale.US, "%.1f", v) : String.valueOf(Math.round(v))) + "\"";
    }

    @Override
    protected void onPause() {
        super.onPause();
        Log.info("pause");
        if (FilmOs.running()) FilmOs.abort();
        holder.removeCallback(this);
        handler.removeCallbacksAndMessages(null);
        sceneMode = "";                                 /* set again on resume, from the mode dial */
        if (camera != null) {
            camera.release();
            camera = null;
        }
        if (displayManager != null) {
            displayManager.release();
            displayManager = null;
        }
    }

    /* the camera's app platform wants to know which app is in front */
    private void notifyAppInfo() {
        Intent intent = new Intent("com.android.server.DAConnectionManagerService.AppInfoReceive");
        intent.putExtra("package_name", getComponentName().getPackageName());
        intent.putExtra("class_name", getComponentName().getClassName());
        sendBroadcast(intent);
    }

    // ---------------------------------------------------------------- LiveView

    @Override
    public void surfaceCreated(SurfaceHolder h) {
        try {
            camera.getNormalCamera().setPreviewDisplay(h);
            camera.getNormalCamera().startPreview();
        } catch (Throwable t) {
            Log.error("liveview", t);
        }
    }

    @Override
    public void surfaceChanged(SurfaceHolder h, int format, int width, int height) {
        Log.info("surface " + width + " x " + height);
    }

    @Override
    public void surfaceDestroyed(SurfaceHolder h) {}

    // ---------------------------------------------------------------- the film OS

    private void openFilmOs(int open) {
        if (FilmOs.running()) return;
        FilmOs.setRoll(roll.loaded, roll.number, film, roll.exposures, roll.shot, roll.xpan, roll.loadedAt);
        FilmOs.set(FilmOs.FS_FILM, film);
        FilmOs.set(FilmOs.FS_EXP, choiceOf(roll.exposures, roll.xpan));
        FilmOs.set(FilmOs.FS_HUD_STYLE, style);
        FilmOs.setBattery(battery());
        osView.setVisibility(View.VISIBLE);
        hudView.setVisibility(View.GONE);
        Log.info("film OS opens (" + (open == FilmOs.OPEN_SHELF ? "shelf" : "home") + ")");
        FilmOs.start(open, this);
    }

    public void onFilmOsFrame() {
        if (FilmOs.copyFrame(osView.pixels)) osView.update();
    }

    public void onFilmOsAction(int action, int a, int b) {
        if (action == FilmOs.FA_LOAD) {
            if (roll.loaded && roll.shot > 0) roll.finish();
            film = a;
            roll.load(Hud.filmKey(a), FilmOs.choiceXpan(b), FilmOs.choiceExposures(b));
            Log.info("film OS: roll loaded, " + roll.film + ", " + roll.exposures + (roll.xpan ? " X-Pan" : ""));
            setFilmIso();
        } else if (action == FilmOs.FA_REWIND) {
            if (roll.shot > 0) roll.finish();
        } else {
            Log.info("film OS: action " + action + " (" + a + ", " + b + ")");
        }
    }

    public void onFilmOsLeft() {
        osView.setVisibility(View.GONE);
        hudView.setVisibility(View.VISIBLE);
        int s = FilmOs.get(FilmOs.FS_HUD_STYLE);
        if (s >= 0 && s < Hud.STYLES) style = s;
        if (!roll.loaded) roll.load(roll.film, roll.xpan, roll.exposures);     /* rewound and nothing loaded */
        Log.info("film OS left: roll " + roll.number + ", " + roll.film + ", " + roll.shot + "/" + roll.exposures);
        redraw();
    }

    /** the film shelf's exposure choice for a roll of n frames */
    private static int choiceOf(int n, boolean xpan) {
        for (int i = 0; i < FilmOs.choices(); i++)
            if (FilmOs.choiceExposures(i) == n && FilmOs.choiceXpan(i) == xpan) return i;
        return xpan ? 3 : 0;
    }

    private int battery() {
        try {
            Intent b = registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
            if (b != null) {
                int level = b.getIntExtra(BatteryManager.EXTRA_LEVEL, -1), scale = b.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
                if (level >= 0 && scale > 0) return level * 100 / scale;
            }
        } catch (Throwable t) {
            Log.error("battery", t);
        }
        return -1;
    }

    // ---------------------------------------------------------------- the roll

    /** a frame the camera wrote: into the roll's log */
    public void onFrame(File file, boolean raw) {
        if (!raw) Log.info("frame " + file.getName() + " is a JPEG: the darkroom develops RAW (set the camera to RAW)");
        if (roll.finished()) {
            /* a frame past the roll's end (a burst ran on): the next roll, the same film */
            roll.finish();
            roll.load(roll.film, roll.xpan, roll.exposures);
        }
        roll.record(file, fKnown ? fstopText(fnumber) : "");
        redraw();
    }

    private int filmIndex(String key) {
        for (int i = 0; i < films; i++) if (Hud.filmKey(i).equals(key)) return i;
        return 0;
    }

    // ---------------------------------------------------------------- keys

    /** a Sony key as M-Film's dial and buttons (fos.h FK_*), 0 if it has no part there */
    private static int filmOsKey(int sc) {
        switch (sc) {
            case ScalarInput.ISV_KEY_LEFT: return FilmOs.FK_LEFT;
            case ScalarInput.ISV_KEY_RIGHT: return FilmOs.FK_RIGHT;
            case ScalarInput.ISV_KEY_UP: return FilmOs.FK_UP;
            case ScalarInput.ISV_KEY_DOWN: return FilmOs.FK_DOWN;
            // the A6500's wheel as the user turns it is DIAL_2 (seen in LOG.TXT): one film per click,
            // as M-Film's rear wheel; the other dials are its top dial, a shelf per click
            case ScalarInput.ISV_DIAL_KURU_COUNTERCW: case ScalarInput.ISV_DIAL_2_COUNTERCW: return FilmOs.FK_WHEEL_L;
            case ScalarInput.ISV_DIAL_KURU_CLOCKWISE: case ScalarInput.ISV_DIAL_2_CLOCKWISE: return FilmOs.FK_WHEEL_R;
            case ScalarInput.ISV_DIAL_1_COUNTERCW: case ScalarInput.ISV_DIAL_3_COUNTERCW: return FilmOs.FK_DIAL_L;
            case ScalarInput.ISV_DIAL_1_CLOCKWISE: case ScalarInput.ISV_DIAL_3_CLOCKWISE: return FilmOs.FK_DIAL_R;
            case ScalarInput.ISV_KEY_ENTER: return FilmOs.FK_SET;
            case ScalarInput.ISV_KEY_FN: return FilmOs.FK_INFO;
            case ScalarInput.ISV_KEY_MENU: case ScalarInput.ISV_KEY_SK1: return FilmOs.FK_MENU;
            case ScalarInput.ISV_KEY_PLAY: return FilmOs.FK_PLAY;
            default: return 0;
        }
    }

    private static boolean isArrow(int fk) {
        return fk >= FilmOs.FK_LEFT && fk <= FilmOs.FK_DOWN;
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        int sc = event.getScanCode();
        if (event.getRepeatCount() == 0) Log.info("key " + Keys.name(sc) + " (" + sc + ")");
        if (FilmOs.running()) {
            if (sc == ScalarInput.ISV_KEY_S1_1 || sc == ScalarInput.ISV_KEY_S2) {
                FilmOs.abort();                                 /* half-press: back to the camera, as on the Canon */
                return true;
            }
            int fk = filmOsKey(sc);
            if (fk != 0 && event.getRepeatCount() == 0) FilmOs.key(fk);
            return true;
        }
        switch (sc) {
            case ScalarInput.ISV_KEY_S1_1:                      /* half press: focus */
                if (camera != null) camera.getNormalCamera().autoFocus(null);
                return true;
            case ScalarInput.ISV_KEY_S2:                        /* full press: a frame */
                if (camera != null) {
                    if (roll.finished()) {
                        roll.finish();
                        roll.load(roll.film, roll.xpan, roll.exposures);
                        redraw();
                    }
                    watcher.arm();
                    camera.getNormalCamera().takePicture(null, null, null);
                }
                return true;
            case ScalarInput.ISV_KEY_MODE_DIAL:                 /* the mode dial turned: follow it */
                followModeDial();
                return true;
            case ScalarInput.ISV_DIAL_1_CLOCKWISE: case ScalarInput.ISV_DIAL_1_COUNTERCW:
            case ScalarInput.ISV_DIAL_2_CLOCKWISE: case ScalarInput.ISV_DIAL_2_COUNTERCW:
                turnDial(sc);
                return true;
            default:
                return true;                                    /* the rest acts when released */
        }
    }

    @Override
    public boolean onKeyUp(int keyCode, KeyEvent event) {
        int sc = event.getScanCode();
        if (FilmOs.running()) {
            int fk = filmOsKey(sc);
            if (isArrow(fk)) FilmOs.key(fk | FilmOs.FK_RELEASE);
            if (sc == ScalarInput.ISV_KEY_DELETE || sc == ScalarInput.ISV_KEY_SK2) FilmOs.abort();
            return true;
        }
        switch (sc) {
            case ScalarInput.ISV_KEY_S1_1:
                if (camera != null) camera.getNormalCamera().cancelAutoFocus();
                return true;
            case ScalarInput.ISV_KEY_S2:
                if (camera != null) camera.cancelTakePicture();
                return true;
            case ScalarInput.ISV_KEY_CUSTOM1:                   /* C1: the HUD's look */
                style = (style + 1) % Hud.STYLES;
                FilmOs.set(FilmOs.FS_HUD_STYLE, style);
                FilmOs.save();
                redraw();
                return true;
            case ScalarInput.ISV_KEY_CUSTOM2:                   /* C2: the film shelf */
                openFilmOs(FilmOs.OPEN_SHELF);
                return true;
            case ScalarInput.ISV_KEY_MENU:
            case ScalarInput.ISV_KEY_SK1:                       /* Menu: M-Film's Home */
                openFilmOs(FilmOs.OPEN_HOME);
                return true;
            case ScalarInput.ISV_KEY_DELETE:
            case ScalarInput.ISV_KEY_SK2:
                Log.info("trash: leaving, roll " + roll.number + " at " + roll.shot + "/" + roll.exposures);
                finish();
                return true;
            default:
                return true;
        }
    }

    // ---------------------------------------------------------------- the HUD

    private void redraw() {
        /* not while the film OS draws: they share M-Film's drawing code (onFilmOsLeft redraws) */
        if (!hudReady || FilmOs.running()) return;
        try {
            int next = Math.min(roll.shot + 1, roll.exposures);
            String name = films > 0 ? Hud.filmName(film) : roll.film;
            Hud.draw(hudView.pixels, style, roll.xpan, next, roll.exposures, name, fnumber, widest, shutter);
            hudView.update();
        } catch (Throwable t) {
            Log.error("hud draw", t);
        }
    }

    private byte[] readAsset(String name) throws IOException {
        InputStream in = getAssets().open(name);
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buf = new byte[16384];
        for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
        in.close();
        return out.toByteArray();
    }
}
