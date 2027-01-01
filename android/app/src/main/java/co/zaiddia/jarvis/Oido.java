package co.zaiddia.jarvis;

import android.Manifest;
import android.annotation.SuppressLint;
import android.content.Context;
import android.content.pm.PackageManager;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;

import org.json.JSONException;
import org.json.JSONObject;
import org.vosk.Model;
import org.vosk.Recognizer;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.IntConsumer;
import java.util.regex.Pattern;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/** El oído que no necesita internet (Vosk): espera la palabra «Jarvis» y, si hace falta, pasa a texto lo que se dice. Nada sale del teléfono. */
final class Oido {
    interface Oye { void llamaron(); }
    static final String MODELO = "https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip";
    private static final Pattern NOMBRE = Pattern.compile("\\bjarvis\\b");
    private static final int HZ = 16000;
    private static final Set<String> ocupado = ConcurrentHashMap.newKeySet();     // quién está usando el micrófono o hablando
    private static Model modelo;
    private static volatile Thread hilo;
    private static volatile boolean on;
    private static volatile boolean bajando;
    private static volatile byte[] ultimo;
    private static volatile long ultimoT;
    /** El segundo y medio en que lo llamaron: lo que se dijo pegado al nombre también cuenta. */
    static byte[] tomaUltimo() { byte[] u = ultimo; ultimo = null; return u != null && System.currentTimeMillis() - ultimoT < 2500 ? u : null; }

    static File carpeta(Context c) { return new File(c.getFilesDir(), "oido"); }
    static boolean listo(Context c) { return new File(carpeta(c), "am/final.mdl").exists() || new File(carpeta(c), "final.mdl").exists(); }
    static boolean bajando() { return bajando; }

    /** Baja el oído (unos 40 MB, una sola vez) y lo deja en la memoria privada de la app. */
    static void bajar(Context c, IntConsumer avance) throws IOException {
        if (listo(c)) return;
        if (bajando) throw new IOException("Ya se está bajando.");
        bajando = true;
        File zip = new File(c.getCacheDir(), "oido.zip"), tmp = new File(c.getFilesDir(), "oido.tmp");
        HttpURLConnection h = null;
        try {
            h = (HttpURLConnection) new URL(MODELO).openConnection();
            h.setConnectTimeout(15000);
            h.setReadTimeout(30000);
            if (h.getResponseCode() != 200) throw new IOException("El sitio del oído respondió " + h.getResponseCode() + ".");
            long total = h.getContentLengthLong(), va = 0;
            try (InputStream in = h.getInputStream(); OutputStream o = new FileOutputStream(zip)) {
                byte[] b = new byte[65536];
                int ult = -1;
                for (int n; (n = in.read(b)) > 0; ) {
                    o.write(b, 0, n);
                    va += n;
                    if (va > 120_000_000) throw new IOException("Ese archivo es más grande de lo que debería.");
                    int p = total > 0 ? (int) (va * 95 / total) : 0;
                    if (p != ult) avance.accept(ult = p);
                }
            }
            if (total > 0 && va != total) throw new IOException("Se cortó la descarga. Inténtalo otra vez.");
            borrar(tmp);
            abrirZip(zip, tmp);
            borrar(carpeta(c));
            if (!tmp.renameTo(carpeta(c)) || !listo(c)) throw new IOException("El oído bajó incompleto. Inténtalo otra vez.");
            avance.accept(100);
        } catch (java.net.UnknownHostException | java.net.SocketTimeoutException e) {
            throw new IOException("No pude bajarlo: revisa el internet.");
        } finally {
            bajando = false;
            if (h != null) h.disconnect();
            borrar(zip);
            borrar(tmp);
        }
    }

    /** Descomprime quitando la primera carpeta y sin dejar que nada salga de la suya. */
    static void abrirZip(File zip, File a) throws IOException {
        String raiz = a.getCanonicalPath() + File.separator;
        long todo = 0;
        try (ZipInputStream z = new ZipInputStream(new FileInputStream(zip))) {
            byte[] b = new byte[65536];
            for (ZipEntry e; (e = z.getNextEntry()) != null; ) {
                String n = e.getName().substring(e.getName().indexOf('/') + 1);
                if (n.isEmpty()) continue;
                File f = new File(a, n);
                if (!f.getCanonicalPath().startsWith(raiz)) throw new IOException("El archivo del oído no es confiable.");
                File d = e.isDirectory() ? f : f.getParentFile();
                if (d == null || (!d.isDirectory() && !d.mkdirs())) throw new IOException("No hay espacio para el oído.");
                if (e.isDirectory()) continue;
                try (OutputStream o = new FileOutputStream(f)) {
                    for (int k; (k = z.read(b)) > 0; ) { o.write(b, 0, k); if ((todo += k) > 400_000_000L) throw new IOException("El archivo del oído es demasiado grande."); }
                }
            }
        }
    }
    static void borrar(File f) {
        File[] l = f.listFiles();
        if (l != null) for (File x : l) borrar(x);
        if (f.exists() && !f.delete()) f.deleteOnExit();
    }
    static synchronized void quitar(Context c) { para(); if (modelo != null) { modelo.close(); modelo = null; } borrar(carpeta(c)); }

    private static synchronized Model modelo(Context c) throws IOException {
        if (modelo == null) modelo = new Model(carpeta(c).getPath());
        return modelo;
    }

    /** Mientras alguien tenga el micrófono (o Jarvis esté hablando), la espera se detiene y lo suelta. */
    static void pausa(String quien) { ocupado.add(quien); }
    static void sigue(String quien) { ocupado.remove(quien); }
    static boolean oyendo() { Thread t = hilo; return on && t != null && t.isAlive(); }
    static boolean esperando() { return on && ocupado.isEmpty(); }

    static synchronized void espera(Context c, Oye oye) {
        on = true;
        if (hilo != null && hilo.isAlive()) return;
        Thread t = new Thread(() -> bucle(c.getApplicationContext(), oye), "oido");
        t.setPriority(Thread.MIN_PRIORITY + 2);
        hilo = t;
        t.start();
    }
    static void para() {
        on = false;
        Thread t = hilo;
        hilo = null;
        if (t != null && t != Thread.currentThread()) { t.interrupt(); try { t.join(1500); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }
    }

    @SuppressLint("MissingPermission")                   // se comprueba justo antes de llamarlo
    private static AudioRecord mic() throws IOException {
        int n = Math.max(AudioRecord.getMinBufferSize(HZ, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT), HZ);
        AudioRecord r = new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, HZ, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, n);
        if (r.getState() != AudioRecord.STATE_INITIALIZED) { r.release(); throw new IOException("El micrófono está ocupado."); }
        r.startRecording();
        return r;
    }

    private static void bucle(Context c, Oye oye) {
        short[] b = new short[HZ / 5], anillo = new short[HZ * 8 / 5];
        while (on && hilo == Thread.currentThread()) {
            try {
                if (!ocupado.isEmpty() || !listo(c) || c.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) { Thread.sleep(250); continue; }
                AudioRecord r = mic();
                boolean si = false;
                try (Recognizer k = new Recognizer(modelo(c), HZ, "[\"jarvis\", \"oye jarvis\", \"[unk]\"]")) {
                    int segs = 0;
                    while (on && ocupado.isEmpty() && !si) {
                        int n = r.read(b, 0, b.length);
                        if (n <= 0) throw new IOException("micrófono");
                        System.arraycopy(anillo, n, anillo, 0, anillo.length - n);
                        System.arraycopy(b, 0, anillo, anillo.length - n, n);
                        boolean fin = k.acceptWaveForm(b, n);
                        boolean ve = NOMBRE.matcher(texto(fin ? k.getResult() : k.getPartialResult(), fin ? "text" : "partial")).find();
                        segs = ve ? segs + 1 : 0;
                        si = ve && (fin || segs >= 2);              // dos pedazos seguidos: menos llamadas falsas
                    }
                } finally {
                    try { r.stop(); } catch (IllegalStateException e) { /* ya estaba quieto */ }
                    r.release();
                }
                if (si) { byte[] u = new byte[anillo.length * 2]; for (int i = 0; i < anillo.length; i++) { u[2 * i] = (byte) anillo[i]; u[2 * i + 1] = (byte) (anillo[i] >> 8); } ultimo = u; ultimoT = System.currentTimeMillis(); ocupado.add("llamada"); oye.llamaron(); }
            } catch (InterruptedException e) {
                return;
            } catch (IOException | RuntimeException e) {
                try { Thread.sleep(3000); } catch (InterruptedException x) { return; }        // otra app tiene el micrófono: se reintenta
            }
        }
    }

    static String texto(String json, String campo) {
        try { return new JSONObject(json).optString(campo); } catch (JSONException e) { return ""; }
    }

    interface Dictado { void parcial(String t); void fin(String t); }
    private static volatile boolean dictando;
    static void dejaDictado() { dictando = false; }

    /** Pasa a texto una frase, sin internet. Termina al callarse, o a los 6 s si nadie habló. */
    static void dictar(Context c, Dictado d) {
        pausa("dictado");
        dictando = true;
        new Thread(() -> {
            String t = "";
            try {
                Thread.sleep(300);                                  // que la espera suelte el micrófono
                AudioRecord r = mic();
                short[] b = new short[HZ / 8];
                try (Recognizer k = new Recognizer(modelo(c), HZ)) {
                    long ini = System.currentTimeMillis();
                    while (dictando) {
                        int n = r.read(b, 0, b.length);
                        if (n <= 0) break;
                        if (k.acceptWaveForm(b, n)) { t = texto(k.getResult(), "text"); if (!t.isEmpty()) break; }
                        else { String p = texto(k.getPartialResult(), "partial"); if (!p.isEmpty()) d.parcial(p); else if (System.currentTimeMillis() - ini > 6000) break; }
                        if (System.currentTimeMillis() - ini > 30000) { t = texto(k.getFinalResult(), "text"); break; }
                    }
                } finally { r.stop(); r.release(); }
            } catch (IOException | RuntimeException | InterruptedException e) {
                t = "";
            }
            boolean vale = dictando;
            dictando = false;
            sigue("dictado");
            if (vale) d.fin(t);
        }, "dictado").start();
    }

    private Oido() { }
}
