package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioDeviceInfo;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRecord;
import android.media.AudioTrack;
import android.media.MediaRecorder;
import android.media.audiofx.AcousticEchoCanceler;
import android.media.audiofx.NoiseSuppressor;
import android.os.Build;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

/** Conversación de voz a voz con Gemini: se le puede interrumpir y usa las mismas órdenes de la app. La clave no sale de la parte nativa. */
final class EnVivo {
    private static final String HOST = "generativelanguage.googleapis.com", RUTA = "/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key=";
    private static volatile EnVivo yo;

    private final Motor m;
    private final String claves, voz, sistema, aparte;
    private String clave;
    private final JSONArray modelos, funciones;
    private final java.util.ArrayDeque<byte[]> antes = new java.util.ArrayDeque<>();      // lo que se dijo mientras conectaba
    private final Puerta puerta = new Puerta();
    private int cual;
    private boolean basico;
    private static String mango = "", mangoDe = "";            // para seguir la misma conversación después de un descanso
    private static long mangoT;
    private final BlockingQueue<byte[]> cola = new LinkedBlockingQueue<>();
    private volatile boolean sigue = true, mudo, suena, ignora;
    private volatile Ws ws;
    private volatile AudioTrack pista;
    private String retoma = "";
    private volatile boolean bocina;

    private EnVivo(Motor m, String clave, JSONObject d) throws JSONException {
        this.m = m;
        claves = clave;
        this.clave = Llaves.activa(claves, System.currentTimeMillis());
        modelos = d.getJSONArray("modelos");
        funciones = d.getJSONArray("funciones");
        voz = d.optString("voz", "Charon");
        sistema = d.getString("sistema");
        aparte = d.optString("aparte");                     // el intérprete no sigue la conversación de siempre
        if (!mango.isEmpty() && mangoDe.equals(modelos.getString(0) + voz + clave.hashCode() + aparte) && System.currentTimeMillis() - mangoT < 90 * 60_000) retoma = mango;
        byte[] u = Oido.tomaUltimo();
        if (u != null) antes.add(u);
    }
    /** Lo interrumpen con un toque. */
    static void calle() { EnVivo v = yo; if (v != null) { v.ignora = true; v.calla(); } }
    /** La próxima conversación empieza de cero. */
    static void olvida() { mango = ""; }

    static boolean activo() { return yo != null; }

    static synchronized void empieza(Motor m, String clave, JSONObject d) throws JSONException, IOException {
        if (yo != null) throw new IOException("Ya estamos conversando en vivo.");
        if (Grabadora.grabando()) throw new IOException("Estoy grabando. Termina la grabación y conversamos.");
        EnVivo v = new EnVivo(m, clave, d);
        yo = v;
        Oido.pausa("vivo");
        m.runOnUiThread(() -> Despierto.enVivo(m, true));
        new Thread(v::corre, "vivo").start();
    }
    static void termina(String por) {
        EnVivo v = yo;
        if (v == null) return;
        v.sigue = false;
        Ws w = v.ws;
        if (w != null) w.close();
        v.cola.clear();
    }
    static boolean mudo(boolean si) { EnVivo v = yo; if (v != null) v.mudo = si; return v != null; }
    static void texto(String t) throws IOException, JSONException { manda(new JSONObject().put("realtimeInput", new JSONObject().put("text", t))); }
    /** Algo que debe saber sin contestarlo. */
    static void contexto(String t) throws IOException, JSONException { manda(new JSONObject().put("clientContent", new JSONObject().put("turns", new JSONArray().put(new JSONObject().put("role", "user").put("parts", new JSONArray().put(new JSONObject().put("text", t))))).put("turnComplete", false))); }
    static void imagen(String dataUrl) throws IOException, JSONException {
        manda(new JSONObject().put("realtimeInput", new JSONObject().put("video", new JSONObject().put("data", dataUrl.substring(dataUrl.indexOf(',') + 1)).put("mimeType", "image/jpeg"))));
    }
    static void respuesta(String id, String nombre, String t) throws IOException, JSONException {
        manda(new JSONObject().put("toolResponse", new JSONObject().put("functionResponses", new JSONArray().put(new JSONObject().put("id", id).put("name", nombre).put("response", new JSONObject().put("result", t))))));
    }
    private static void manda(JSONObject j) throws IOException { EnVivo v = yo; Ws w = v == null ? null : v.ws; if (w == null) throw new IOException("La conversación en vivo ya terminó."); w.texto(j.toString()); }

    private JSONObject saludo() throws JSONException {
        JSONObject g = new JSONObject().put("responseModalities", new JSONArray().put("AUDIO")).put("speechConfig", new JSONObject().put("voiceConfig", new JSONObject().put("prebuiltVoiceConfig", new JSONObject().put("voiceName", voz))));
        JSONObject s = new JSONObject().put("model", "models/" + modelos.getString(cual)).put("generationConfig", g)
                .put("systemInstruction", new JSONObject().put("parts", new JSONArray().put(new JSONObject().put("text", sistema))))
                .put("inputAudioTranscription", new JSONObject()).put("outputAudioTranscription", new JSONObject());
        if (funciones.length() > 0) s.put("tools", new JSONArray().put(new JSONObject().put("functionDeclarations", funciones)));
        if (!basico) {                                       // afinado: oye el comienzo enseguida y contesta medio segundo después de que uno calla
            s.put("realtimeInputConfig", new JSONObject().put("activityHandling", "START_OF_ACTIVITY_INTERRUPTS").put("automaticActivityDetection", new JSONObject()
                    .put("startOfSpeechSensitivity", "START_SENSITIVITY_HIGH").put("endOfSpeechSensitivity", "END_SENSITIVITY_HIGH").put("prefixPaddingMs", 60).put("silenceDurationMs", 520)));
            s.put("contextWindowCompression", new JSONObject().put("slidingWindow", new JSONObject()));
            s.put("sessionResumption", retoma.isEmpty() ? new JSONObject() : new JSONObject().put("handle", retoma));
        }
        return new JSONObject().put("setup", s);
    }

    private void di(String que, String t) { m.evento("vivo", que + "|" + t); }

    /** La espera que corresponde antes de volver a intentar, o -1 si no vale la pena. Va probando: sin el recuerdo anterior, lo básico y el modelo que sigue. */
    private int arregla(String por, int veces) {
        String t = por.toLowerCase(java.util.Locale.ROOT);
        int culpa = Llaves.culpa(0, por);
        if (culpa == 0 && t.contains("clave no sirve")) culpa = 2;
        if (culpa > 0) {                                     // otra clave guardada; la conversación anterior era de esta, así que empieza con lo último que hablaron
            boolean otra = Llaves.castiga(claves, clave, culpa, System.currentTimeMillis());
            if (otra) { clave = Llaves.activa(claves, System.currentTimeMillis()); retoma = mango = ""; cual = 0; basico = false; return 30; }
        }
        if (t.contains("api key") || t.contains("api_key") || t.contains("clave") || t.contains("unauth")) return -1;
        if (veces > 20) return -1;
        boolean cupo = t.contains("quota") || t.contains("exhausted") || t.contains("rate limit"), modelo = t.contains("not found") || t.contains("not supported") || t.contains("not available");
        if (!cupo && !modelo && !retoma.isEmpty()) { retoma = mango = ""; return 50; }
        if (!cupo && !modelo && !basico && (t.contains("invalid") || t.contains("unknown name") || t.contains("argument"))) { basico = true; return 50; }
        if (cupo || modelo || veces >= 2) { if (cual + 1 >= modelos.length()) return -1; cual++; basico = false; return 50; }
        return 600 * veces;
    }

    private void corre() {
        String fin = "";
        AudioManager am = m.getSystemService(AudioManager.class);
        int modo = am.getMode();
        Thread oye = null, habla = null;
        try {
            altavoz(am, true);
            habla = new Thread(this::parlante, "vivo-habla");
            oye = new Thread(this::microfono, "vivo-oye");    // oye desde ya: lo dicho mientras conecta no se pierde
            oye.start();
            habla.start();
            int veces = 0;
            while (sigue) {
                long ini = System.currentTimeMillis();
                boolean entro = false;
                try (Ws w = new Ws(HOST, 443, RUTA + java.net.URLEncoder.encode(clave, "UTF-8"), true)) {
                    w.texto(saludo().toString());
                    String r = w.recibe();
                    if (r == null) throw new IOException(w.motivo.isEmpty() ? "No aceptó la conversación en vivo." : w.motivo);
                    if (!new JSONObject(r).has("setupComplete")) throw new IOException("No aceptó la conversación en vivo.");
                    entro = true;
                    synchronized (antes) { while (!antes.isEmpty()) audio(w, antes.poll()); ws = w; }
                    di("listo", modelos.getString(cual));
                    while (sigue && (r = w.recibe()) != null) atiende(new JSONObject(r));
                    if (sigue) fin = w.motivo;
                } catch (IOException e) {
                    fin = e instanceof java.net.UnknownHostException ? "Sin internet." : e.getMessage() == null ? "Se cortó la conversación." : e.getMessage();
                } finally { ws = null; }
                if (!sigue) break;
                if (entro && System.currentTimeMillis() - ini > 20000) veces = 0;      // las sesiones duran unos 10 minutos: se retoman solas
                veces++;
                int ms = entro && !retoma.isEmpty() && veces == 1 ? 20 : arregla(fin, veces);
                if (ms < 0 || fin.equals("Sin internet.")) break;
                di("retoma", "");
                Thread.sleep(ms);
            }
        } catch (InterruptedException | JSONException | RuntimeException e) {
            fin = "Se cortó la conversación en vivo.";
        } finally {
            boolean quiso = !sigue;
            sigue = false;
            if (oye != null) oye.interrupt();
            if (habla != null) habla.interrupt();
            altavoz(am, false);
            am.setMode(modo);
            yo = null;
            Oido.sigue("vivo");
            Oido.sigue("llamada");
            di("fin", quiso ? "" : fin.isEmpty() ? "Se cortó la conversación en vivo." : fin);
            m.runOnUiThread(() -> Despierto.enVivo(m, false));
        }
    }
    private static void audio(Ws w, byte[] b) throws IOException { w.texto("{\"realtimeInput\":{\"audio\":{\"data\":\"" + Base64.encodeToString(b, Base64.NO_WRAP) + "\",\"mimeType\":\"audio/pcm;rate=16000\"}}}"); }

    private void atiende(JSONObject j) throws JSONException {
        JSONObject c = j.optJSONObject("serverContent");
        if (c != null) {
            if (c.optBoolean("interrupted")) { ignora = false; calla(); }
            JSONObject x = c.optJSONObject("inputTranscription"), y = c.optJSONObject("outputTranscription"), t = c.optJSONObject("modelTurn");
            if (x != null && !x.optString("text").isEmpty()) di("yo", x.optString("text"));
            if (y != null && !y.optString("text").isEmpty()) di("jarvis", y.optString("text"));
            JSONArray p = t == null ? null : t.optJSONArray("parts");
            if (p != null) for (int i = 0; i < p.length(); i++) {
                JSONObject a = p.getJSONObject(i).optJSONObject("inlineData");
                if (a != null && !ignora && !a.optString("data").isEmpty()) { cola.add(Base64.decode(a.getString("data"), Base64.DEFAULT)); suena = true; }
            }
            if (c.optBoolean("turnComplete")) { ignora = false; cola.add(new byte[0]); di("turno", ""); }
        }
        JSONObject u = j.optJSONObject("sessionResumptionUpdate"), q = j.optJSONObject("toolCall");
        if (u != null && u.optBoolean("resumable") && !u.optString("newHandle").isEmpty()) { retoma = mango = u.optString("newHandle"); mangoDe = modelos.getString(0) + voz + clave.hashCode() + aparte; mangoT = System.currentTimeMillis(); }
        JSONArray f = q == null ? null : q.optJSONArray("functionCalls");
        if (f != null) for (int i = 0; i < f.length(); i++) {
            JSONObject o = f.getJSONObject(i), a = o.optJSONObject("args");
            m.js("Jv.evento('vivoOrden'," + new JSONObject().put("id", o.optString("id")).put("nombre", o.optString("name")).put("args", a == null ? new JSONObject() : a) + ")");
        }
    }
    private void calla() {
        cola.clear();
        suena = false;
        AudioTrack p = pista;
        if (p != null) try { p.pause(); p.flush(); p.play(); } catch (IllegalStateException e) { /* ya terminó */ }
        di("oye", "");
    }

    /** Con audífonos suena por ellos; si no, por el altavoz, con cancelación de eco para poder interrumpirlo. */
    private void altavoz(AudioManager am, boolean on) {
        boolean aud = false;
        for (AudioDeviceInfo d : am.getDevices(AudioManager.GET_DEVICES_OUTPUTS)) { int t = d.getType(); aud |= t == AudioDeviceInfo.TYPE_WIRED_HEADPHONES || t == AudioDeviceInfo.TYPE_WIRED_HEADSET || t == AudioDeviceInfo.TYPE_BLUETOOTH_A2DP || t == AudioDeviceInfo.TYPE_BLUETOOTH_SCO || t == AudioDeviceInfo.TYPE_USB_HEADSET || (Build.VERSION.SDK_INT >= 31 && t == AudioDeviceInfo.TYPE_BLE_HEADSET); }
        bocina = !aud;
        if (!on) { if (Build.VERSION.SDK_INT >= 31) am.clearCommunicationDevice(); else porBocina(am, false); return; }
        if (aud) return;
        am.setMode(AudioManager.MODE_IN_COMMUNICATION);
        if (Build.VERSION.SDK_INT >= 31) { for (AudioDeviceInfo d : am.getAvailableCommunicationDevices()) if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER) { am.setCommunicationDevice(d); break; } }
        else porBocina(am, true);
    }
    @SuppressWarnings("deprecation") private static void porBocina(AudioManager am, boolean on) { am.setSpeakerphoneOn(on); }

    @SuppressLint("MissingPermission")                    // el permiso lo exige Puente antes de empezar
    private void microfono() {
        int n = Math.max(AudioRecord.getMinBufferSize(16000, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT), 6400);
        AudioRecord r = new AudioRecord(MediaRecorder.AudioSource.VOICE_COMMUNICATION, 16000, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, n);
        AcousticEchoCanceler ec = null;
        NoiseSuppressor ru = null;
        try {
            if (r.getState() != AudioRecord.STATE_INITIALIZED) { di("aviso", "No pude abrir el micrófono: ciérralo en la otra aplicación."); return; }
            if (AcousticEchoCanceler.isAvailable() && (ec = AcousticEchoCanceler.create(r.getAudioSessionId())) != null) ec.setEnabled(true);
            if (NoiseSuppressor.isAvailable() && (ru = NoiseSuppressor.create(r.getAudioSessionId())) != null) ru.setEnabled(true);
            r.startRecording();
            byte[] b = new byte[1920];                    // 60 ms
            int vez = 0;
            boolean sonaba = false;
            while (sigue) {
                int k = r.read(b, 0, b.length);
                if (k <= 0) break;
                if (vez++ % 2 == 0 && !suena) di("nivel", String.valueOf(mudo ? 0 : nivel(b, k)));
                if (mudo) continue;
                byte[] x = java.util.Arrays.copyOf(b, k);
                if (sonaba != suena) { sonaba = suena; puerta.reinicia(); }
                byte[][] va = suena && bocina ? puerta.pasa(x, 60) : new byte[][]{x};
                synchronized (antes) {
                    Ws w = ws;
                    if (w == null) { antes.add(x); while (antes.size() > 200) antes.poll(); continue; }      // hasta 12 segundos
                    try { for (byte[] y : va) audio(w, y); } catch (IOException e) { /* se está reconectando */ }
                }
            }
        } catch (IllegalStateException e) { di("aviso", "El micrófono se cerró."); } finally { if (ec != null) ec.release(); if (ru != null) ru.release(); r.release(); }
    }
    static int nivel(byte[] b, int n) {
        long s = 0;
        for (int i = 0; i + 1 < n; i += 8) { int v = (short) (b[i] & 255 | b[i + 1] << 8); s += Math.abs(v); }
        return (int) Math.min(100, s / Math.max(1, n / 8) / 60);
    }

    private void parlante() {
        boolean com = m.getSystemService(AudioManager.class).getMode() == AudioManager.MODE_IN_COMMUNICATION;
        AudioTrack t = new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder().setUsage(com ? AudioAttributes.USAGE_VOICE_COMMUNICATION : AudioAttributes.USAGE_ASSISTANT).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                .setAudioFormat(new AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(24000).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
                .setBufferSizeInBytes(Math.max(AudioTrack.getMinBufferSize(24000, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT), 9600)).setTransferMode(AudioTrack.MODE_STREAM).build();
        pista = t;
        try {
            t.play();
            while (sigue) {
                byte[] b = cola.poll(500, TimeUnit.MILLISECONDS);
                if (b == null) continue;
                if (b.length == 0) { Thread.sleep(180); if (cola.isEmpty()) { suena = false; di("oye", ""); } continue; }
                for (int i = 0; i < b.length && sigue && suena; i += 2400) { int k = Math.min(2400, b.length - i); byte[] z = java.util.Arrays.copyOfRange(b, i, i + k); di("habla", String.valueOf(nivel(z, k))); t.write(z, 0, k); }
            }
        } catch (InterruptedException | IllegalStateException e) { /* terminó */ } finally { pista = null; t.release(); }
    }
}
