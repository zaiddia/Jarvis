package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.graphics.Insets;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import org.json.JSONException;
import org.json.JSONObject;

public final class MainActivity extends Activity {
    private Motor motor;
    private FrameLayout marco;
    volatile boolean visible;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        marco = new FrameLayout(this);
        setContentView(marco);
        if (Build.VERSION.SDK_INT >= 30) marco.setOnApplyWindowInsetsListener((v, in) -> {      // que nada quede debajo de las barras ni del teclado
            Insets s = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
            v.setPadding(s.left, s.top, s.right, s.bottom);
            return WindowInsets.CONSUMED;
        });
        motor = Motor.de(this);
        motor.entra(this);
        if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, () -> motor.evento("atras", ""));
        JSONObject x = b == null ? lanzado(getIntent()) : null;
        if (x != null && motor.lista) motor.js("Jv.evento('lanzado'," + x + ")"); else if (x != null) motor.puente.lanzado = x;
        Burbuja.cierraPanel();
        motor.mostrar(marco, this);
        motor.carga();
    }

    /** Cómo se abrió: para hablar, por una rutina, o con un texto compartido (que solo se escribe en la casilla, no se ejecuta). */
    private static JSONObject lanzado(Intent i) {
        try {
            if (i == null) return null;
            if (Intent.ACTION_ASSIST.equals(i.getAction())) return new JSONObject().put("hablar", true);
            if (Avisos.RUTINA.equals(i.getAction())) return new JSONObject().put("rutina", i.getStringExtra("id"));
            if (Despierto.ABRE.equals(i.getAction())) return new JSONObject().put("ver", i.getStringExtra("ver"));
            CharSequence t = Intent.ACTION_SEND.equals(i.getAction()) ? i.getCharSequenceExtra(Intent.EXTRA_TEXT) : null;
            if (t != null) return new JSONObject().put("texto", t.toString().substring(0, Math.min(2000, t.length())));
        } catch (JSONException e) { /* sin datos */ }
        return null;
    }

    @Override protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        JSONObject x = lanzado(i);
        if (x != null && motor.lista) motor.js("Jv.evento('lanzado'," + x + ")");
    }

    void encendida(boolean on) {
        if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }

    @SuppressLint("GestureBackNavigation") @SuppressWarnings("deprecation")
    @Override public void onBackPressed() { motor.evento("atras", ""); }
    @Override protected void onStart() {
        super.onStart();
        visible = true;
        Burbuja.cierraPanel();
        motor.mostrar(marco, this);
        Despierto.enPantalla(true);
    }
    @Override protected void onStop() {
        super.onStop();
        visible = false;
        motor.puente.pausa();
        Despierto.enPantalla(false);
    }
    @Override protected void onActivityResult(int q, int r, Intent d) { super.onActivityResult(q, r, d); motor.puente.resultado(q, r, d); }
    @Override public void onRequestPermissionsResult(int q, String[] p, int[] r) { super.onRequestPermissionsResult(q, p, r); motor.puente.permisos(q); }
    @Override protected void onDestroy() { motor.soltar(marco); motor.sale(this); super.onDestroy(); }
}
