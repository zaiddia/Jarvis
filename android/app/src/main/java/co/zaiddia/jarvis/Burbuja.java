package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.content.Context;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.graphics.drawable.GradientDrawable;
import android.provider.Settings;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

/** La burbuja que queda encima de las demás aplicaciones, y el panel que abre: el mismo Jarvis, en media pantalla. Todo en el hilo principal. */
@SuppressLint("StaticFieldLeak")                          // se quitan al apagar el servicio; usan el contexto de la aplicación
final class Burbuja {
    private static Orbe orbe;
    private static WindowManager.LayoutParams lp;
    private static FrameLayout panel;
    private static boolean atento;

    private static WindowManager wm(Context c) { return c.getSystemService(WindowManager.class); }
    private static int dp(Context c, float n) { return Math.round(n * c.getResources().getDisplayMetrics().density); }

    static void poner(Context c0) {
        Context c = c0.getApplicationContext();
        if (orbe != null || !Settings.canDrawOverlays(c)) return;
        orbe = new Orbe(c);
        int t = dp(c, 58);
        lp = new WindowManager.LayoutParams(t, t, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS, PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.START;
        int an = c.getResources().getDisplayMetrics().widthPixels, al = c.getResources().getDisplayMetrics().heightPixels;
        lp.x = Despierto.sp(c).getInt("bx", an - t - dp(c, 8));
        lp.y = Math.max(0, Math.min(al - t, Despierto.sp(c).getInt("by", al / 3)));
        lp.x = Math.max(0, Math.min(an - t, lp.x));
        arrastra(c);
        wm(c).addView(orbe, lp);
        orbe.atento(atento);
    }

    @SuppressLint("ClickableViewAccessibility")           // el toque simple llama a performClick
    private static void arrastra(Context c) {
        int ro = ViewConfiguration.get(c).getScaledTouchSlop();
        orbe.setContentDescription("Abrir Jarvis");
        orbe.setOnClickListener(v -> abrePanel(c));
        orbe.setOnTouchListener(new View.OnTouchListener() {
            float x0, y0;
            int bx, by;
            boolean mueve;
            @Override public boolean onTouch(View v, MotionEvent e) {
                switch (e.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN: x0 = e.getRawX(); y0 = e.getRawY(); bx = lp.x; by = lp.y; mueve = false; return true;
                    case MotionEvent.ACTION_MOVE: {
                        float dx = e.getRawX() - x0, dy = e.getRawY() - y0;
                        if (!mueve && Math.hypot(dx, dy) < ro) return true;
                        mueve = true;
                        lp.x = bx + Math.round(dx);
                        lp.y = by + Math.round(dy);
                        wm(c).updateViewLayout(orbe, lp);
                        return true;
                    }
                    case MotionEvent.ACTION_UP: {
                        if (!mueve) { v.performClick(); return true; }
                        int an = c.getResources().getDisplayMetrics().widthPixels;
                        lp.x = lp.x + lp.width / 2 < an / 2 ? dp(c, 6) : an - lp.width - dp(c, 6);      // se pega al borde más cercano
                        wm(c).updateViewLayout(orbe, lp);
                        Despierto.sp(c).edit().putInt("bx", lp.x).putInt("by", lp.y).apply();
                        return true;
                    }
                    default: return false;
                }
            }
        });
    }

    static void quitar() {
        cierraPanel();
        if (orbe != null) { wm(orbe.getContext()).removeView(orbe); orbe = null; }
    }
    /** Brilla mientras escucha o responde. Sin burbuja puesta, la muestra un momento si hay permiso. */
    static void atento(Context c, boolean on) { atento = on; if (orbe != null) orbe.atento(on); }
    static boolean abierta() { return panel != null; }
    static void esconde(boolean si) { if (orbe != null) orbe.setVisibility(si ? View.INVISIBLE : View.VISIBLE); }

    @SuppressLint("SetTextI18n")
    static void abrePanel(Context c0) {
        Context c = c0.getApplicationContext();
        if (panel != null || !Settings.canDrawOverlays(c)) return;
        Motor m = Motor.de(c);
        if (m.pantalla() != null) return;
        m.carga();
        int al = c.getResources().getDisplayMetrics().heightPixels;
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(WindowManager.LayoutParams.MATCH_PARENT, Math.round(al * .62f), WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL | WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED, PixelFormat.TRANSLUCENT);
        p.gravity = Gravity.BOTTOM;
        p.softInputMode = WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE;
        panel = new FrameLayout(c) {
            @Override public boolean dispatchKeyEvent(KeyEvent e) {
                if (e.getKeyCode() == KeyEvent.KEYCODE_BACK) { if (e.getAction() == KeyEvent.ACTION_UP) cierraPanel(); return true; }
                return super.dispatchKeyEvent(e);
            }
        };
        GradientDrawable f = new GradientDrawable();
        f.setColor(Color.rgb(8, 11, 17));
        f.setStroke(dp(c, 1), Color.argb(150, 79, 195, 247));
        f.setCornerRadii(new float[]{dp(c, 22), dp(c, 22), dp(c, 22), dp(c, 22), 0, 0, 0, 0});
        panel.setBackground(f);
        panel.setClipToOutline(true);
        LinearLayout h = new LinearLayout(c);
        h.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
        h.addView(boton(c, "Abrir completo", () -> { cierraPanel(); m.startActivity(new Intent(c, MainActivity.class)); }));
        h.addView(boton(c, "Cerrar", Burbuja::cierraPanel));
        panel.addView(h, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, dp(c, 44)));
        FrameLayout marco = new FrameLayout(c);
        FrameLayout.LayoutParams q = new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT);
        q.topMargin = dp(c, 44);
        panel.addView(marco, q);
        wm(c).addView(panel, p);
        m.mostrar(marco, null);
        esconde(true);
        m.evento("panel", "1");
    }
    private static TextView boton(Context c, String t, Runnable r) {
        TextView b = new TextView(c);
        b.setText(t);
        b.setTextColor(Color.rgb(79, 195, 247));
        b.setTextSize(14);
        b.setGravity(Gravity.CENTER);
        b.setMinHeight(dp(c, 44));
        b.setPadding(dp(c, 16), 0, dp(c, 16), 0);
        b.setOnClickListener(v -> r.run());
        return b;
    }
    static void cierraPanel() {
        if (panel == null) return;
        FrameLayout p = panel;
        panel = null;
        Motor m = Motor.actual();
        if (m != null) { m.soltar((FrameLayout) p.getChildAt(1)); m.evento("panel", ""); m.puente.pausa(); }
        wm(p.getContext()).removeView(p);
        esconde(false);
    }

    /** Un orbe dibujado a mano: respira despacio y late cuando escucha. */
    private static final class Orbe extends View {
        private final Paint luz = new Paint(Paint.ANTI_ALIAS_FLAG), aro = new Paint(Paint.ANTI_ALIAS_FLAG);
        private boolean on;
        Orbe(Context c) { super(c); aro.setStyle(Paint.Style.STROKE); aro.setStrokeWidth(dp(c, 2)); aro.setColor(Color.rgb(79, 195, 247)); }
        void atento(boolean si) { on = si; invalidate(); }
        @Override protected void onDraw(Canvas k) {
            super.onDraw(k);
            float r = Math.min(getWidth(), getHeight()) / 2f, t = (System.currentTimeMillis() % 100000) / 1000f;
            float la = on ? (float) (Math.sin(t * 7) * .5 + .5) : .25f;
            luz.setShader(new RadialGradient(r, r, r, new int[]{Color.rgb(225, 247, 255), on ? Color.rgb(255, 138, 128) : Color.rgb(41, 150, 210), Color.argb(200, 8, 20, 34), Color.TRANSPARENT}, new float[]{0, .32f + .16f * la, .8f, 1}, Shader.TileMode.CLAMP));
            k.drawCircle(r, r, r * .95f, luz);
            aro.setAlpha(140 + Math.round(100 * la));
            k.drawCircle(r, r, r * (.72f + .1f * la), aro);
            if (on) postInvalidateDelayed(40);            // quieto no gasta batería
        }
    }
    private Burbuja() { }
}
