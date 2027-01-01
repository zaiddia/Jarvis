package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextClock;
import android.widget.TextView;

/** La alarma a pantalla completa, aunque el teléfono esté bloqueado. El sonido lo pone el aviso. */
public final class Despertador extends Activity {
    @SuppressLint("StaticFieldLeak") private static Despertador yo;      // se suelta en onDestroy
    private String id, texto;

    static void cierra(String id) { Despertador d = yo; if (d != null && id.equals(d.id)) d.runOnUiThread(d::finish); }

    @SuppressWarnings("deprecation")
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        yo = this;
        if (Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(true); setTurnScreenOn(true); }
        else getWindow().addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        pinta();
    }
    @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); setIntent(i); pinta(); }

    private void pinta() {
        id = String.valueOf(getIntent().getStringExtra("id"));
        texto = String.valueOf(getIntent().getStringExtra("t"));
        float d = getResources().getDisplayMetrics().density;
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setGravity(Gravity.CENTER);
        l.setBackgroundColor(Color.rgb(8, 11, 17));
        l.setPadding(Math.round(28 * d), 0, Math.round(28 * d), 0);
        TextClock h = new TextClock(this);
        h.setFormat12Hour("h:mm");
        h.setFormat24Hour("H:mm");
        h.setTextSize(76);
        h.setTextColor(Color.rgb(79, 195, 247));
        TextView t = new TextView(this);
        t.setText(texto);
        t.setTextSize(24);
        t.setGravity(Gravity.CENTER);
        t.setTextColor(Color.WHITE);
        t.setPadding(0, Math.round(12 * d), 0, Math.round(48 * d));
        l.addView(h, new LinearLayout.LayoutParams(-2, -2));
        l.addView(t, new LinearLayout.LayoutParams(-1, -2));
        l.addView(boton("Apagar", Avisos.CALLA), new LinearLayout.LayoutParams(-1, Math.round(72 * d)));
        l.addView(boton("10 minutos más", Avisos.LUEGO), new LinearLayout.LayoutParams(-1, Math.round(72 * d)));
        setContentView(l);
    }
    private Button boton(String t, String ac) {
        Button b = new Button(this);
        b.setText(t);
        b.setAllCaps(false);
        b.setTextSize(20);
        b.setOnClickListener(v -> { sendBroadcast(new Intent(this, Avisos.class).setAction(ac).putExtra("id", id).putExtra("t", texto).putExtra("k", "alarma")); finish(); });
        return b;
    }
    @Override protected void onDestroy() { if (yo == this) yo = null; super.onDestroy(); }
}
