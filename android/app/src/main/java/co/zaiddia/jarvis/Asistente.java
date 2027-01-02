package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.app.assist.AssistContent;
import android.app.assist.AssistStructure;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.service.voice.VoiceInteractionService;
import android.service.voice.VoiceInteractionSession;
import android.service.voice.VoiceInteractionSessionService;
import android.util.Base64;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;

/** Jarvis como asistente del teléfono: con el botón de inicio (o el de encendido) sale encima de lo que estés viendo, sin abrir la aplicación. */
public final class Asistente extends VoiceInteractionService {
    @SuppressLint("StaticFieldLeak")                      // se suelta al esconder el panel
    private static volatile Sesion sesion;
    static boolean abierto() { return sesion != null; }
    /** Lo que había en la pantalla al llamarlo (Android se lo da al asistente). Solo se usa si preguntas por la pantalla; se olvida al cerrar. */
    static String captura() {
        Sesion s = sesion;
        Bitmap b = s == null ? null : s.foto;
        if (b == null) return null;
        float k = Math.min(1f, 1600f / Math.max(b.getWidth(), b.getHeight()));
        Bitmap n = b.getConfig() == Bitmap.Config.HARDWARE ? b.copy(Bitmap.Config.ARGB_8888, false) : b;
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        Bitmap.createScaledBitmap(n, Math.round(b.getWidth() * k), Math.round(b.getHeight() * k), true).compress(Bitmap.CompressFormat.JPEG, 85, o);
        return "data:image/jpeg;base64," + Base64.encodeToString(o.toByteArray(), Base64.NO_WRAP);
    }
    /** Abrir otra pantalla desde el panel: se abre y el panel se quita. → false si el panel no está. */
    static boolean lanza(Intent i) {
        Sesion s = sesion;
        if (s == null) return false;
        s.getContext().startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        s.hide();
        return true;
    }
    static void cierra() { Sesion s = sesion; if (s != null) s.hide(); }

    public static final class Sesiones extends VoiceInteractionSessionService {
        @Override public VoiceInteractionSession onNewSession(Bundle b) { return new Sesion(this); }
    }

    private static final class Sesion extends VoiceInteractionSession {
        private FrameLayout marco, hoja;
        volatile Bitmap foto;
        Sesion(Context c) { super(c); }
        private int dp(float v) { return Math.round(v * getContext().getResources().getDisplayMetrics().density); }

        @SuppressLint({"SetTextI18n", "ClickableViewAccessibility"})
        @Override public View onCreateContentView() {
            Context c = getContext();
            FrameLayout todo = new FrameLayout(c);
            todo.setOnClickListener(v -> hide());            // tocar fuera lo cierra
            hoja = new FrameLayout(c);
            hoja.setClickable(true);
            LinearLayout h = new LinearLayout(c);
            h.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
            h.addView(boton(c, "Abrir completo", () -> lanza(new Intent(c, MainActivity.class))));
            h.addView(boton(c, "Cerrar", this::hide));
            hoja.addView(h, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, dp(48)));
            marco = new FrameLayout(c);
            FrameLayout.LayoutParams q = new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT);
            q.topMargin = dp(48);
            hoja.addView(marco, q);
            todo.addView(hoja, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, Math.round(c.getResources().getDisplayMetrics().heightPixels * .6f), Gravity.BOTTOM));
            if (android.os.Build.VERSION.SDK_INT >= 30) hoja.setOnApplyWindowInsetsListener((v, in) -> {
                v.setPadding(0, 0, 0, in.getInsets(android.view.WindowInsets.Type.systemBars() | android.view.WindowInsets.Type.ime()).bottom);
                return android.view.WindowInsets.CONSUMED;
            });
            return todo;
        }
        private TextView boton(Context c, String t, Runnable r) {
            TextView b = new TextView(c);
            b.setText(t);
            b.setTextSize(14);
            b.setTextColor(Despierto.sp(c).getInt("color", Color.rgb(79, 195, 247)));
            b.setGravity(Gravity.CENTER);
            b.setMinHeight(dp(48));
            b.setPadding(dp(14), 0, dp(14), 0);
            b.setOnClickListener(v -> r.run());
            return b;
        }

        @Override public void onShow(Bundle b, int f) {
            super.onShow(b, f);
            foto = null;
            sesion = this;
            GradientDrawable g = new GradientDrawable();
            g.setColor(Color.rgb(8, 11, 20));
            g.setStroke(dp(1), Despierto.sp(getContext()).getInt("color", Color.rgb(79, 195, 247)) & 0x99FFFFFF);
            g.setCornerRadii(new float[]{dp(26), dp(26), dp(26), dp(26), 0, 0, 0, 0});
            hoja.setBackground(g);
            hoja.setClipToOutline(true);
            android.view.Window w = getWindow().getWindow();
            if (w != null) w.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
            Burbuja.cierraPanel();
            Burbuja.esconde(true);
            Motor m = Motor.de(getContext());
            boolean ya = m.lista;
            if (!ya) try { m.puente.lanzado = new JSONObject().put("panel", true); } catch (JSONException e) { /* no pasa */ }
            m.carga();
            m.mostrar(marco, null);
            if (ya) m.evento("panel", "1");
        }
        @SuppressWarnings("deprecation") @Override public void onHandleAssist(Bundle d, AssistStructure s, AssistContent c) { /* el texto de la pantalla no se lee: basta la imagen, y solo si la pides */ }
        @Override public void onHandleScreenshot(Bitmap b) { foto = b; }
        @Override public void onBackPressed() { hide(); }
        @Override public void onHide() {
            super.onHide();
            foto = null;
            if (sesion == this) sesion = null;
            Burbuja.esconde(false);
            Motor m = Motor.actual();
            if (m == null) return;
            m.soltar(marco);
            m.evento("panel", "");
            m.puente.pausa();
            m.luego(m::siSobra, 1500);
        }
    }
}
