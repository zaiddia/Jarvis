package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.content.Context;
import android.content.ContextWrapper;
import android.content.Intent;
import android.content.MutableContextWrapper;
import android.graphics.Color;
import android.os.Handler;
import android.os.Looper;
import android.view.ViewGroup;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.util.Collections;
import java.util.Map;

/**
 * La página de Jarvis, una sola para todo: se ve en la app o en el panel de la burbuja, y sigue viva (sin verse) mientras
 * «siempre despierto» esté encendido. Así lo que se pide desde cualquier parte usa los mismos datos y las mismas habilidades.
 */
final class Motor extends ContextWrapper {
    static final String CASA = "https://jarvis.local/";
    private static final Map<String, String> TIPOS = Map.of("html", "text/html", "js", "text/javascript", "css", "text/css", "txt", "text/plain", "glb", "model/gltf-binary", "json", "application/json");
    @SuppressLint("StaticFieldLeak")                     // guarda el contexto de la aplicación, no el de una pantalla
    private static Motor uno;

    private final Handler mano = new Handler(Looper.getMainLooper());
    private final MutableContextWrapper base;
    private WebView web;
    final Puente puente;
    private MainActivity act;
    boolean lista;
    volatile boolean ojos;

    /** Siempre en el hilo principal. */
    static Motor de(Context c) { if (uno == null) uno = new Motor(c.getApplicationContext()); return uno; }
    static Motor actual() { return uno; }

    @SuppressLint("SetJavaScriptEnabled")
    private Motor(Context app) {
        super(app);
        Red.app = app;
        base = new MutableContextWrapper(app);
        web = new WebView(base);
        web.setBackgroundColor(Color.rgb(7, 10, 20));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG);
        puente = new Puente(this, new Caja(this));
        web.addJavascriptInterface(puente, "Android");
        web.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest r) {      // solo la cámara, solo para «ojos en vivo» y solo después de pedirla; el micrófono lo maneja la parte nativa
                String[] q = r.getResources();
                if (ojos && q.length == 1 && PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(q[0]) && (r.getOrigin() + "/").startsWith(CASA.substring(0, CASA.length() - 1))) r.grant(q); else r.deny();
            }
        });
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                String u = r.getUrl().toString();
                if (!u.startsWith(CASA)) return Ciudad.sirve(Motor.this, u);
                String p = String.valueOf(r.getUrl().getPath()).substring(1);
                String t = TIPOS.get(p.substring(p.lastIndexOf('.') + 1));
                try {
                    if (t == null || p.contains("..")) throw new IOException();
                    return new WebResourceResponse(t, "utf-8", 200, "OK", Collections.singletonMap("Cache-Control", "no-store"), getAssets().open(p));
                } catch (IOException e) {
                    return new WebResourceResponse("text/plain", "utf-8", 404, "No", Collections.emptyMap(), new ByteArrayInputStream(new byte[0]));
                }
            }
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return !r.getUrl().toString().startsWith(CASA); }   // la app nunca sale de sus páginas
            @Override public void onPageFinished(WebView v, String u) { lista = true; }
        });
    }

    void carga() { if (web.getUrl() == null) web.loadUrl(CASA + "index.html"); }

    /** La pone en una pantalla (o en el panel de la burbuja, con «a» vacía). */
    void mostrar(ViewGroup marco, MainActivity a) {
        ViewGroup p = (ViewGroup) web.getParent();
        if (p == marco) { act = a == null ? act : a; return; }
        if (p != null) p.removeView(web);
        base.setBaseContext(a == null ? getApplicationContext() : a);
        if (a != null) act = a;
        marco.addView(web, 0, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        web.requestFocus();
    }
    void soltar(ViewGroup marco) {
        if (web != null && web.getParent() == marco) { marco.removeView(web); base.setBaseContext(getApplicationContext()); }
    }

    MainActivity pantalla() { MainActivity a = act; return a != null && a.visible ? a : null; }
    MainActivity tarea() { return act; }
    void entra(MainActivity a) { act = a; }
    void sale(MainActivity a) {
        if (act != a) return;
        act = null;
        siSobra();
    }
    /** Sin pantalla y sin «siempre despierto», se cierra del todo. */
    void siSobra() {
        if (act != null || uno != this || Despierto.vivo() || Asistente.abierto() || Teclado.espera()) return;
        puente.cerrar();
        WebView w = web;
        web = null;
        if (w.getParent() != null) ((ViewGroup) w.getParent()).removeView(w);
        w.destroy();
        if (uno == this) uno = null;
    }

    void runOnUiThread(Runnable r) { if (Looper.myLooper() == Looper.getMainLooper()) r.run(); else mano.post(r); }
    void luego(Runnable r, long ms) { mano.postDelayed(r, ms); }
    void js(String s) { runOnUiThread(() -> { if (web != null) web.evaluateJavascript(s.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"), null); }); }
    /** Un evento que espera a que la página termine de abrir (cuando Jarvis estaba cerrado). */
    void eventoListo(String n, String d, int veces) {
        runOnUiThread(() -> {
            if (web == null) return;
            web.evaluateJavascript("!!(window.Jv&&Jv.app&&document.body.dataset.listo)", r -> { if ("true".equals(r)) evento(n, d); else if (veces > 0) luego(() -> eventoListo(n, d, veces - 1), 250); });
        });
    }
    void evento(String n, String d) { js("window.Jv&&Jv.evento&&Jv.evento(" + JSONObject.quote(n) + "," + JSONObject.quote(d) + ")"); }

    @Override public void startActivity(Intent i) {
        MainActivity a = pantalla();
        if (a != null) { a.startActivity(i); return; }
        if (Asistente.abierto()) { runOnUiThread(() -> { if (!Asistente.lanza(i)) super.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }); return; }
        super.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        runOnUiThread(Burbuja::cierraPanel);              // lo que se abrió queda a la vista
    }
}
