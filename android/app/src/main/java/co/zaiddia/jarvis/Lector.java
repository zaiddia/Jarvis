package co.zaiddia.jarvis;

import android.app.Notification;
import android.app.PendingIntent;
import android.app.RemoteInput;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.MediaMetadata;
import android.media.session.MediaController;
import android.media.session.MediaSessionManager;
import android.media.session.PlaybackState;
import android.os.Bundle;
import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.regex.Pattern;

/** Las notificaciones que llegan, para leerlas y responderlas por voz. Solo viven en la memoria: no se guardan ni se mandan a ningún lado por su cuenta. */
public final class Lector extends NotificationListenerService {
    private static final Pattern CHAT = Pattern.compile("whatsapp|telegram|orca|messaging|mms|signal|discord|instagram|teams|\\.gm$|outlook");
    private static final Pattern CODIGO = Pattern.compile("(?i)\\b(c[oó]digo|code|otp|clave|token|pin|verificaci[oó]n|verification)\\b"), CIFRAS = Pattern.compile("\\b\\d[\\d\\- ]{2,10}\\d\\b");
    private static final LinkedHashMap<String, Nota> notas = new LinkedHashMap<>();
    private static volatile Lector yo;

    private static final class Nota { String id, app, paquete, de, texto; long t; boolean chat; Notification.Action resp; RemoteInput[] campos; }

    static ComponentName soy(Context c) { return new ComponentName(c, Lector.class); }
    static boolean permitido(Context c) {
        String s = android.provider.Settings.Secure.getString(c.getContentResolver(), "enabled_notification_listeners");
        return s != null && s.contains(soy(c).flattenToString());
    }
    /** Los códigos de verificación nunca se leen en voz alta ni pasan a la IA. */
    static String tapa(String t) { return CODIGO.matcher(t).find() ? CIFRAS.matcher(t).replaceAll("(código oculto)") : t; }

    @Override public void onListenerConnected() { yo = this; StatusBarNotification[] l = getActiveNotifications(); if (l != null) for (StatusBarNotification s : l) anota(s); }
    @Override public void onListenerDisconnected() { yo = null; }

    @Override public void onNotificationPosted(StatusBarNotification s) {
        if (s.getNotification() != null && Notification.CATEGORY_CALL.equals(s.getNotification().category)) { Copiloto.llamada(this, s); return; }
        Nota n = anota(s);
        Motor m = Motor.actual();
        if (n != null && n.chat && Copiloto.conduce && m != null && m.lista && !Grabadora.grabando()) {      // manejando: lo lee y pregunta si responder
            try { m.js("Jv.evento('mensaje'," + new JSONObject().put("id", n.id).put("de", n.de).put("app", n.app).put("texto", n.texto).put("resp", n.resp != null) + ")"); } catch (JSONException e) { /* sin datos */ }
            return;
        }
        if (n == null || !n.chat || !(Despierto.quiere(this, "leer") || Copiloto.conduce) || Grabadora.grabando() || EnVivo.activo()) return;
        Voz.decir(this, n.de + " te escribió por " + n.app + ": " + (n.texto.length() > 240 ? n.texto.substring(0, 240) + ", y sigue." : n.texto));
    }

    @Override public void onNotificationRemoved(StatusBarNotification s) { Copiloto.seFue(this, s); }

    private Nota anota(StatusBarNotification s) {
        Notification x = s.getNotification();
        if (x == null || s.getPackageName().equals(getPackageName()) || s.isOngoing() || (x.flags & Notification.FLAG_GROUP_SUMMARY) != 0 || Notification.CATEGORY_TRANSPORT.equals(x.category)) return null;
        Bundle e = x.extras;
        CharSequence de = e.getCharSequence(Notification.EXTRA_TITLE), tx = e.getCharSequence(Notification.EXTRA_BIG_TEXT);
        if (tx == null) tx = e.getCharSequence(Notification.EXTRA_TEXT);
        android.os.Parcelable[] ms = e.getParcelableArray(Notification.EXTRA_MESSAGES);
        if (ms != null && ms.length > 0 && ms[ms.length - 1] instanceof Bundle u && u.getCharSequence("text") != null) tx = u.getCharSequence("text");
        if (de == null || tx == null || tx.toString().trim().isEmpty()) return null;
        Nota n = new Nota();
        n.id = s.getKey();
        n.paquete = s.getPackageName();
        n.t = s.getPostTime();
        n.de = de.toString().replaceAll("\\s*\\(\\d+[^)]*\\)\\s*:?\\s*$", "").trim();
        n.texto = tapa(tx.toString().trim());
        n.chat = Notification.CATEGORY_MESSAGE.equals(x.category) || CHAT.matcher(n.paquete).find();
        try { n.app = String.valueOf(getPackageManager().getApplicationLabel(getPackageManager().getApplicationInfo(n.paquete, 0))); } catch (PackageManager.NameNotFoundException z) { n.app = n.paquete; }
        if (x.actions != null) for (Notification.Action a : x.actions) {
            RemoteInput[] r = a.getRemoteInputs();
            if (r != null) for (RemoteInput q : r) if (q.getAllowFreeFormInput()) { n.resp = a; n.campos = r; }
        }
        synchronized (notas) {
            Nota v = notas.remove(n.id);
            boolean igual = v != null && v.texto.equals(n.texto) && v.de.equals(n.de);
            notas.put(n.id, n);
            while (notas.size() > 60) notas.remove(notas.keySet().iterator().next());
            return igual ? null : n;
        }
    }

    static JSONArray lista(Context c) throws JSONException, IOException {
        if (!permitido(c)) throw new IOException("Para leer tus mensajes, dale a Jarvis el «Acceso a notificaciones» en Ajustes › Poderes del teléfono.");
        List<Nota> l;
        synchronized (notas) { l = new ArrayList<>(notas.values()); }
        JSONArray r = new JSONArray();
        for (int i = l.size() - 1; i >= 0; i--) {
            Nota n = l.get(i);
            r.put(new JSONObject().put("id", n.id).put("app", n.app).put("paquete", n.paquete).put("de", n.de).put("texto", n.texto).put("t", n.t).put("chat", n.chat).put("resp", n.resp != null));
        }
        return r;
    }

    /** Escribe la respuesta por el mismo botón «Responder» de la notificación. Quien confirma es la persona, en la página. */
    static void responder(Context c, String id, String texto) throws IOException {
        Nota n;
        synchronized (notas) { n = notas.get(id); }
        if (n == null || n.resp == null) throw new IOException("Esa notificación ya no se puede responder desde aquí.");
        Intent i = new Intent();
        Bundle b = new Bundle();
        for (RemoteInput r : n.campos) b.putCharSequence(r.getResultKey(), texto);
        RemoteInput.addResultsToIntent(n.campos, i, b);
        try { n.resp.actionIntent.send(c, 0, i); } catch (PendingIntent.CanceledException e) { throw new IOException(n.app + " ya cerró esa conversación. Ábrela y responde allá."); }
    }

    // ------------------------------------------------------------------ lo que está sonando
    private static MediaController musica(Context c) throws IOException {
        if (!permitido(c)) throw new IOException("Para saber qué suena, dale a Jarvis el «Acceso a notificaciones» en Ajustes › Poderes del teléfono.");
        List<MediaController> l = c.getSystemService(MediaSessionManager.class).getActiveSessions(soy(c));
        for (MediaController m : l) { PlaybackState p = m.getPlaybackState(); if (p != null && p.getState() == PlaybackState.STATE_PLAYING) return m; }
        return l.isEmpty() ? null : l.get(0);
    }
    static JSONObject suena(Context c) throws IOException, JSONException {
        MediaController m = musica(c);
        if (m == null) return new JSONObject().put("hay", false);
        MediaMetadata d = m.getMetadata();
        PlaybackState p = m.getPlaybackState();
        String t = d == null ? null : d.getString(MediaMetadata.METADATA_KEY_TITLE), a = d == null ? null : d.getString(MediaMetadata.METADATA_KEY_ARTIST);
        return new JSONObject().put("hay", t != null).put("titulo", t == null ? "" : t).put("artista", a == null ? "" : a).put("sonando", p != null && p.getState() == PlaybackState.STATE_PLAYING);
    }
}
