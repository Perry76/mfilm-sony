package com.github.mfilm.xpan;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.view.View;

/**
 * One of M-Film's 720 x 480 screens (the viewfinder HUD, or the film OS) over LiveView, scaled
 * into the middle 3:2 of the camera's screen, where LiveView's picture is. Transparent where
 * M-Film's screen is clear.
 */
final class ScreenView extends View {
    static final int W = 720, H = 480;
    final int[] pixels = new int[W * H];
    private final Bitmap bitmap = Bitmap.createBitmap(W, H, Bitmap.Config.ARGB_8888);
    private final Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG);
    private final Rect src = new Rect(0, 0, W, H), dst = new Rect();

    ScreenView(Context c) {
        super(c);
    }

    /** pixels changed: onto the screen */
    void update() {
        bitmap.setPixels(pixels, 0, W, 0, 0, W, H);
        invalidate();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        int w = getWidth(), h = getHeight();
        int dw = w, dh = w * 2 / 3;
        if (dh > h) { dh = h; dw = h * 3 / 2; }
        dst.set((w - dw) / 2, (h - dh) / 2, (w + dw) / 2, (h + dh) / 2);
        canvas.drawBitmap(bitmap, src, dst, paint);
    }
}
