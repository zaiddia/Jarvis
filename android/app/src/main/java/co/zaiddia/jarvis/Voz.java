package co.zaiddia.jarvis;

import android.content.Context;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;

import java.util.ArrayList;
import java.util.Locale;

/** Oír y hablar, con los servicios de voz del teléfono. Todo corre en el hilo principal. */
final class Voz {
    interface Oye { void evento(String nombre, String dato); }

    private final Motor a;
    private volatile AudioTrack pista;
    private float tono = 1, ritmo = 1;
    private final Oye oye;
    private SpeechRecognizer sr;
    private TextToSpeech tts;
    private boolean listo, fallo;
    private String pendiente;
    private int n;

    Voz(Motor a, Oye oye) { this.a = a; this.oye = oye; }

    void tono(float t, float r) { tono = t; ritmo = r; }

    /** Con internet usa la voz de Google; sin internet (o si se pide), el oído propio, si ya se bajó. */
    void escuchar(boolean sinRed) {
        Oido.pausa("voz");
        if (Oido.listo(a) && (sinRed || !SpeechRecognizer.isRecognitionAvailable(a))) { propio(); return; }
        if (!SpeechRecognizer.isRecognitionAvailable(a)) {
            Oido.sigue("voz");
            oye.evento("noOido", "Este celular no tiene reconocimiento de voz. Instala o actualiza la app de Google.");
            return;
        }
        dejarDeEscuchar();
        Oido.pausa("voz");
        sr = SpeechRecognizer.createSpeechRecognizer(a);
        sr.setRecognitionListener(new RecognitionListener() {
            @Override public void onPartialResults(Bundle b) { String s = primero(b); if (!s.isEmpty()) oye.evento("parcial", s); }
            @Override public void onResults(Bundle b) { String s = primero(b); Oido.sigue("voz"); Oido.sigue("llamada"); oye.evento("oido", s); }
            @Override public void onError(int e) {
                if ((e == SpeechRecognizer.ERROR_NETWORK || e == SpeechRecognizer.ERROR_NETWORK_TIMEOUT || e == SpeechRecognizer.ERROR_SERVER) && Oido.listo(a)) { dejarDeEscuchar(); propio(); return; }
                Oido.sigue("voz");
                Oido.sigue("llamada");
                String m = e == SpeechRecognizer.ERROR_NO_MATCH || e == SpeechRecognizer.ERROR_SPEECH_TIMEOUT || e == SpeechRecognizer.ERROR_CLIENT ? ""
                        : e == SpeechRecognizer.ERROR_NETWORK || e == SpeechRecognizer.ERROR_NETWORK_TIMEOUT ? "Sin internet no pude entender la voz. Escríbelo."
                        : e == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS ? "La app de voz del celular no tiene permiso de micrófono."
                        : "No pude oírte esta vez. Inténtalo de nuevo.";
                oye.evento("noOido", m);
            }
            @Override public void onReadyForSpeech(Bundle b) { }
            @Override public void onBeginningOfSpeech() { }
            @Override public void onRmsChanged(float v) { }
            @Override public void onBufferReceived(byte[] b) { }
            @Override public void onEndOfSpeech() { }
            @Override public void onEvent(int t, Bundle b) { }
        });
        sr.startListening(new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-CO").putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true));
    }

    private void propio() {
        Oido.dictar(a, new Oido.Dictado() {
            @Override public void parcial(String t) { oye.evento("parcial", t); }
            @Override public void fin(String t) { Oido.sigue("voz"); Oido.sigue("llamada"); oye.evento(t.isEmpty() ? "noOido" : "oido", t); }
        });
    }

    private static String primero(Bundle b) {
        ArrayList<String> r = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        return r == null || r.isEmpty() || r.get(0) == null ? "" : r.get(0);
    }

    void dejarDeEscuchar() {
        if (sr != null) { sr.destroy(); sr = null; }
        Oido.dejaDictado();
    }
    void sueltaMicro() { dejarDeEscuchar(); Oido.sigue("voz"); Oido.sigue("llamada"); }

    /** El motor de voz tarda en arrancar: se prepara al abrir y no con la primera respuesta. */
    void prepara() { if (tts == null && !fallo) arranca(); }
    private final java.util.ArrayDeque<String> fila = new java.util.ArrayDeque<>();
    private int van;
    private boolean cerrado;

    /** Habla frase por frase mientras la IA sigue escribiendo. */
    void trozo(String t, boolean nuevo, boolean fin) {
        if (nuevo) { callar(); Oido.pausa("habla"); van = 0; cerrado = false; fila.clear(); prepara(); }
        if (!t.trim().isEmpty() && !fallo) { van++; if (listo) di(t); else fila.add(t); }
        if (fin) { cerrado = true; if (van <= 0) dicho(); }
    }
    private void di(String t) {
        tts.setPitch(tono);
        tts.setSpeechRate(ritmo);
        if (tts.speak(t, TextToSpeech.QUEUE_ADD, null, "c" + n + ":" + van) != TextToSpeech.SUCCESS) uno();
    }
    private void uno() { if (--van <= 0 && cerrado) dicho(); }

    void hablar(String t) {
        Oido.pausa("habla");
        if (fallo) { dicho(); return; }
        if (tts == null) { pendiente = t; arranca(); return; }
        if (!listo) { pendiente = t; return; }
        tts.setPitch(tono);
        tts.setSpeechRate(ritmo);
        if (tts.speak(t, TextToSpeech.QUEUE_FLUSH, null, "u" + (++n)) != TextToSpeech.SUCCESS) dicho();
    }
    private void arranca() {
            tts = new TextToSpeech(a, st -> a.runOnUiThread(() -> {
                if (tts == null) return;
                fallo = st != TextToSpeech.SUCCESS;
                if (!fallo) {
                    for (String l : new String[]{"es-CO", "es-US", "es-MX", "es-ES"})
                        if (tts.setLanguage(Locale.forLanguageTag(l)) >= TextToSpeech.LANG_COUNTRY_AVAILABLE) break;
                    tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                        @Override public void onStart(String id) { }
                        @Override public void onDone(String id) { fin(id); }
                        @Override public void onError(String id) { fin(id); }
                    });
                    listo = true;
                }
                String p = pendiente;
                pendiente = null;
                if (p != null) hablar(p);
                if (fallo && (van > 0 || !fila.isEmpty())) { fila.clear(); van = 0; dicho(); }
                while (!fila.isEmpty()) di(fila.poll());
            }));
    }

    private void fin(String id) { a.runOnUiThread(() -> { if (id.equals("u" + n)) dicho(); else if (id.startsWith("c" + n + ":")) uno(); }); }
    private void dicho() { Oido.sigue("habla"); oye.evento("dicho", ""); }

    void callar() {
        n++;
        pendiente = null;
        fila.clear();
        van = 0;
        if (tts != null) tts.stop();
        AudioTrack p = pista;
        pista = null;
        if (p != null) try { p.pause(); p.flush(); } catch (IllegalStateException e) { /* ya había terminado */ }
        Oido.sigue("habla");
    }

    /** Un audio PCM de 16 bits que ya viene hecho (la voz natural). Avisa «dicho» al terminar, igual que la otra. */
    void sonar(byte[] pcm, int hz) {
        Oido.pausa("habla");
        int yo = ++n;
        new Thread(() -> {
            AudioTrack t = new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANT).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                    .setAudioFormat(new AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(hz).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
                    .setBufferSizeInBytes(hz).setTransferMode(AudioTrack.MODE_STREAM).build();
            try {
                pista = t;
                t.play();
                for (int i = 0; i < pcm.length && yo == n; ) { int k = t.write(pcm, i, Math.min(4800, pcm.length - i)); if (k <= 0) break; i += k; }
                if (yo == n) { t.stop(); for (int q = 0; q < 50 && yo == n && t.getPlaybackHeadPosition() < pcm.length / 2; q++) Thread.sleep(40); }
            } catch (IllegalStateException | InterruptedException e) { /* lo callaron */ } finally { t.release(); }
            a.runOnUiThread(() -> { if (yo == n) { pista = null; dicho(); } });
        }, "voz").start();
    }

    private static TextToSpeech suelta;                    // para los avisos, aunque la app no esté abierta
    static void decir(Context c, String t) {
        TextToSpeech[] x = {null};
        if (suelta != null) { Oido.pausa("aviso"); suelta.speak(t, TextToSpeech.QUEUE_ADD, null, "a"); return; }
        x[0] = new TextToSpeech(c.getApplicationContext(), st -> {
            if (st != TextToSpeech.SUCCESS) return;
            suelta = x[0];
            suelta.setLanguage(Locale.forLanguageTag("es-US"));
            suelta.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override public void onStart(String id) { Oido.pausa("aviso"); }
                @Override public void onDone(String id) { Oido.sigue("aviso"); }
                @Override public void onError(String id) { Oido.sigue("aviso"); }
            });
            suelta.speak(t, TextToSpeech.QUEUE_ADD, null, "a");
        });
    }

    void cerrar() {
        dejarDeEscuchar();
        if (tts != null) { tts.shutdown(); tts = null; }
    }
}
