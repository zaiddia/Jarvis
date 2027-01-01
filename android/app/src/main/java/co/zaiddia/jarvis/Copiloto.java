package co.zaiddia.jarvis;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.ActivityOptions;
import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.Resources;
import android.media.AudioDeviceCallback;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.service.notification.StatusBarNotification;
import android.telecom.TelecomManager;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.regex.Pattern;

/** En el carro y con las llamadas: nota cuándo te conectas al Bluetooth del carro y deja contestar o rechazar una llamada hablando. */
final class Copiloto {
    private static final Pattern SI = Pattern.compile("(?i)contest|respond|acept|answer|accept"), NO = Pattern.compile("(?i)rechaz|colgar|declin|reject|ignor|finaliz|hang");
    static volatile boolean conduce;
    private static AudioDeviceCallback oido;
    private static final Handler mano = new Handler(Looper.getMainLooper());
    private static Runnable baja;

    // ------------------------------------------------------------------ el Bluetooth del carro
    private static boolean bt(AudioDeviceInfo d) { int t = d.getType(); return t == AudioDeviceInfo.TYPE_BLUETOOTH_A2DP || t == AudioDeviceInfo.TYPE_BLUETOOTH_SCO || (Build.VERSION.SDK_INT >= 31 && t == AudioDeviceInfo.TYPE_BLE_HEADSET); }
    private static boolean esCarro(Context c, AudioDeviceInfo d) { String n = Despierto.sp(c).getString("carro", ""); return !n.isEmpty() && bt(d) && n.contentEquals(d.getProductName()); }
    /** Los aparatos Bluetooth con sonido conectados ahora (sirve para decirle cuál es el carro, sin pedir permiso de Bluetooth). */
    static JSONArray conectados(Context c) { java.util.Set<String> s = new java.util.TreeSet<>(); for (AudioDeviceInfo d : c.getSystemService(AudioManager.class).getDevices(AudioManager.GET_DEVICES_OUTPUTS)) if (bt(d)) s.add(String.valueOf(d.getProductName())); return new JSONArray(s); }
    private static boolean sigue(Context c) { for (AudioDeviceInfo d : c.getSystemService(AudioManager.class).getDevices(AudioManager.GET_DEVICES_OUTPUTS)) if (esCarro(c, d)) return true; return false; }

    /** Siempre en el hilo principal. */
    static void vigila(Context c, boolean on) {
        AudioManager am = c.getSystemService(AudioManager.class);
        if (!on) { if (oido != null) am.unregisterAudioDeviceCallback(oido); oido = null; if (conduce) cambia(c, false); return; }
        if (oido != null) return;
        oido = new AudioDeviceCallback() {
            @Override public void onAudioDevicesAdded(AudioDeviceInfo[] l) { for (AudioDeviceInfo d : l) if (esCarro(c, d)) { if (baja != null) { mano.removeCallbacks(baja); baja = null; } if (!conduce) cambia(c, true); return; } }
            @Override public void onAudioDevicesRemoved(AudioDeviceInfo[] l) {
                if (!conduce || baja != null) return;
                for (AudioDeviceInfo d : l) if (esCarro(c, d)) { baja = () -> { baja = null; if (conduce && !sigue(c)) cambia(c, false); }; mano.postDelayed(baja, 9000); return; }      // el Bluetooth parpadea: se espera un poco
            }
        };
        am.registerAudioDeviceCallback(oido, mano);           // avisa también de lo que ya estaba conectado
    }
    /** Entra o sale del modo conductor. Al salir, mira dónde quedó el carro antes de soltar el GPS. */
    static void cambia(Context c, boolean on) {
        if (conduce == on) return;
        conduce = on;
        Motor m = Motor.de(c);
        m.carga();
        if (on) {
            Despierto.revisa(c);
            m.evento("conductor", "1");
            if (Settings.canDrawOverlays(c) && m.pantalla() == null) try { m.startActivity(new Intent(c, MainActivity.class).setAction(Despierto.ABRE).putExtra("ver", "mapa")); } catch (RuntimeException e) { /* Android no dejó abrirla: queda la voz */ }
            return;
        }
        m.evento("conductor", "");
        new Thread(() -> {
            try { if (c.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED) m.js("Jv.evento('parqueo'," + Ubicacion.una(m) + ")"); } catch (Exception e) { /* sin señal: no se adivina */ }
            m.runOnUiThread(() -> Despierto.revisa(c));
        }, "parqueo").start();
    }

    // ------------------------------------------------------------------ llamadas
    private static String clave = "", de = "";
    private static PendingIntent si, no, cuelga;
    private static boolean callado;

    /** Una notificación de llamada (del teléfono o de WhatsApp). Solo avisa si la persona lo encendió o va manejando. */
    static void llamada(Context c, StatusBarNotification s) {
        Notification x = s.getNotification();
        Bundle e = x.extras;
        int t = e.getInt("android.callType", 0);
        PendingIntent a = pi(e, "android.answerIntent"), b = pi(e, "android.declineIntent"), h = pi(e, "android.hangUpIntent");
        if (x.actions != null) for (Notification.Action q : x.actions) { String n = String.valueOf(q.title); if (a == null && SI.matcher(n).find()) a = q.actionIntent; else if (b == null && NO.matcher(n).find()) b = q.actionIntent; }
        boolean entra = t == 1 || (t == 0 && a != null && b != null);
        if (!entra) { if (s.getKey().equals(clave) || t == 2) { cuelga = h != null ? h : b; if (s.getKey().equals(clave)) fin(c); } return; }
        String rotulo = "";
        try { rotulo = String.valueOf(c.getPackageManager().getApplicationLabel(c.getPackageManager().getApplicationInfo(s.getPackageName(), 0))); } catch (PackageManager.NameNotFoundException z) { /* sin nombre */ }
        String quien = Quien.es(rotulo, tapado(), persona(e), txt(e, Notification.EXTRA_TITLE), txt(e, Notification.EXTRA_TEXT), txt(e, Notification.EXTRA_BIG_TEXT), txt(e, Notification.EXTRA_SUB_TEXT));
        si = a; no = b;
        if (s.getKey().equals(clave) && quien.equals(de)) return;
        clave = s.getKey(); de = quien;
        if (!Despierto.quiere(c, "llamadas") && !conduce) return;
        String app = s.getPackageName().matches(".*(dialer|telecom|phone|incallui|contacts).*") ? "" : rotulo;
        Motor m = Motor.actual();
        if (m == null || !m.lista || Grabadora.grabando()) { Voz.decir(c, "Te llama " + quien + "."); return; }
        try { m.js("Jv.evento('llamada'," + new JSONObject().put("de", quien).put("app", app) + ")"); } catch (JSONException z) { /* sin datos */ }
    }
    @SuppressLint("DiscouragedApi") private static String tapado() { int i = Resources.getSystem().getIdentifier("redacted_notification_message", "string", "android"); return i == 0 ? "" : Resources.getSystem().getString(i); }
    private static String txt(Bundle e, String k) { CharSequence t = e.getCharSequence(k); return t == null ? "" : t.toString(); }
    @SuppressWarnings("deprecation") private static String persona(Bundle e) { if (Build.VERSION.SDK_INT < 28) return ""; Object o = e.getParcelable("android.callPerson"); return o instanceof android.app.Person p && p.getName() != null ? p.getName().toString() : ""; }
    static void seFue(Context c, StatusBarNotification s) { if (s.getKey().equals(clave)) fin(c); }
    private static void fin(Context c) { clave = de = ""; si = no = null; timbre(c, false); Motor m = Motor.actual(); if (m != null) m.evento("llamadaFin", ""); }
    @SuppressWarnings("deprecation") private static PendingIntent pi(Bundle e, String k) { Object o = e.getParcelable(k); return o instanceof PendingIntent p ? p : null; }
    private static void manda(Context c, PendingIntent p) throws IOException {
        try {
            if (Build.VERSION.SDK_INT >= 34) p.send(c, 0, null, null, null, null, ActivityOptions.makeBasic().setPendingIntentBackgroundActivityStartMode(ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED).toBundle());
            else p.send();
        } catch (PendingIntent.CanceledException e) { throw new IOException("Esa llamada ya terminó."); }
    }
    /** El timbre se calla mientras pregunta, si la persona dio «No molestar y silencio». */
    private static void timbre(Context c, boolean calla) {
        if (calla == callado || !c.getSystemService(NotificationManager.class).isNotificationPolicyAccessGranted()) return;
        try { c.getSystemService(AudioManager.class).adjustStreamVolume(AudioManager.STREAM_RING, calla ? AudioManager.ADJUST_MUTE : AudioManager.ADJUST_UNMUTE, 0); callado = calla; } catch (SecurityException e) { /* sigue sonando */ }
    }
    @SuppressLint("MissingPermission") @SuppressWarnings("deprecation")      // «puede» lo comprueba
    static Object hace(Motor c, String haz) throws IOException {
        boolean puede = c.checkSelfPermission(Manifest.permission.ANSWER_PHONE_CALLS) == PackageManager.PERMISSION_GRANTED;
        TelecomManager tm = c.getSystemService(TelecomManager.class);
        switch (haz) {
            case "calla": timbre(c, true); return true;
            case "suena": timbre(c, false); return true;
            case "contesta": timbre(c, false); if (si != null) manda(c, si); else if (puede) tm.acceptRingingCall(); else throw new IOException("No hay una llamada entrando."); return true;
            case "rechaza": timbre(c, false); if (no != null) manda(c, no); else if (puede && Build.VERSION.SDK_INT >= 28) tm.endCall(); else throw new IOException("No hay una llamada entrando."); return true;
            case "cuelga": if (cuelga != null) { PendingIntent p = cuelga; cuelga = null; manda(c, p); return true; } if (puede && Build.VERSION.SDK_INT >= 28 && tm.endCall()) return true; throw new IOException("No hay una llamada en curso que pueda colgar.");
            default: throw new IOException("No sé hacer eso con las llamadas.");
        }
    }
    private Copiloto() { }
}
