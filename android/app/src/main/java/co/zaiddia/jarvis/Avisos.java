package co.zaiddia.jarvis;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.Map;

/** Los recordatorios: suenan aunque la app esté cerrada y se vuelven a programar al encender el teléfono. */
public final class Avisos extends BroadcastReceiver {
    private static final String CANAL = "recordatorios", AVISA = "co.zaiddia.jarvis.AVISA";

    private static SharedPreferences sp(Context c) { return c.getSharedPreferences("avisos", Context.MODE_PRIVATE); }

    private static PendingIntent pi(Context c, String id) {
        return PendingIntent.getBroadcast(c, id.hashCode(), new Intent(c, Avisos.class).setAction(AVISA).putExtra("id", id), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    /** → false si el teléfono no deja sonar a la hora exacta. */
    static boolean poner(Context c, String id, String texto, long t) {
        try {
            sp(c).edit().putString(id, new JSONObject().put("texto", texto).put("t", t).toString()).apply();
        } catch (JSONException e) {
            return false;
        }
        return programar(c, id, t);
    }

    private static boolean programar(Context c, String id, long t) {
        AlarmManager am = c.getSystemService(AlarmManager.class);
        boolean exacto = Build.VERSION.SDK_INT < 31 || am.canScheduleExactAlarms();
        if (exacto) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, pi(c, id));
        else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, pi(c, id));
        return exacto;
    }

    static void quitar(Context c, String id) {
        c.getSystemService(AlarmManager.class).cancel(pi(c, id));
        c.getSystemService(NotificationManager.class).cancel(id.hashCode());
        sp(c).edit().remove(id).apply();
    }

    @Override
    public void onReceive(Context c, Intent i) {
        if (AVISA.equals(i.getAction())) {
            mostrar(c, i.getStringExtra("id"));
            return;
        }
        for (Map.Entry<String, ?> e : sp(c).getAll().entrySet()) {
            try {
                long t = new JSONObject(String.valueOf(e.getValue())).getLong("t");
                if (t > System.currentTimeMillis()) programar(c, e.getKey(), t);
                else mostrar(c, e.getKey());                        // sonaba mientras estaba apagado
            } catch (JSONException x) {
                sp(c).edit().remove(e.getKey()).apply();
            }
        }
    }

    private static void mostrar(Context c, String id) {
        if (id == null) return;
        String s = sp(c).getString(id, null);
        if (s == null) return;
        String texto;
        try {
            texto = new JSONObject(s).getString("texto");
        } catch (JSONException e) {
            return;
        }
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CANAL, "Recordatorios", NotificationManager.IMPORTANCE_HIGH));
        PendingIntent abre = PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE);
        nm.notify(id.hashCode(), new Notification.Builder(c, CANAL).setSmallIcon(R.drawable.aviso).setContentTitle("Recordatorio").setContentText(texto)
                .setStyle(new Notification.BigTextStyle().bigText(texto)).setCategory(Notification.CATEGORY_REMINDER).setVisibility(Notification.VISIBILITY_PRIVATE)
                .setContentIntent(abre).setAutoCancel(true).build());
        sp(c).edit().remove(id).apply();
    }
}
