package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Insets;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.util.Collections;
import java.util.Map;

public final class MainActivity extends Activity {
    private static final String CASA = "https://jarvis.local/";
    private static final Map<String, String> TIPOS = Map.of("html", "text/html", "js", "text/javascript", "css", "text/css", "txt", "text/plain");
    private WebView web;
    private Puente puente;
    private boolean lista;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(14, 17, 22));
        FrameLayout marco = new FrameLayout(this);
        marco.addView(web);
        setContentView(marco);
        if (Build.VERSION.SDK_INT >= 30) marco.setOnApplyWindowInsetsListener((v, in) -> {      // que nada quede debajo de las barras ni del teclado
            Insets s = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
            v.setPadding(s.left, s.top, s.right, s.bottom);
            return WindowInsets.CONSUMED;
        });
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG);
        puente = new Puente(this, new Caja(this));
        web.addJavascriptInterface(puente, "Android");
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                String u = r.getUrl().toString();
                if (!u.startsWith(CASA)) return null;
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
        if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, () -> evento("atras", ""));
        if (b == null) puente.lanzado = lanzado(getIntent());
        web.loadUrl(CASA + "index.html");
    }

    /** Cómo se abrió: para hablar, o con un texto compartido (que solo se escribe en la casilla, no se ejecuta). */
    private static JSONObject lanzado(Intent i) {
        try {
            if (i == null) return null;
            if (Intent.ACTION_ASSIST.equals(i.getAction())) return new JSONObject().put("hablar", true);
            CharSequence t = Intent.ACTION_SEND.equals(i.getAction()) ? i.getCharSequenceExtra(Intent.EXTRA_TEXT) : null;
            if (t != null) return new JSONObject().put("texto", t.toString().substring(0, Math.min(2000, t.length())));
        } catch (JSONException e) { /* sin datos */ }
        return null;
    }

    @Override protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        JSONObject x = lanzado(i);
        if (x != null && lista) js("Jv.evento('lanzado'," + x + ")");
    }

    void js(String s) { runOnUiThread(() -> { if (web != null) web.evaluateJavascript(s.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"), null); }); }
    void evento(String n, String d) { js("Jv.evento(" + JSONObject.quote(n) + "," + JSONObject.quote(d) + ")"); }

    @SuppressLint("GestureBackNavigation") @SuppressWarnings("deprecation")
    @Override public void onBackPressed() { evento("atras", ""); }
    @Override protected void onStop() { super.onStop(); puente.pausa(); }
    @Override protected void onActivityResult(int q, int r, Intent d) { super.onActivityResult(q, r, d); puente.resultado(q, r, d); }
    @Override public void onRequestPermissionsResult(int q, String[] p, int[] r) { super.onRequestPermissionsResult(q, p, r); puente.permisos(q); }
    @Override protected void onDestroy() { puente.cerrar(); web.destroy(); web = null; super.onDestroy(); }
}
