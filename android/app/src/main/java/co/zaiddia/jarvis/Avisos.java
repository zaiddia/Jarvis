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
            new Caja(c).escribir("aviso-" + id, texto);                    // el texto va cifrado; en claro solo queda la hora
        } catch (Exception e) {
            return false;
        }
        sp(c).edit().putLong(id, t).apply();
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
        borrar(c, id);
    }

    private static void borrar(Context c, String id) {
        sp(c).edit().remove(id).apply();
        c.deleteFile("aviso-" + id);
    }

    @Override
    public void onReceive(Context c, Intent i) {
        if (AVISA.equals(i.getAction())) {
            mostrar(c, i.getStringExtra("id"));
            return;
        }
        Timbre.siHaceFalta(c);
        for (Map.Entry<String, ?> e : sp(c).getAll().entrySet()) {
            if (!(e.getValue() instanceof Long)) continue;
            long t = (Long) e.getValue();
            if (t > System.currentTimeMillis()) programar(c, e.getKey(), t);
            else mostrar(c, e.getKey());                                // sonaba mientras estaba apagado
        }
    }

    private static void mostrar(Context c, String id) {
        if (id == null) return;
        if (!sp(c).contains(id)) return;
        String texto;
        try {
            texto = new Caja(c).leer("aviso-" + id);
        } catch (Exception e) {
            texto = null;
        }
        if (texto == null) texto = "Abre Jarvis para ver tu pendiente.";
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CANAL, "Recordatorios", NotificationManager.IMPORTANCE_HIGH));
        PendingIntent abre = PendingIntent.getActivity(c, 0, new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE);
        nm.notify(id.hashCode(), new Notification.Builder(c, CANAL).setSmallIcon(R.drawable.aviso).setContentTitle("Recordatorio").setContentText(texto)
                .setStyle(new Notification.BigTextStyle().bigText(texto)).setCategory(Notification.CATEGORY_REMINDER).setVisibility(Notification.VISIBILITY_PRIVATE)
                .setContentIntent(abre).setAutoCancel(true).build());
        borrar(c, id);
    }
}
