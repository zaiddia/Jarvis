package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.provider.Settings;
import android.text.InputType;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * La burbuja que queda encima de las demás aplicaciones. Al tocarla sale un menú de cristal con ocho atajos; al dejarla presionada, el panel con
 * todo Jarvis. Lo que se pide desde aquí se contesta en una tarjeta, sin sacar a la persona de donde está. Todo en el hilo principal.
 */
@SuppressLint("StaticFieldLeak")                          // se quitan al apagar el servicio; usan el contexto de la aplicación
final class Burbuja {
    private static Orbe orbe;
    private static WindowManager.LayoutParams lp;
    private static FrameLayout panel;
    private static View menu, escribe, tarjeta;
    private static boolean atento, oculta;
    private static Runnable cierre;
    private static long cerro;                            // para que tocar la burbuja con el menú abierto lo cierre, y no lo vuelva a abrir

    private static WindowManager wm(Context c) { return c.getSystemService(WindowManager.class); }
    private static int dp(Context c, float n) { return Math.round(n * c.getResources().getDisplayMetrics().density); }
    private static int ancho(Context c) { return c.getResources().getDisplayMetrics().widthPixels; }
    private static int alto(Context c) { return c.getResources().getDisplayMetrics().heightPixels; }
    private static int color(Context c) { return Despierto.sp(c).getInt("color", Color.rgb(79, 195, 247)); }

    static void poner(Context c0) {
        Context c = c0.getApplicationContext();
        if (orbe != null || oculta || !Settings.canDrawOverlays(c)) return;
        orbe = new Orbe(c);
        int t = dp(c, 60);
        lp = new WindowManager.LayoutParams(t, t, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS, PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.START;
        int an = ancho(c), al = alto(c);
        lp.x = Math.max(0, Math.min(an - t, Despierto.sp(c).getInt("bx", an - t - dp(c, 8))));
        lp.y = Math.max(0, Math.min(al - t, Despierto.sp(c).getInt("by", al / 3)));
        arrastra(c);
        wm(c).addView(orbe, lp);
        orbe.atento(atento);
    }

    @SuppressLint("ClickableViewAccessibility")           // el toque simple llama a performClick, y el largo a performLongClick
    private static void arrastra(Context c) {
        int ro = ViewConfiguration.get(c).getScaledTouchSlop();
        orbe.setContentDescription("Jarvis: toca para ver los atajos, deja presionado para abrir el panel");
        orbe.setOnClickListener(v -> { if (menu != null) cierraMenu(); else if (android.os.SystemClock.uptimeMillis() - cerro > 400) abreMenu(c, false); });
        orbe.setOnLongClickListener(v -> { v.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS); abrePanel(c); return true; });
        orbe.setOnTouchListener(new View.OnTouchListener() {
            float x0, y0;
            int bx, by;
            boolean mueve, largo;
            final Runnable espera = () -> { largo = true; if (orbe != null) orbe.performLongClick(); };
            @Override public boolean onTouch(View v, MotionEvent e) {
                switch (e.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN:
                        x0 = e.getRawX(); y0 = e.getRawY(); bx = lp.x; by = lp.y; mueve = largo = false;
                        v.postDelayed(espera, ViewConfiguration.getLongPressTimeout());
                        return true;
                    case MotionEvent.ACTION_MOVE: {
                        float dx = e.getRawX() - x0, dy = e.getRawY() - y0;
                        if (largo || (!mueve && Math.hypot(dx, dy) < ro)) return true;
                        if (!mueve) { mueve = true; v.removeCallbacks(espera); cierraMenu(); }
                        lp.x = bx + Math.round(dx);
                        lp.y = by + Math.round(dy);
                        if (orbe != null) wm(c).updateViewLayout(orbe, lp);
                        return true;
                    }
                    case MotionEvent.ACTION_CANCEL: v.removeCallbacks(espera); return true;
                    case MotionEvent.ACTION_UP: {
                        v.removeCallbacks(espera);
                        if (largo) return true;
                        if (!mueve) { v.performClick(); return true; }
                        int an = ancho(c);
                        lp.x = lp.x + lp.width / 2 < an / 2 ? dp(c, 6) : an - lp.width - dp(c, 6);      // se pega al borde más cercano
                        lp.y = Math.max(0, Math.min(alto(c) - lp.height, lp.y));
                        if (orbe != null) wm(c).updateViewLayout(orbe, lp);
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
        cierraMenu();
        cierraEscribe();
        cierraTarjeta();
        if (orbe != null) { wm(orbe.getContext()).removeView(orbe); orbe = null; }
    }
    /** Al abrir Jarvis, una burbuja que se había ocultado vuelve a estar disponible. */
    static void vuelve() { oculta = false; }
    /** Brilla mientras escucha o responde. */
    static void atento(Context c, boolean on) { atento = on; if (orbe != null) orbe.atento(on); }
    static boolean abierta() { return panel != null; }
    static void esconde(boolean si) { if (orbe != null) orbe.setVisibility(si ? View.INVISIBLE : View.VISIBLE); if (si) { cierraMenu(); cierraEscribe(); cierraTarjeta(); } }
    static void repinta() { if (orbe != null) orbe.invalidate(); }

    // ------------------------------------------------------------------ el cristal
    /** Vidrio: fondo translúcido, brillo que baja desde arriba y un filo que atrapa la luz en las esquinas. */
    private static final class Vidrio extends Drawable {
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF r = new RectF();
        private final float radio, filo;
        private final int fondo, ac;
        Vidrio(float radio, float filo, int fondo, int ac) { this.radio = radio; this.filo = filo; this.fondo = fondo; this.ac = ac; }
        @Override public void draw(Canvas k) {
            r.set(getBounds());
            p.setStyle(Paint.Style.FILL);
            p.setShader(null);
            p.setColor(fondo);
            k.drawRoundRect(r, radio, radio, p);
            p.setColor(Color.WHITE);
            p.setShader(new LinearGradient(0, r.top, 0, r.top + Math.min(r.height(), radio * 3), Color.argb(44, 255, 255, 255), Color.TRANSPARENT, Shader.TileMode.CLAMP));
            k.drawRoundRect(r, radio, radio, p);
            r.inset(filo / 2, filo / 2);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(filo);
            p.setShader(new LinearGradient(r.left, r.top, r.right, r.bottom, new int[]{Color.argb(190, 255, 255, 255), Color.argb(34, 255, 255, 255), Color.argb(34, 255, 255, 255), con(ac, 170)}, new float[]{0, .35f, .7f, 1}, Shader.TileMode.CLAMP));
            k.drawRoundRect(r, radio, radio, p);
        }
        @Override public void setAlpha(int a) { }
        @Override public void setColorFilter(android.graphics.ColorFilter f) { }
        @SuppressWarnings("deprecation") @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }
    }
    private static int con(int c, int a) { return Color.argb(a, Color.red(c), Color.green(c), Color.blue(c)); }
    /** Donde el teléfono puede, lo de atrás se ve desenfocado, como a través de un cristal; si no, el fondo es más opaco para que se lea. */
    private static boolean desenfoca(Context c, WindowManager.LayoutParams p) {
        if (Build.VERSION.SDK_INT < 31 || !wm(c).isCrossWindowBlurEnabled()) return false;
        p.flags |= WindowManager.LayoutParams.FLAG_BLUR_BEHIND;
        p.setBlurBehindRadius(dp(c, 22));
        return true;
    }
    private static Vidrio vidrio(Context c, float radio, boolean ve) { return new Vidrio(dp(c, radio), dp(c, 1.2f), ve ? Color.argb(150, 12, 18, 34) : Color.argb(238, 13, 19, 34), color(c)); }
    private static TextView texto(Context c, String t, float tam, int col) { TextView v = new TextView(c); v.setText(t); v.setTextSize(tam); v.setTextColor(col); return v; }

    // ------------------------------------------------------------------ el menú de atajos
    private interface Hace { void ya(); }
    private static View atajo(Context c, int icono, String t, int tinte, Hace h) {
        LinearLayout v = new LinearLayout(c);
        v.setOrientation(LinearLayout.VERTICAL);
        v.setGravity(Gravity.CENTER_HORIZONTAL);
        v.setPadding(0, dp(c, 8), 0, dp(c, 8));
        ImageView i = new ImageView(c);
        i.setImageResource(icono);
        i.setColorFilter(tinte);
        int q = dp(c, 13);
        i.setPadding(q, q, q, q);
        i.setBackground(new Vidrio(dp(c, 25), dp(c, 1), con(tinte, 34), tinte));
        v.addView(i, new LinearLayout.LayoutParams(dp(c, 50), dp(c, 50)));
        TextView e = texto(c, t, 12, Color.rgb(232, 240, 250));
        e.setGravity(Gravity.CENTER);
        e.setPadding(0, dp(c, 6), 0, 0);
        v.addView(e);
        v.setClickable(true);
        v.setFocusable(true);
        v.setContentDescription(t);
        v.setOnClickListener(x -> { x.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY); h.ya(); });
        return v;
    }
    private static void fila(Context c, LinearLayout caja, View... vs) {
        LinearLayout f = new LinearLayout(c);
        for (View v : vs) f.addView(v, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1));
        caja.addView(f);
    }
    private static void evento(Context c, String n, String x) { Motor m = Motor.de(c); m.carga(); m.evento(n, x); }

    @SuppressLint({"SetTextI18n", "ClickableViewAccessibility"})
    private static void abreMenu(Context c, boolean personas) {
        cierraMenu();
        cierraEscribe();
        cierraTarjeta();
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(Math.min(dp(c, 332), ancho(c) - dp(c, 24)), WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL | WindowManager.LayoutParams.FLAG_WATCH_OUTSIDE_TOUCH | WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED, PixelFormat.TRANSLUCENT);
        boolean ve = desenfoca(c, p);
        LinearLayout caja = new LinearLayout(c) {
            @Override public boolean dispatchKeyEvent(KeyEvent e) { if (e.getKeyCode() == KeyEvent.KEYCODE_BACK) { if (e.getAction() == KeyEvent.ACTION_UP) cierraMenu(); return true; } return super.dispatchKeyEvent(e); }
        };
        caja.setOrientation(LinearLayout.VERTICAL);
        caja.setPadding(dp(c, 12), dp(c, 14), dp(c, 12), dp(c, 10));
        caja.setBackground(vidrio(c, 28, ve));
        caja.setOnTouchListener((v, e) -> { if (e.getActionMasked() == MotionEvent.ACTION_OUTSIDE) { cerro = android.os.SystemClock.uptimeMillis(); cierraMenu(); return true; } return false; });
        int ac = color(c), coral = Color.rgb(255, 138, 128);
        boolean vivo = EnVivo.activo() || atento, oido = Despierto.quiere(c, "oido"), duerme = Despierto.reposo;
        TextView est = texto(c, personas ? "¿Con quién hablas?" : EnVivo.activo() ? "Conversando contigo" : atento ? "Te escucho" : oido && duerme ? "Descansando: no estoy oyendo" : oido ? "Di «Jarvis» o escoge" : "¿Qué hacemos?", 14, Color.rgb(200, 215, 232));
        est.setPadding(dp(c, 8), 0, dp(c, 8), dp(c, 6));
        caja.addView(est);
        if (personas) gente(c, caja, ac);
        else {
            fila(c, caja,
                    atajo(c, vivo ? R.drawable.b_parar : R.drawable.b_hablar, vivo ? "No escuchar" : "Hablar", vivo ? coral : ac, () -> { cierraMenu(); evento(c, "atajo", "hablar"); }),
                    atajo(c, duerme ? R.drawable.b_sol : R.drawable.b_luna, duerme ? "Despertar" : "Descansar", ac, () -> {
                        cierraMenu();
                        if (!oido) { avisa(c, "Primero enciende «Responder cuando diga Jarvis» en Ajustes."); return; }
                        Despierto.reposa(!duerme);
                        avisa(c, duerme ? "Ya te oigo otra vez." : "Descanso: no oigo nada hasta que toques «Despertar».");
                    }),
                    atajo(c, R.drawable.b_persona, "Carácter", ac, () -> abreMenu(c, true)),
                    atajo(c, R.drawable.b_escribir, "Escribir", ac, () -> abreEscribe(c)));
            fila(c, caja,
                    atajo(c, R.drawable.b_foto, "Foto", ac, () -> { cierraMenu(); evento(c, "atajo", "foto"); }),
                    atajo(c, R.drawable.b_captura, "Pantalla", ac, () -> { cierraMenu(); evento(c, "atajo", "pantalla"); }),
                    atajo(c, R.drawable.b_ocultar, "Ocultar", ac, () -> { oculta = true; quitar(); avisa(c, "La burbuja vuelve cuando entres y salgas de Jarvis."); }),
                    atajo(c, R.drawable.b_abrir, "Abrir", ac, () -> { cierraMenu(); abre(c); }));
        }
        /* junto a la burbuja: debajo si cabe, si no encima */
        caja.measure(View.MeasureSpec.makeMeasureSpec(p.width, View.MeasureSpec.EXACTLY), View.MeasureSpec.UNSPECIFIED);
        int h = caja.getMeasuredHeight(), abajo = lp.y + lp.height + dp(c, 10);
        p.gravity = Gravity.TOP | Gravity.START;
        p.x = lp.x + lp.width / 2 < ancho(c) / 2 ? dp(c, 12) : ancho(c) - p.width - dp(c, 12);
        p.y = abajo + h < alto(c) - dp(c, 24) ? abajo : Math.max(dp(c, 24), lp.y - h - dp(c, 10));
        menu = caja;
        wm(c).addView(caja, p);
        entra(caja, p.y >= lp.y ? 0 : h, lp.x + lp.width / 2f - p.x);
    }
    private static void entra(View v, float py, float px) {
        v.setPivotX(px);
        v.setPivotY(py);
        v.setScaleX(.86f);
        v.setScaleY(.86f);
        v.setAlpha(0);
        v.animate().scaleX(1).scaleY(1).alpha(1).setDuration(190).setInterpolator(new android.view.animation.DecelerateInterpolator(1.8f)).start();
    }
    private static void gente(Context c, LinearLayout caja, int ac) {
        try {
            JSONArray l = new JSONArray(Despierto.sp(c).getString("personas", "[]"));
            String ya = Despierto.sp(c).getString("persona", "");
            for (int i = 0; i < l.length(); i++) {
                JSONObject q = l.getJSONObject(i);
                String k = q.getString("k"), n = q.getString("n");
                boolean es = k.equals(ya);
                int col = q.optInt("c", ac);
                TextView b = texto(c, n, 15, es ? col : Color.rgb(232, 240, 250));
                b.setMinHeight(dp(c, 46));
                b.setGravity(Gravity.CENTER_VERTICAL);
                b.setPadding(dp(c, 14), 0, dp(c, 14), 0);
                if (es) b.setBackground(new Vidrio(dp(c, 16), dp(c, 1), con(col, 40), col));
                b.setContentDescription(n + (es ? ", puesto" : ""));
                b.setOnClickListener(v -> { cierraMenu(); evento(c, "atajo", "persona:" + k); });
                caja.addView(b, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));
            }
        } catch (JSONException e) { /* la app todavía no los ha mandado */ }
        if (caja.getChildCount() == 1) caja.addView(texto(c, "Abre Jarvis una vez para ver los caracteres.", 14, Color.rgb(200, 215, 232)));
        TextView a = boton(c, "Volver", () -> abreMenu(c, false));
        a.setGravity(Gravity.CENTER);
        caja.addView(a);
    }
    static void cierraMenu() { if (menu != null) { View v = menu; menu = null; wm(v.getContext()).removeView(v); } }
    private static void avisa(Context c, String t) { Toast.makeText(c, t, Toast.LENGTH_LONG).show(); }
    private static void abre(Context c) { c.startActivity(new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }

    // ------------------------------------------------------------------ escribirle sin salir de la otra aplicación
    private static void abreEscribe(Context c) {
        cierraMenu();
        cierraTarjeta();
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(ancho(c) - dp(c, 20), WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL | WindowManager.LayoutParams.FLAG_WATCH_OUTSIDE_TOUCH, PixelFormat.TRANSLUCENT);
        boolean ve = desenfoca(c, p);
        p.gravity = Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL;
        p.y = dp(c, 12);
        p.softInputMode = WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE | WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE;
        LinearLayout f = new LinearLayout(c) {
            @Override public boolean dispatchKeyEvent(KeyEvent e) { if (e.getKeyCode() == KeyEvent.KEYCODE_BACK) { if (e.getAction() == KeyEvent.ACTION_UP) cierraEscribe(); return true; } return super.dispatchKeyEvent(e); }
        };
        f.setGravity(Gravity.CENTER_VERTICAL);
        f.setPadding(dp(c, 18), dp(c, 6), dp(c, 6), dp(c, 6));
        f.setBackground(vidrio(c, 30, ve));
        EditText t = new EditText(c);
        t.setHint("Pídele algo a Jarvis");
        t.setHintTextColor(Color.rgb(160, 176, 196));
        t.setTextColor(Color.rgb(236, 243, 251));
        t.setTextSize(17);
        t.setBackground(null);
        t.setMaxLines(4);
        t.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        t.setImeOptions(EditorInfo.IME_ACTION_SEND);
        Runnable manda = () -> { String s = t.getText().toString().trim(); cierraEscribe(); if (!s.isEmpty()) { muestra(c, s, "", false); evento(c, "orden", s.substring(0, Math.min(2000, s.length()))); } };
        t.setOnEditorActionListener((v, a, e) -> { manda.run(); return true; });
        f.addView(t, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1));
        ImageView b = new ImageView(c);
        b.setImageResource(R.drawable.b_enviar);
        b.setColorFilter(Color.rgb(4, 24, 36));
        int q = dp(c, 12);
        b.setPadding(q, q, q, q);
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.OVAL);
        g.setColor(color(c));
        b.setBackground(g);
        b.setContentDescription("Enviar");
        b.setOnClickListener(v -> manda.run());
        f.addView(b, new LinearLayout.LayoutParams(dp(c, 48), dp(c, 48)));
        escribe = f;
        wm(c).addView(f, p);
        t.requestFocus();
        t.postDelayed(() -> { if (escribe == f) c.getSystemService(InputMethodManager.class).showSoftInput(t, 0); }, 120);
    }
    static void cierraEscribe() {
        if (escribe == null) return;
        View v = escribe;
        escribe = null;
        v.getContext().getSystemService(InputMethodManager.class).hideSoftInputFromWindow(v.getWindowToken(), 0);
        wm(v.getContext()).removeView(v);
    }

    // ------------------------------------------------------------------ la respuesta, en una tarjeta
    /** Lo que contestó Jarvis, encima de la otra aplicación. Sin respuesta todavía, muestra que está pensando. → false si no se puede (o no hace falta). */
    @SuppressLint("ClickableViewAccessibility")
    static boolean muestra(Context c0, String pregunta, String t, boolean siNo) {
        Context c = c0.getApplicationContext();
        Motor m = Motor.actual();
        if (!Settings.canDrawOverlays(c) || panel != null || (m != null && m.pantalla() != null)) return false;
        cierraTarjeta();
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(Math.min(dp(c, 460), ancho(c) - dp(c, 24)), WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED, PixelFormat.TRANSLUCENT);
        p.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        p.y = dp(c, 48);
        LinearLayout v = new LinearLayout(c);
        v.setOrientation(LinearLayout.VERTICAL);
        v.setPadding(dp(c, 20), dp(c, 16), dp(c, 12), dp(c, 6));
        v.setBackground(vidrio(c, 26, false));             // la otra aplicación sigue a la vista: aquí manda que se lea bien
        if (!pregunta.isEmpty()) { TextView q = texto(c, pregunta, 13, Color.rgb(170, 188, 208)); q.setMaxLines(2); q.setPadding(0, 0, dp(c, 8), dp(c, 6)); v.addView(q); }
        TextView r = texto(c, t.isEmpty() ? "Pensando…" : t, 16, Color.rgb(238, 244, 252));
        r.setLineSpacing(0, 1.15f);
        r.setPadding(0, 0, dp(c, 8), dp(c, 6));
        r.setTextIsSelectable(false);
        int max = alto(c) * 2 / 5;
        ScrollView s = new ScrollView(c) { @Override protected void onMeasure(int w, int h) { super.onMeasure(w, MeasureSpec.makeMeasureSpec(max, MeasureSpec.AT_MOST)); } };
        s.addView(r);
        v.addView(s);
        LinearLayout f = new LinearLayout(c);
        f.setGravity(Gravity.END);
        if (siNo) { f.addView(boton(c, "No", () -> { cierraTarjeta(); evento(c, "orden", "no"); })); f.addView(boton(c, "Sí", () -> { cierraTarjeta(); evento(c, "orden", "sí"); })); }
        else if (!t.isEmpty()) {
            f.addView(boton(c, "Copiar", () -> { c.getSystemService(ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("Jarvis", t)); if (Build.VERSION.SDK_INT < 33) avisa(c, "Copiado"); }));
            f.addView(boton(c, "Seguir", () -> { cierraTarjeta(); abreEscribe(c); }));
        }
        f.addView(boton(c, "Cerrar", Burbuja::cierraTarjeta));
        v.addView(f);
        tarjeta = v;
        wm(c).addView(v, p);
        entra(v, 0, p.width / 2f);
        if (!t.isEmpty() && !siNo) {                       // se quita sola con calma; si la tocas, se queda
            cierre = () -> { if (tarjeta == v) cierraTarjeta(); };
            v.postDelayed(cierre, Math.min(60_000, 9_000 + t.length() * 60L));
            s.setOnTouchListener((x, e) -> { v.removeCallbacks(cierre); return false; });
        }
        return true;
    }
    static void cierraTarjeta() { if (tarjeta != null) { View v = tarjeta; tarjeta = null; if (cierre != null) v.removeCallbacks(cierre); wm(v.getContext()).removeView(v); } }

    // ------------------------------------------------------------------ el panel: todo Jarvis en media pantalla
    @SuppressLint("SetTextI18n")
    static void abrePanel(Context c0) {
        Context c = c0.getApplicationContext();
        if (panel != null || !Settings.canDrawOverlays(c)) return;
        Motor m = Motor.de(c);
        if (m.pantalla() != null) return;
        m.carga();
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(WindowManager.LayoutParams.MATCH_PARENT, Math.round(alto(c) * .62f), WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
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
        f.setColor(Color.rgb(8, 11, 20));
        f.setStroke(dp(c, 1), con(color(c), 150));
        f.setCornerRadii(new float[]{dp(c, 26), dp(c, 26), dp(c, 26), dp(c, 26), 0, 0, 0, 0});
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
        TextView b = texto(c, t, 14, color(c));
        b.setGravity(Gravity.CENTER);
        b.setMinHeight(dp(c, 46));
        b.setPadding(dp(c, 14), 0, dp(c, 14), 0);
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

    /** Una gota de cristal dibujada a mano: respira cuando escucha o responde; quieta, no gasta batería. */
    private static final class Orbe extends View {
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        private boolean on;
        Orbe(Context c) { super(c); }
        void atento(boolean si) { on = si; invalidate(); }
        @Override protected void onDraw(Canvas k) {
            super.onDraw(k);
            float r = Math.min(getWidth(), getHeight()) / 2f, t = (System.currentTimeMillis() % 100000) / 1000f, la = on ? (float) (Math.sin(t * 7) * .5 + .5) : .2f;
            int ac = on ? Color.rgb(255, 138, 128) : color(getContext());
            p.setStyle(Paint.Style.FILL);
            p.setShader(new RadialGradient(r, r, r, new int[]{con(ac, 0), con(ac, 0), con(ac, 60 + Math.round(90 * la)), Color.TRANSPARENT}, new float[]{0, .74f, .82f, 1}, Shader.TileMode.CLAMP));
            k.drawCircle(r, r, r, p);                     // el resplandor alrededor
            p.setShader(new RadialGradient(r, r * 1.25f, r * .95f, new int[]{con(ac, 235), con(ac, 120), Color.argb(225, 10, 16, 32)}, new float[]{0, .45f, 1}, Shader.TileMode.CLAMP));
            k.drawCircle(r, r, r * .8f, p);               // el cuerpo, con la luz que entra por debajo
            p.setShader(new RadialGradient(r, r, r * (.2f + .12f * la), new int[]{Color.WHITE, con(ac, 200), con(ac, 0)}, new float[]{0, .4f, 1}, Shader.TileMode.CLAMP));
            k.drawCircle(r, r, r * (.2f + .12f * la), p); // el núcleo
            p.setShader(new LinearGradient(0, r * .24f, 0, r * .95f, Color.argb(190, 255, 255, 255), Color.TRANSPARENT, Shader.TileMode.CLAMP));
            k.drawOval(r * .48f, r * .26f, r * 1.52f, r * .92f, p);     // el reflejo de arriba
            p.setShader(new LinearGradient(r * .3f, r * .3f, r * 1.7f, r * 1.7f, new int[]{Color.argb(230, 255, 255, 255), Color.argb(50, 255, 255, 255), con(ac, 220)}, null, Shader.TileMode.CLAMP));
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(r * .045f);
            k.drawCircle(r, r, r * .78f, p);              // el filo
            if (on) postInvalidateDelayed(40);
        }
    }
    private Burbuja() { }
}
