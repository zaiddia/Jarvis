package co.zaiddia.jarvis;

import android.Manifest;
import android.annotation.SuppressLint;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.StateListDrawable;
import android.inputmethodservice.InputMethodService;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.text.InputType;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.ExtractedText;
import android.view.inputmethod.ExtractedTextRequest;
import android.view.inputmethod.InputConnection;
import android.view.inputmethod.InputMethodManager;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * El teclado de Jarvis: escribir normal, dictar, y corregir o cambiar el tono de lo escrito en cualquier aplicación. Nada se guarda ni se envía al
 * teclear: el texto solo va a tu IA cuando tocas uno de los botones de arriba, y en las casillas de clave esos botones no están.
 */
public final class Teclado extends InputMethodService {
    private static final String[] LETRAS = {"qwertyuiop", "asdfghjklñ", "zxcvbnm"}, NUMEROS = {"1234567890", "@#$%&-+()/", "*\"':;!?_="};
    private static final Map<Character, String> LARGAS = Map.ofEntries(Map.entry('a', "á"), Map.entry('e', "é"), Map.entry('i', "í"), Map.entry('o', "ó"), Map.entry('u', "úü"), Map.entry('n', "ñ"), Map.entry('q', "1"), Map.entry('w', "2"), Map.entry('r', "4"), Map.entry('t', "5"),
            Map.entry('y', "6"), Map.entry('p', "0"), Map.entry('?', "¿"), Map.entry('!', "¡"), Map.entry('.', ",;:?¿!¡"), Map.entry('$', "€"), Map.entry('"', "«»"), Map.entry('-', "–—"), Map.entry('(', "[{"), Map.entry(')', "]}"));
    static final String[][] IDEAS = {{"corregir", "Corregir"}, {"formal", "Más formal"}, {"cercano", "Más cercano"}, {"corto", "Más corto"}, {"ingles", "A inglés"}, {"espanol", "A español"}};
    @SuppressLint("StaticFieldLeak")
    private static volatile Teclado yo;
    private static volatile String espero = "";

    private final Handler mano = new Handler(Looper.getMainLooper());
    private LinearLayout todo, teclas, barra;
    private final Map<TextView, Character> letras = new java.util.LinkedHashMap<>();
    private TextView tMay;
    private boolean mayus, fijas, numeros, secreto;
    private long tMayus, tEspacio;
    private int ac = Color.rgb(79, 195, 247);
    private String antes, propuesta;      // lo que había (para deshacer) y lo que propone la IA
    private boolean deSeleccion;
    private SpeechRecognizer sr;

    static boolean espera() { return yo != null && !espero.isEmpty(); }

    @Override public void onCreate() { super.onCreate(); yo = this; }
    @Override public void onDestroy() { calla(); if (yo == this) yo = null; espero = ""; super.onDestroy(); }
    private int dp(float v) { return Math.round(v * getResources().getDisplayMetrics().density); }

    // ------------------------------------------------------------------ dibujo
    private StateListDrawable fondo(int c, int apretada, float r) {
        StateListDrawable s = new StateListDrawable();
        for (int k = 0; k < 2; k++) { GradientDrawable g = new GradientDrawable(); g.setColor(k == 0 ? apretada : c); g.setCornerRadius(dp(r)); g.setStroke(1, Color.argb(46, 255, 255, 255)); if (k == 0) s.addState(new int[]{android.R.attr.state_pressed}, g); else s.addState(new int[]{}, g); }
        return s;
    }
    private TextView tecla(String t, float peso, int tipo) {        // 0 letra, 1 función, 2 acento
        TextView v = new TextView(this);
        v.setText(t);
        v.setTextSize(t.length() > 2 ? 15 : 21);
        v.setGravity(Gravity.CENTER);
        v.setTextColor(tipo == 2 ? Color.rgb(6, 19, 31) : Color.rgb(238, 244, 252));
        v.setBackground(fondo(tipo == 0 ? Color.rgb(36, 46, 68) : tipo == 1 ? Color.rgb(22, 29, 46) : ac, con(ac, 130), 9));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, dp(48), peso);
        p.setMargins(dp(2.5f), dp(3.5f), dp(2.5f), dp(3.5f));
        v.setLayoutParams(p);
        return v;
    }
    private static int con(int c, int a) { return Color.argb(a, Color.red(c), Color.green(c), Color.blue(c)); }
    private void toque(View v, Runnable r) { v.setOnClickListener(x -> { x.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP); r.run(); }); }

    @Override public View onCreateInputView() {
        ac = Despierto.sp(this).getInt("color", ac);
        todo = new LinearLayout(this);
        todo.setOrientation(LinearLayout.VERTICAL);
        todo.setBackgroundColor(Color.rgb(10, 14, 26));
        todo.setPadding(dp(3), dp(4), dp(3), dp(6));
        if (Build.VERSION.SDK_INT >= 30) todo.setOnApplyWindowInsetsListener((v, in) -> { v.setPadding(dp(3), dp(4), dp(3), dp(6) + in.getInsets(android.view.WindowInsets.Type.navigationBars()).bottom); return in; });
        barra = new LinearLayout(this);
        barra.setOrientation(LinearLayout.VERTICAL);
        todo.addView(barra);
        teclas = new LinearLayout(this);
        teclas.setOrientation(LinearLayout.VERTICAL);
        todo.addView(teclas);
        pintaBarra("");
        pinta();
        return todo;
    }

    private void pinta() {
        if (teclas == null) return;
        teclas.removeAllViews();
        letras.clear();
        tMay = null;
        String[] f = numeros ? NUMEROS : LETRAS;
        for (int i = 0; i < 3; i++) {
            LinearLayout l = new LinearLayout(this);
            if (i == 2 && !numeros) { tMay = tecla("⇧", 1.5f, 1); toque(tMay, this::mayuscula); l.addView(tMay); }
            for (char c : f[i].toCharArray()) l.addView(letra(c));
            if (i == 2) { TextView b = tecla("⌫", 1.5f, 1); b.setContentDescription("Borrar"); borra(b); l.addView(b); }
            teclas.addView(l);
        }
        LinearLayout l = new LinearLayout(this);
        TextView n = tecla(numeros ? "abc" : "123", 1.5f, 1);
        n.setContentDescription(numeros ? "Letras" : "Números y signos");
        toque(n, () -> { numeros = !numeros; pinta(); });
        TextView g = tecla("🌐", 1.2f, 1);
        g.setContentDescription("Volver a mi teclado");
        toque(g, this::otroTeclado);
        g.setOnLongClickListener(v -> { getSystemService(InputMethodManager.class).showInputMethodPicker(); return true; });
        TextView e = tecla("espacio", 4.3f, 0);
        toque(e, this::espacio);
        EditorInfo ei = getCurrentInputEditorInfo();
        int ac2 = ei == null || (ei.imeOptions & EditorInfo.IME_FLAG_NO_ENTER_ACTION) != 0 ? 0 : ei.imeOptions & EditorInfo.IME_MASK_ACTION;
        TextView i = tecla(ac2 == EditorInfo.IME_ACTION_SEARCH ? "🔍" : ac2 == EditorInfo.IME_ACTION_SEND ? "➤" : ac2 > EditorInfo.IME_ACTION_NONE ? "→" : "⏎", 1.6f, 2);
        i.setContentDescription(ac2 == EditorInfo.IME_ACTION_SEARCH ? "Buscar" : ac2 == EditorInfo.IME_ACTION_SEND ? "Enviar" : ac2 > EditorInfo.IME_ACTION_NONE ? "Siguiente" : "Renglón nuevo");
        toque(i, () -> { InputConnection c = getCurrentInputConnection(); if (c == null) return; if (ac2 > EditorInfo.IME_ACTION_NONE) c.performEditorAction(ac2); else pon("\n"); });
        for (View v : new View[]{n, g, letra(','), e, letra('.'), i}) l.addView(v);
        teclas.addView(l);
        rotula();
    }
    private TextView letra(char c) {
        TextView v = tecla(String.valueOf(c), 1, 0);
        letras.put(v, c);
        toque(v, () -> pon(dice(c)));
        String l = LARGAS.get(c);
        if (l != null) v.setOnLongClickListener(x -> { x.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS); String m = mayus || fijas ? l.toUpperCase(java.util.Locale.ROOT) : l; if (m.length() == 1) pon(m); else escoge(m); return true; });
        return v;
    }
    private String dice(char c) { return mayus || fijas ? String.valueOf(c).toUpperCase(java.util.Locale.ROOT) : String.valueOf(c); }
    /** Mayúsculas o minúsculas, sin volver a dibujar las teclas: si no, se perdería el toque de quien escribe rápido. */
    private void rotula() {
        for (Map.Entry<TextView, Character> e : letras.entrySet()) e.getKey().setText(dice(e.getValue()));
        if (tMay == null) return;
        boolean on = mayus || fijas;
        tMay.setText(fijas ? "⇪" : "⇧");
        tMay.setTextColor(on ? Color.rgb(6, 19, 31) : Color.rgb(238, 244, 252));
        tMay.setBackground(fondo(on ? ac : Color.rgb(22, 29, 46), con(ac, 130), 9));
        tMay.setContentDescription(fijas ? "Mayúsculas fijas" : mayus ? "Mayúscula puesta" : "Mayúscula");
    }
    /** Varias opciones para una tecla (ú y ü; los signos del punto), arriba, en la barra. */
    private void escoge(String l) {
        LinearLayout f = new LinearLayout(this);
        for (char c : l.toCharArray()) { TextView t = tecla(String.valueOf(c), 1, 0); toque(t, () -> { pon(String.valueOf(c)); pintaBarra(""); }); f.addView(t); }
        barra.removeAllViews();
        barra.addView(f);
    }

    // ------------------------------------------------------------------ escribir
    private void pon(String t) {
        InputConnection c = getCurrentInputConnection();
        if (c == null) return;
        c.commitText(t, 1);
        tEspacio = 0;
        caja();
    }
    private void espacio() {
        InputConnection c = getCurrentInputConnection();
        if (c == null) return;
        CharSequence a = c.getTextBeforeCursor(2, 0);
        long ya = System.currentTimeMillis();
        if (!secreto && ya - tEspacio < 450 && a != null && a.length() == 2 && a.charAt(1) == ' ' && Character.isLetterOrDigit(a.charAt(0))) { c.deleteSurroundingText(1, 0); c.commitText(". ", 1); tEspacio = 0; }
        else { c.commitText(" ", 1); tEspacio = ya; }
        caja();
    }
    private void mayuscula() { long ya = System.currentTimeMillis(); if (fijas) { fijas = mayus = false; } else if (mayus && ya - tMayus < 500) fijas = true; else mayus = !mayus; tMayus = ya; rotula(); }
    /** La primera letra de cada frase va en mayúscula, si la casilla lo pide. */
    private void caja() {
        InputConnection c = getCurrentInputConnection();
        EditorInfo e = getCurrentInputEditorInfo();
        boolean m = !fijas && !numeros && !secreto && c != null && e != null && (e.inputType & InputType.TYPE_MASK_CLASS) == InputType.TYPE_CLASS_TEXT && c.getCursorCapsMode(e.inputType) != 0;
        if (m != mayus) { mayus = m; rotula(); }
    }
    private void quita() {
        InputConnection c = getCurrentInputConnection();
        if (c == null) return;
        CharSequence s = c.getSelectedText(0);
        if (s != null && s.length() > 0) c.commitText("", 1); else c.deleteSurroundingTextInCodePoints(1, 0);
    }
    @SuppressLint("ClickableViewAccessibility")
    private void borra(View v) {
        Runnable[] r = {null};
        r[0] = () -> { quita(); mano.postDelayed(r[0], 55); };
        v.setOnClickListener(x -> { quita(); caja(); });
        v.setOnTouchListener((x, e) -> {
            if (e.getActionMasked() == MotionEvent.ACTION_DOWN) { x.setPressed(true); x.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP); x.performClick(); mano.postDelayed(r[0], 420); }
            else if (e.getActionMasked() == MotionEvent.ACTION_UP || e.getActionMasked() == MotionEvent.ACTION_CANCEL) { x.setPressed(false); mano.removeCallbacks(r[0]); caja(); }
            return true;
        });
    }
    private void otroTeclado() { if (Build.VERSION.SDK_INT >= 28 && switchToPreviousInputMethod()) return; getSystemService(InputMethodManager.class).showInputMethodPicker(); }

    // ------------------------------------------------------------------ la barra de Jarvis
    private TextView ficha(String t, boolean fuerte, Runnable r) {
        TextView v = new TextView(this);
        v.setText(t);
        v.setTextSize(14.5f);
        v.setGravity(Gravity.CENTER);
        v.setMinHeight(dp(42));
        v.setPadding(dp(15), 0, dp(15), 0);
        v.setTextColor(fuerte ? Color.rgb(6, 19, 31) : Color.rgb(226, 236, 248));
        v.setBackground(fondo(fuerte ? ac : Color.rgb(27, 35, 55), con(ac, 130), 21));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        p.setMargins(dp(3), dp(3), dp(3), dp(5));
        v.setLayoutParams(p);
        toque(v, r);
        return v;
    }
    private TextView nota(String t) { TextView v = new TextView(this); v.setText(t); v.setTextSize(15); v.setTextColor(Color.rgb(220, 231, 245)); v.setPadding(dp(10), dp(8), dp(10), dp(6)); return v; }
    private void pintaBarra(String aviso) {
        if (barra == null) return;
        barra.removeAllViews();
        if (secreto) { barra.addView(nota("Casilla de clave: aquí solo se escribe. Nada sale del teclado.")); return; }
        if (!aviso.isEmpty()) barra.addView(nota(aviso));
        LinearLayout f = new LinearLayout(this);
        f.addView(ficha("Dictar", true, this::dicta));
        if (antes != null) f.addView(ficha("Deshacer", false, this::deshace));
        for (String[] i : IDEAS) f.addView(ficha(i[1], false, () -> pide(i[0])));
        HorizontalScrollView s = new HorizontalScrollView(this);
        s.setHorizontalScrollBarEnabled(false);
        s.addView(f);
        barra.addView(s);
    }
    private void pregunta(String t, TextView... b) {
        barra.removeAllViews();
        ScrollView s = new ScrollView(this) { @Override protected void onMeasure(int w, int h) { super.onMeasure(w, MeasureSpec.makeMeasureSpec(dp(130), MeasureSpec.AT_MOST)); } };
        s.addView(nota(t));
        barra.addView(s);
        LinearLayout f = new LinearLayout(this);
        for (TextView v : b) f.addView(v);
        barra.addView(f);
    }

    /** Lo seleccionado o, si no hay nada seleccionado, todo lo escrito en la casilla. */
    private void pide(String que) {
        InputConnection c = getCurrentInputConnection();
        if (c == null) return;
        CharSequence sel = c.getSelectedText(0);
        deSeleccion = sel != null && sel.length() > 0;
        String t = deSeleccion ? sel.toString() : casilla(c);
        if (t.trim().length() < 2) { pintaBarra("Escribe algo primero, o selecciona un texto."); return; }
        if (t.length() > 4000) { pintaBarra("Es muy largo. Selecciona una parte."); return; }
        String id = "k" + System.nanoTime();
        espero = id;
        pregunta("Pensando…", ficha("Cancelar", false, () -> { espero = ""; pintaBarra(""); }));
        try {
            Motor m = Motor.de(this);
            m.carga();
            m.eventoListo("teclado", new JSONObject().put("id", id).put("que", que).put("texto", t).toString(), 60);
        } catch (JSONException e) { espero = ""; }
        mano.postDelayed(() -> { if (id.equals(espero)) { espero = ""; pintaBarra("La IA no respondió. Inténtalo otra vez."); } }, 60_000);
    }
    private static String casilla(InputConnection c) { ExtractedText e = c.getExtractedText(new ExtractedTextRequest(), 0); return e == null || e.text == null ? "" : e.text.toString(); }
    /** Lo que contestó la IA: se muestra antes de tocar lo escrito. */
    static void da(String id, String texto, String error) {
        Teclado t = yo;
        if (t != null) t.mano.post(() -> {
            if (!id.equals(espero)) return;
            espero = "";
            if (texto.isEmpty()) { t.pintaBarra(error.isEmpty() ? "No pude con ese texto." : error); return; }
            t.propuesta = texto;
            t.pregunta(texto, t.ficha("Usar", true, t::usa), t.ficha("Descartar", false, () -> { t.propuesta = null; t.pintaBarra(""); }));
        });
    }
    private void usa() {
        InputConnection c = getCurrentInputConnection();
        String p = propuesta;
        propuesta = null;
        if (c == null || p == null) return;
        antes = casilla(c);
        cambia(c, p, deSeleccion);
        pintaBarra("");
    }
    private static void cambia(InputConnection c, String t, boolean sel) {
        c.beginBatchEdit();
        if (!sel) { c.finishComposingText(); c.setSelection(0, casilla(c).length()); }
        c.commitText(t, 1);
        c.endBatchEdit();
    }
    private void deshace() { InputConnection c = getCurrentInputConnection(); if (c != null && antes != null) cambia(c, antes, false); antes = null; pintaBarra(""); }

    // ------------------------------------------------------------------ dictar
    private void dicta() {
        if (sr != null) { sr.stopListening(); return; }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) { pintaBarra("Abre Jarvis, toca el micrófono una vez y permítelo. Después puedes dictar aquí."); return; }
        if (!Reconoce.hay(this)) { pintaBarra("Este celular no tiene reconocimiento de voz. Instala o actualiza la app de Google."); return; }
        Oido.pausa("teclado");
        sr = Reconoce.crea(this);
        List<String> ya = new ArrayList<>();
        Runnable muestra = () -> pregunta(ya.isEmpty() ? "Te escucho…" : ya.get(0), ficha("Listo", true, () -> { if (sr != null) sr.stopListening(); }), ficha("Cancelar", false, () -> { calla(); pintaBarra(""); }));
        muestra.run();
        sr.setRecognitionListener(new RecognitionListener() {
            private String uno(Bundle b) { ArrayList<String> l = b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION); return l == null || l.isEmpty() || l.get(0) == null ? "" : l.get(0); }
            @Override public void onPartialResults(Bundle b) { String t = uno(b); if (!t.isEmpty() && sr != null) { ya.clear(); ya.add(t); muestra.run(); } }
            @Override public void onResults(Bundle b) { String t = uno(b); calla(); pintaBarra(""); if (!t.isEmpty()) dictado(t); }
            @Override public void onError(int e) { calla(); pintaBarra(e == SpeechRecognizer.ERROR_NO_MATCH || e == SpeechRecognizer.ERROR_SPEECH_TIMEOUT ? "No te oí. Toca «Dictar» y repite." : "No pude oírte esta vez."); }
            @Override public void onReadyForSpeech(Bundle b) { }
            @Override public void onBeginningOfSpeech() { }
            @Override public void onRmsChanged(float v) { }
            @Override public void onBufferReceived(byte[] b) { }
            @Override public void onEndOfSpeech() { }
            @Override public void onEvent(int t, Bundle b) { }
        });
        sr.startListening(new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM).putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-CO").putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true));
    }
    private void dictado(String t) {
        InputConnection c = getCurrentInputConnection();
        if (c == null) return;
        CharSequence a = c.getTextBeforeCursor(1, 0);
        EditorInfo e = getCurrentInputEditorInfo();
        if (e != null && c.getCursorCapsMode(e.inputType) != 0) t = t.substring(0, 1).toUpperCase(java.util.Locale.ROOT) + t.substring(1);
        pon((a != null && a.length() > 0 && !Character.isWhitespace(a.charAt(0)) ? " " : "") + t);
    }
    private void calla() { if (sr != null) { sr.destroy(); sr = null; } Oido.sigue("teclado"); }

    // ------------------------------------------------------------------ entrar y salir de cada casilla
    @Override public void onStartInputView(EditorInfo e, boolean otra) {
        super.onStartInputView(e, otra);
        int cl = e.inputType & InputType.TYPE_MASK_CLASS, va = e.inputType & InputType.TYPE_MASK_VARIATION;
        secreto = (cl == InputType.TYPE_CLASS_TEXT && (va == InputType.TYPE_TEXT_VARIATION_PASSWORD || va == InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD || va == InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD)) || (cl == InputType.TYPE_CLASS_NUMBER && va == InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        numeros = cl == InputType.TYPE_CLASS_NUMBER || cl == InputType.TYPE_CLASS_PHONE || cl == InputType.TYPE_CLASS_DATETIME;
        mayus = fijas = false;
        if (!otra) { antes = null; espero = ""; propuesta = null; }
        ac = Despierto.sp(this).getInt("color", ac);
        if (propuesta == null && espero.isEmpty()) pintaBarra("");
        pinta();
        caja();
    }
    @Override public void onFinishInputView(boolean fin) {
        super.onFinishInputView(fin);
        calla();
        mano.postDelayed(() -> { Motor m = Motor.actual(); if (m != null) m.siSobra(); }, 90_000);      // la página solo se queda viva un rato por si vuelves a usarlo
    }
    @Override public boolean onEvaluateFullscreenMode() { return false; }

    static boolean encendido(Context c) { for (android.view.inputmethod.InputMethodInfo i : c.getSystemService(InputMethodManager.class).getEnabledInputMethodList()) if (i.getPackageName().equals(c.getPackageName())) return true; return false; }
}
