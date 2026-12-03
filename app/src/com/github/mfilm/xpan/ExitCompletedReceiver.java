package com.github.mfilm.xpan;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** The camera closed the app: end the process, as Sony's own apps do (PMCADemo does the same). */
public class ExitCompletedReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        Log.info("exit completed");
        android.os.Process.killProcess(android.os.Process.myPid());
    }
}
