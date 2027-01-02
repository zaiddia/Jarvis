package co.zaiddia.jarvis;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.Bundle;
import android.os.RemoteException;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognitionService;
import android.speech.SpeechRecognizer;

/**
 * Android exige que el asistente del sistema traiga su propio reconocimiento de voz, y lo deja como el de todo el teléfono. Este solo le pasa el trabajo
 * al que ya había (el de Google u otro): así el dictado de las demás aplicaciones sigue igual.
 */
public final class Reconoce extends RecognitionService {
    private SpeechRecognizer sr;

    /** El reconocimiento de voz de verdad, que no sea este. null si el teléfono no tiene. */
    static ComponentName otro(Context c) {
        ComponentName d = ComponentName.unflattenFromString(String.valueOf(Settings.Secure.getString(c.getContentResolver(), "voice_recognition_service"))), r = null;
        for (ResolveInfo i : c.getPackageManager().queryIntentServices(new Intent(RecognitionService.SERVICE_INTERFACE), PackageManager.MATCH_ALL)) {
            ComponentName x = new ComponentName(i.serviceInfo.packageName, i.serviceInfo.name);
            if (x.getPackageName().equals(c.getPackageName())) continue;
            if (x.equals(d)) return x;
            if (r == null || x.getPackageName().equals("com.google.android.googlequicksearchbox")) r = x;
        }
        return r;
    }
    static boolean hay(Context c) { return otro(c) != null; }
    static SpeechRecognizer crea(Context c) { ComponentName n = otro(c); return n == null ? SpeechRecognizer.createSpeechRecognizer(c) : SpeechRecognizer.createSpeechRecognizer(c, n); }

    private interface Manda { void ya() throws RemoteException; }
    private static void da(Manda m) { try { m.ya(); } catch (RemoteException e) { /* la otra aplicación ya se cerró */ } }

    @Override protected void onStartListening(Intent i, Callback cb) {
        suelta();
        if (!hay(this)) { da(() -> cb.error(SpeechRecognizer.ERROR_CLIENT)); return; }
        sr = crea(this);
        sr.setRecognitionListener(new RecognitionListener() {
            @Override public void onReadyForSpeech(Bundle b) { da(() -> cb.readyForSpeech(b)); }
            @Override public void onBeginningOfSpeech() { da(cb::beginningOfSpeech); }
            @Override public void onRmsChanged(float v) { da(() -> cb.rmsChanged(v)); }
            @Override public void onBufferReceived(byte[] b) { da(() -> cb.bufferReceived(b)); }
            @Override public void onEndOfSpeech() { da(cb::endOfSpeech); }
            @Override public void onError(int e) { da(() -> cb.error(e)); suelta(); }
            @Override public void onResults(Bundle b) { da(() -> cb.results(b)); suelta(); }
            @Override public void onPartialResults(Bundle b) { da(() -> cb.partialResults(b)); }
            @Override public void onEvent(int t, Bundle b) { }
        });
        sr.startListening(i);
    }
    @Override protected void onStopListening(Callback cb) { if (sr != null) sr.stopListening(); }
    @Override protected void onCancel(Callback cb) { suelta(); }
    @Override public void onDestroy() { suelta(); super.onDestroy(); }
    private void suelta() { if (sr != null) { sr.destroy(); sr = null; } }
}
