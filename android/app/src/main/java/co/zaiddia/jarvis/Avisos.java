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
import android.media.AudioAttributes;
import android.media.RingtoneManager;
import android.os.Build;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.Calendar;
import java.util.Map;

/** Los recordatorios, las alarmas propias y las rutinas: suenan aunque la app esté cerrada y se vuelven a programar al encender el teléfono. */
public final class Avisos extends BroadcastReceiver {
    private static final String CANAL = "recordatorios", AVISA = "co.zaiddia.jarvis.AVISA", CANAL_ALARMA = "alarmas";
    static final String RUTINA = "co.zaiddia.jarvis.RUTINA", CALLA = "co.zaiddia.jarvis.CALLA", LUEGO = "co.zaiddia.jarvis.LUEGO";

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
        if (Lugares.CRUZA.equals(i.getAction())) { Lugares.cruza(c, i); return; }
        if (CALLA.equals(i.getAction()) || LUEGO.equals(i.getAction())) {
            String id = String.valueOf(i.getStringExtra("id"));
            c.getSystemService(NotificationManager.class).cancel(id.hashCode());
            Despertador.cierra(id);
            if (LUEGO.equals(i.getAction())) try {
                poner(c, id.replaceAll("~$", "") + "~", new JSONObject().put("t", i.getStringExtra("t")).put("k", i.getStringExtra("k")).toString(), System.currentTimeMillis() + 600_000);
            } catch (JSONException e) { /* sin texto */ }
            return;
        }
        Despierto.revisa(c);
        Timbre.siHaceFalta(c);
        Lugares.otraVez(c);
        for (Map.Entry<String, ?> e : sp(c).getAll().entrySet()) {
            if (!(e.getValue() instanceof Long)) continue;
            long t = (Long) e.getValue();
            if (t > System.currentTimeMillis()) programar(c, e.getKey(), t);
            else mostrar(c, e.getKey());                                // sonaba mientras estaba apagado
        }
    }

    /** La próxima vez que toca: «h» es HH:mm y «dias» siete ceros o unos, empezando en domingo. 0 si no se repite. */
    static long siguiente(String h, String dias, long desde) {
        if (!dias.matches("[01]{7}") || !dias.contains("1") || !h.matches("\\d\\d:\\d\\d")) return 0;
        Calendar k = Calendar.getInstance();
        k.setTimeInMillis(desde);
        k.set(Calendar.HOUR_OF_DAY, Integer.parseInt(h.substring(0, 2)));
        k.set(Calendar.MINUTE, Integer.parseInt(h.substring(3)));
        k.set(Calendar.SECOND, 0);
        k.set(Calendar.MILLISECOND, 0);
        for (int i = 0; i < 9; i++) { if (k.getTimeInMillis() > desde && dias.charAt(k.get(Calendar.DAY_OF_WEEK) - 1) == '1') return k.getTimeInMillis(); k.add(Calendar.DAY_OF_MONTH, 1); }
        return 0;
    }

    private static PendingIntent boton(Context c, String ac, String id, String t, String k) {
        return PendingIntent.getBroadcast(c, (ac + id).hashCode(), new Intent(c, Avisos.class).setAction(ac).putExtra("id", id).putExtra("t", t).putExtra("k", k), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static void mostrar(Context c, String id) {
        if (id == null) return;
        if (!sp(c).contains(id)) return;
        String texto, tipo = "recordatorio", dias = "", h = "";
        try {
            texto = new Caja(c).leer("aviso-" + id);
            if (texto != null && texto.startsWith("{")) { JSONObject j = new JSONObject(texto); texto = j.optString("t"); tipo = j.optString("k", tipo); dias = j.optString("dias"); h = j.optString("h"); }
        } catch (Exception e) {
            texto = null;
        }
        if (texto == null) texto = "Abre Jarvis para ver tu pendiente.";
        long otra = siguiente(h, dias, System.currentTimeMillis());
        if (otra > 0) { sp(c).edit().putLong(id, otra).apply(); programar(c, id, otra); } else borrar(c, id);
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        boolean alarma = tipo.equals("alarma"), rutina = tipo.equals("rutina");
        Motor m = Motor.actual();
        if (rutina && m != null && m.lista) { m.evento("rutina", id); return; }
        if (alarma) {
            NotificationChannel k = new NotificationChannel(CANAL_ALARMA, "Alarmas de Jarvis", NotificationManager.IMPORTANCE_HIGH);
            k.setSound(RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM), new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build());
            k.setBypassDnd(true);
            k.enableVibration(true);
            nm.createNotificationChannel(k);
        } else nm.createNotificationChannel(new NotificationChannel(CANAL, "Recordatorios", NotificationManager.IMPORTANCE_HIGH));
        Intent ab = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        if (rutina) ab.setAction(RUTINA).putExtra("id", id);
        PendingIntent abre = PendingIntent.getActivity(c, rutina ? id.hashCode() : 0, ab, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        Notification.Builder b = new Notification.Builder(c, alarma ? CANAL_ALARMA : CANAL).setSmallIcon(R.drawable.aviso).setContentTitle(alarma ? "Alarma" : rutina ? "Rutina: toca para hacerla" : "Recordatorio").setContentText(texto)
                .setStyle(new Notification.BigTextStyle().bigText(texto)).setCategory(alarma ? Notification.CATEGORY_ALARM : Notification.CATEGORY_REMINDER).setVisibility(Notification.VISIBILITY_PRIVATE)
                .setContentIntent(abre).setAutoCancel(!alarma);
        if (!rutina) b.addAction(new Notification.Action.Builder(null, "En 10 minutos", boton(c, LUEGO, id, texto, tipo)).build());
        if (alarma) {
            b.addAction(new Notification.Action.Builder(null, "Apagar", boton(c, CALLA, id, "", "")).build()).setOngoing(true).setTimeoutAfter(600_000).setDeleteIntent(boton(c, CALLA, id, "", ""));
            Intent p = new Intent(c, Despertador.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK).putExtra("id", id).putExtra("t", texto);
            b.setFullScreenIntent(PendingIntent.getActivity(c, id.hashCode(), p, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT), true);
        }
        Notification no = b.build();
        if (alarma) no.flags |= Notification.FLAG_INSISTENT;      // suena hasta que la apagues
        nm.notify(id.hashCode(), no);
    }
}
