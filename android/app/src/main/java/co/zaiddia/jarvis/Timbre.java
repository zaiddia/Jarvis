package co.zaiddia.jarvis;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ServiceInfo;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.util.Base64;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/** «¿Dónde está mi celular?»: espera el aviso del PC y suena como una alarma, aunque el teléfono esté en silencio.
 *  El aviso llega por ntfy.sh dentro del mismo sobre cifrado que usan el PC y el celular; solo se obedecen «suena» y «para». */
public final class Timbre extends Service {
    private static final String CALLA = "co.zaiddia.jarvis.CALLA", ESPERA = "timbre-espera", SUENA = "timbre", SITIO = "https://ntfy.sh/";
    private static final int AVISO = 7002, ALERTA = 7003, TOPE_MS = 120_000;
    private static volatile boolean vivo;
    private final Handler mano = new Handler(Looper.getMainLooper());
    private volatile HttpURLConnection linea;
    private volatile boolean fin;
    private Thread hilo;
    private MediaPlayer son;
    private int antes = -1;

    private static SharedPreferences sp(Context c) { return c.getSharedPreferences("timbre", Context.MODE_PRIVATE); }
    static boolean activo(Context c) { return sp(c).getBoolean("on", false); }

    static void poner(Context c, boolean on) {
        sp(c).edit().putBoolean("on", on).apply();
        Intent i = new Intent(c, Timbre.class);
        if (on) c.startForegroundService(i);
        else c.stopService(i);
    }
    /** Al encender el teléfono, al actualizar la app o al abrirla. */
    static void siHaceFalta(Context c) {
        if (!activo(c) || vivo) return;
        try {
            c.startForegroundService(new Intent(c, Timbre.class));
        } catch (RuntimeException e) { /* Android no lo deja ahora; vuelve a intentarlo cuando se abra la app */ }
    }

    static String canal(String codigo) throws Exception {
        byte[] b = MessageDigest.getInstance("SHA-256").digest(("jarvis-timbre-v1:" + codigo).getBytes(StandardCharsets.UTF_8));
        StringBuilder s = new StringBuilder("jarvis");
        for (int i = 0; i < 20; i++) s.append(String.format("%02x", b[i]));
        return s.toString();
    }
    private static Cipher cifra(int modo, String codigo, byte[] iv) throws Exception {
        SecretKeySpec k = new SecretKeySpec(MessageDigest.getInstance("SHA-256").digest(("jarvis-sobre-v1:" + codigo).getBytes(StandardCharsets.UTF_8)), "AES");
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        if (iv == null) c.init(modo, k);
        else c.init(modo, k, new GCMParameterSpec(128, iv));
        c.updateAAD("jarvis".getBytes(StandardCharsets.UTF_8));
        return c;
    }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public int onStartCommand(Intent i, int f, int n) {
        if (i != null && CALLA.equals(i.getAction())) { calla(); if (!activo(this)) stopSelf(); return START_STICKY; }
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(ESPERA, "Encontrar mi celular (en espera)", NotificationManager.IMPORTANCE_MIN));
        nm.createNotificationChannel(new NotificationChannel(SUENA, "Encontrar mi celular (sonando)", NotificationManager.IMPORTANCE_HIGH));
        PendingIntent abre = PendingIntent.getActivity(this, 3, new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE);
        Notification no = new Notification.Builder(this, ESPERA).setSmallIcon(R.drawable.aviso).setContentTitle("Encontrar mi celular está encendido").setContentText("Pregúntale a Jarvis en el PC dónde está")
                .setOngoing(true).setContentIntent(abre).build();
        try {
            if (Build.VERSION.SDK_INT >= 34) startForeground(AVISO, no, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
            else startForeground(AVISO, no);
        } catch (RuntimeException e) { stopSelf(); return START_NOT_STICKY; }
        if (hilo == null) {
            vivo = true;
            hilo = new Thread(this::escucha, "timbre");
            hilo.start();
        }
        return START_STICKY;
    }

    private void escucha() {
        long pausa = 3000, visto = System.currentTimeMillis() / 1000 - 300;
        while (!fin) {
            try {
                JSONObject pc = new Caja(this).secretos().optJSONObject("pc");
                if (pc == null) { Thread.sleep(60_000); continue; }                  // todavía no hay un PC conectado
                String codigo = pc.getString("v");
                HttpURLConnection c = (HttpURLConnection) new URL(SITIO + canal(codigo) + "/json?since=" + visto).openConnection();
                linea = c;
                c.setConnectTimeout(15_000);
                c.setReadTimeout(120_000);                                           // el sitio manda una señal de vida cada 45 segundos
                try (BufferedReader r = new BufferedReader(new InputStreamReader(c.getInputStream(), StandardCharsets.UTF_8))) {
                    for (String s; !fin && (s = r.readLine()) != null; ) {
                        pausa = 3000;
                        if (s.length() > 8000) continue;
                        JSONObject d = new JSONObject(s);
                        if (!"message".equals(d.optString("event"))) continue;
                        visto = Math.max(visto, d.optLong("time"));
                        recibe(codigo, d);
                    }
                } finally { c.disconnect(); }
            } catch (InterruptedException e) {
                return;
            } catch (Exception e) { /* sin internet, o el sitio cortó: se vuelve a conectar */ }
            try { Thread.sleep(pausa); } catch (InterruptedException e) { return; }
            pausa = Math.min(pausa * 2, 300_000);
        }
    }

    private void recibe(String codigo, JSONObject d) {
        JSONObject x;
        try {
            JSONObject s = new JSONObject(d.getString("message"));
            byte[] claro = cifra(Cipher.DECRYPT_MODE, codigo, Base64.decode(s.getString("iv"), Base64.NO_WRAP)).doFinal(Base64.decode(s.getString("ct"), Base64.NO_WRAP));
            x = new JSONObject(new String(claro, StandardCharsets.UTF_8));
        } catch (Exception e) { return; }                                            // no lo cerró mi PC
        String id = x.optString("id");
        if (id.isEmpty() || id.equals(sp(this).getString("ultimo", "")) || Math.abs(System.currentTimeMillis() / 1000 - d.optLong("time")) > 600) return;
        sp(this).edit().putString("ultimo", id).apply();
        if ("para".equals(x.optString("haz"))) mano.post(this::calla);
        else if ("suena".equals(x.optString("haz"))) {
            mano.post(this::suena);
            try { contesta(codigo, id); } catch (Exception e) { /* suena igual, aunque el PC no se entere */ }
        }
    }

    private void contesta(String codigo, String id) throws Exception {
        Cipher c = cifra(Cipher.ENCRYPT_MODE, codigo, null);
        byte[] ct = c.doFinal(new JSONObject().put("id", id).toString().getBytes(StandardCharsets.UTF_8));
        byte[] b = new JSONObject().put("iv", Base64.encodeToString(c.getIV(), Base64.NO_WRAP)).put("ct", Base64.encodeToString(ct, Base64.NO_WRAP)).toString().getBytes(StandardCharsets.UTF_8);
        HttpURLConnection h = (HttpURLConnection) new URL(SITIO + canal(codigo) + "r").openConnection();
        try {
            h.setConnectTimeout(10_000);
            h.setReadTimeout(10_000);
            h.setDoOutput(true);
            h.setFixedLengthStreamingMode(b.length);
            try (OutputStream o = h.getOutputStream()) { o.write(b); }
            h.getResponseCode();
        } finally { h.disconnect(); }
    }

    private void suena() {
        calla();
        PendingIntent para = PendingIntent.getService(this, 4, new Intent(this, Timbre.class).setAction(CALLA), PendingIntent.FLAG_IMMUTABLE);
        getSystemService(NotificationManager.class).notify(ALERTA, new Notification.Builder(this, SUENA).setSmallIcon(R.drawable.aviso).setContentTitle("¡Aquí estoy!").setContentText("Toca para que deje de sonar")
                .setCategory(Notification.CATEGORY_ALARM).setVisibility(Notification.VISIBILITY_PUBLIC).setContentIntent(para).setDeleteIntent(para).setAutoCancel(true)
                .addAction(new Notification.Action.Builder(null, "Lo encontré", para).build()).build());
        AudioManager am = getSystemService(AudioManager.class);
        AudioAttributes como = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build();
        try {
            antes = am.getStreamVolume(AudioManager.STREAM_ALARM);
            am.setStreamVolume(AudioManager.STREAM_ALARM, am.getStreamMaxVolume(AudioManager.STREAM_ALARM), 0);
        } catch (SecurityException e) { antes = -1; }
        for (int tipo : new int[]{RingtoneManager.TYPE_ALARM, RingtoneManager.TYPE_RINGTONE, RingtoneManager.TYPE_NOTIFICATION}) {
            Uri u = RingtoneManager.getDefaultUri(tipo);
            if (u == null) continue;
            MediaPlayer m = new MediaPlayer();
            try {
                m.setAudioAttributes(como);
                m.setDataSource(this, u);
                m.setLooping(true);
                m.setWakeMode(this, PowerManager.PARTIAL_WAKE_LOCK);
                m.prepare();
                m.start();
                son = m;
                break;
            } catch (Exception e) { m.release(); }
        }
        Vibrator v = getSystemService(Vibrator.class);
        if (v != null && v.hasVibrator()) v.vibrate(VibrationEffect.createWaveform(new long[]{0, 700, 400}, 0), como);
        mano.postDelayed(this::calla, TOPE_MS);
    }

    private void calla() {
        mano.removeCallbacksAndMessages(null);
        if (son != null) {
            try { son.stop(); } catch (IllegalStateException e) { /* ya había parado */ }
            son.release();
            son = null;
        }
        Vibrator v = getSystemService(Vibrator.class);
        if (v != null) v.cancel();
        if (antes >= 0) {
            try { getSystemService(AudioManager.class).setStreamVolume(AudioManager.STREAM_ALARM, antes, 0); } catch (SecurityException e) { /* No molestar */ }
            antes = -1;
        }
        getSystemService(NotificationManager.class).cancel(ALERTA);
    }

    @Override public void onDestroy() {
        fin = true;
        vivo = false;
        calla();
        HttpURLConnection c = linea;
        if (hilo != null) hilo.interrupt();
        if (c != null) new Thread(c::disconnect).start();
        super.onDestroy();
    }
}
