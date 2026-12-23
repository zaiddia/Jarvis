package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.app.PendingIntent;
import android.content.Intent;
import android.os.Build;
import android.service.quicksettings.TileService;

/** El botón «Hablar con Jarvis» de los ajustes rápidos. */
public final class Loseta extends TileService {
    @SuppressLint({"StartActivityAndCollapseDeprecated", "NewApi"})
    @Override
    public void onClick() {
        Runnable abre = () -> {
            Intent i = new Intent(this, MainActivity.class).setAction(Intent.ACTION_ASSIST).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            if (Build.VERSION.SDK_INT >= 34) startActivityAndCollapse(PendingIntent.getActivity(this, 1, i, PendingIntent.FLAG_IMMUTABLE));
            else startActivityAndCollapse(i);
        };
        if (isLocked()) unlockAndRun(abre);
        else abre.run();
    }
}
