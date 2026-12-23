package co.zaiddia.jarvis;

import android.app.Activity;
import android.content.Intent;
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

    private final Activity a;
    private final Oye oye;
    private SpeechRecognizer sr;
    private TextToSpeech tts;
    private boolean listo, fallo;
    private String pendiente;
    private int n;

    Voz(Activity a, Oye oye) { this.a = a; this.oye = oye; }

    void escuchar() {
        if (!SpeechRecognizer.isRecognitionAvailable(a)) {
            oye.evento("noOido", "Este celular no tiene reconocimiento de voz. Instala o actualiza la app de Google.");
            return;
        }
        dejarDeEscuchar();
        sr = SpeechRecognizer.createSpeechRecognizer(a);
        sr.setRecognitionListener(new RecognitionListener() {
            @Override public void onPartialResults(Bundle b) { String s = primero(b); if (!s.isEmpty()) oye.evento("parcial", s); }
            @Override public void onResults(Bundle b) { String s = primero(b); oye.evento("oido", s); }
            @Override public void onError(int e) {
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

    private static String primero(Bundle b) {
        ArrayList<String> r = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        return r == null || r.isEmpty() || r.get(0) == null ? "" : r.get(0);
    }

    void dejarDeEscuchar() {
        if (sr != null) { sr.destroy(); sr = null; }
    }

    void hablar(String t) {
        if (fallo) { oye.evento("dicho", ""); return; }
        if (tts == null) {
            pendiente = t;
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
            }));
            return;
        }
        if (!listo) { pendiente = t; return; }
        if (tts.speak(t, TextToSpeech.QUEUE_FLUSH, null, "u" + (++n)) != TextToSpeech.SUCCESS) oye.evento("dicho", "");
    }

    private void fin(String id) { a.runOnUiThread(() -> { if (id.equals("u" + n)) oye.evento("dicho", ""); }); }

    void callar() {
        n++;
        pendiente = null;
        if (tts != null) tts.stop();
    }

    void cerrar() {
        dejarDeEscuchar();
        if (tts != null) { tts.shutdown(); tts = null; }
    }
}
