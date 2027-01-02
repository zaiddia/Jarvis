package co.zaiddia.jarvis;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.GestureDescription;
import android.annotation.SuppressLint;
import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityWindowInfo;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/**
 * Las «manos» de Jarvis en otras aplicaciones: leer los textos y botones de la pantalla, tocar, escribir y desplazar. Solo hace algo mientras hay un
 * encargo en marcha, con un aviso a la vista para pararlo. Los límites están aquí y no en la IA: no entra a bancos, pagos, claves ni ajustes; no lee ni
 * escribe en casillas de clave; y un botón que envía, compra, borra o no tiene nombre no se toca sin el sí de la persona.
 */
public final class Manos extends AccessibilityService {
    private static final Pattern DELICADO = Pattern.compile("\\b(?:envia\\w*|enviar|send|manda\\w*|publica\\w*|post|tweet|comparti\\w*|share|responde\\w*|reply|coment\\w*|paga\\w*|pay|compra\\w*|buy|checkout|order|pedido|pedir|ordena\\w*|transfer\\w*|retira\\w*|recarga\\w*|dona\\w*|suscri\\w*|subscri\\w*|borra\\w*|elimina\\w*|delete|remove|quita\\w*|descart\\w*|vacia\\w*|confirm\\w*|acepta\\w*|accept|agree|autoriz\\w*|permit\\w*|allow|instala\\w*|install|desinstala\\w*|llama\\w*|call|videollamada\\w*|videocall|firma\\w*|sign|reserva\\w*|book|bloquea\\w*|block|reporta\\w*|report|denuncia\\w*|salir del grupo|cerrar sesion|log ?out|finaliza\\w*|submit|aplica\\w*|solicita\\w*|seguir|follow|unirse|join|like|me gusta|reacciona\\w*)\\b");
    private static final Pattern PROHIBIDO = Pattern.compile("banc(?:o|a|olombia|amiga)|bank|davivienda|daviplata|nequi|bbva|\\bnu\\b|nubank|lulo|movii|dale\\b|paypal|payu|\\bpse\\b|wallet|walletnfcrel|billetera|binance|coinbase|cripto|crypto|trading|broker|authenticator|autenticador|bitwarden|lastpass|1password|keepass|dashlane|passwordmanager|credential|permissioncontroller|packageinstaller|com\\.android\\.settings|com\\.android\\.vending|com\\.android\\.systemui|securitycenter|safecenter|co\\.zaiddia\\.jarvis|ajustes|configuracion");
    @SuppressLint("StaticFieldLeak")
    private static volatile Manos yo;
    private static volatile boolean activa;
    private static volatile String permitida = "";

    private final Handler mano = new Handler(Looper.getMainLooper());
    private final List<AccessibilityNodeInfo> nodos = new ArrayList<>();
    private final List<String> nombres = new ArrayList<>();
    private LinearLayout aviso;

    static boolean listas() { return yo != null; }
    static boolean activa() { return activa; }

    @Override protected void onServiceConnected() { yo = this; }
    @Override public void onAccessibilityEvent(AccessibilityEvent e) { /* no vigila nada: solo mira cuando hay un encargo */ }
    @Override public void onInterrupt() { }
    @Override public boolean onUnbind(android.content.Intent i) { termina(); yo = null; return super.onUnbind(i); }
    @Override public void onDestroy() { if (yo == this) yo = null; activa = false; super.onDestroy(); }

    private static String llano(String t) { return Normalizer.normalize(t, Normalizer.Form.NFD).replaceAll("\\p{M}+", "").toLowerCase(Locale.ROOT); }
    /** ¿Ese botón hace algo que no tiene vuelta atrás? Lógica pura. */
    static boolean delicado(String t) { return t.trim().isEmpty() || DELICADO.matcher(llano(t).replace('_', ' ')).find(); }
    static boolean prohibida(String paquete, String nombre) { return PROHIBIDO.matcher(llano(paquete)).find() || PROHIBIDO.matcher(llano(nombre)).find(); }
    private String nombre(String p) { try { PackageManager m = getPackageManager(); return m.getApplicationLabel(m.getApplicationInfo(p, 0)).toString(); } catch (PackageManager.NameNotFoundException e) { return p; } }

    // ------------------------------------------------------------------ lo que se le puede pedir (desde un hilo de trabajo)
    static Object hace(Motor a, JSONObject d) throws Exception {
        Manos m = yo;
        String haz = d.getString("haz");
        if (haz.equals("listas")) return m != null;
        if (m == null) throw new IOException("Para manejar otras aplicaciones, enciende «Manejar otras aplicaciones» en Ajustes › Poderes del teléfono.");
        switch (haz) {
            case "empieza": {
                String p = d.getString("paquete");
                if (prohibida(p, m.nombre(p))) throw new IOException("Por seguridad no manejo esa aplicación: bancos, pagos, claves y ajustes son solo tuyos.");
                permitida = p;
                activa = true;
                m.mano.post(() -> m.avisa("Jarvis está manejando " + m.nombre(p), false));
                return m.nombre(p);
            }
            case "termina": m.termina(); return true;
            case "deja": { String p = d.getString("paquete"); if (prohibida(p, m.nombre(p))) return false; permitida = p; return true; }
            case "avisa": { String t = d.getString("texto"); boolean s = d.optBoolean("siNo"); m.mano.post(() -> m.avisa(t, s)); return true; }
            default:
        }
        if (!activa) throw new IOException("El encargo ya se paró.");
        switch (haz) {
            case "mira": return m.mira();
            case "toca": return m.toca(d.getInt("n"), d.optBoolean("si"));
            case "escribe": return m.escribe(d.getInt("n"), d.getString("texto"));
            case "desliza": return m.desliza(d.optString("a", "abajo"));
            case "atras": { m.cuida(); return m.performGlobalAction(GLOBAL_ACTION_BACK); }
            default: throw new IOException("No sé hacer eso.");
        }
    }
    private void termina() { activa = false; permitida = ""; synchronized (nodos) { nodos.clear(); nombres.clear(); } mano.post(this::quitaAviso); }

    // ------------------------------------------------------------------ mirar
    /** La ventana de la aplicación que está delante (no la burbuja ni el aviso de Jarvis). */
    private AccessibilityNodeInfo raiz() {
        AccessibilityNodeInfo r = null;
        for (AccessibilityWindowInfo w : getWindows()) {
            if (w.getType() != AccessibilityWindowInfo.TYPE_APPLICATION) continue;
            AccessibilityNodeInfo n = w.getRoot();
            if (n == null || n.getPackageName() == null) continue;
            if (w.isActive() || w.isFocused() || r == null) r = n;
            if (w.isFocused()) break;
        }
        return r;
    }
    /** Antes de tocar algo: que siga delante la aplicación permitida. */
    private AccessibilityNodeInfo cuida() throws IOException {
        AccessibilityNodeInfo r = raiz();
        if (r == null) throw new IOException("No veo ninguna aplicación en la pantalla.");
        if (!permitida.contentEquals(r.getPackageName())) throw new IOException("Cambió la aplicación de la pantalla.");
        return r;
    }
    private JSONObject mira() throws JSONException, IOException {
        AccessibilityNodeInfo r = raiz();
        if (r == null) throw new IOException("No veo ninguna aplicación en la pantalla.");
        String p = r.getPackageName().toString(), n = nombre(p);
        JSONObject s = new JSONObject().put("paquete", p).put("app", n);
        if (prohibida(p, n)) return s.put("prohibida", true);
        if (!p.equals(permitida)) return s.put("otra", true);
        JSONArray l = new JSONArray();
        synchronized (nodos) { nodos.clear(); nombres.clear(); recorre(r, l, 0); }
        return s.put("l", l);
    }
    private static String corto(CharSequence t, int k) { String s = t == null ? "" : t.toString().replaceAll("\\s+", " ").trim(); return s.length() > k ? s.substring(0, k) + "…" : s; }
    private static String dice(AccessibilityNodeInfo n) { String t = corto(n.getText(), 160), d = corto(n.getContentDescription(), 120); return t.isEmpty() ? d : d.isEmpty() || d.equals(t) ? t : t + " (" + d + ")"; }
    /** El nombre de un botón puede estar en los textos que lleva dentro. */
    private static void junta(AccessibilityNodeInfo n, StringBuilder s, int hondo) {
        if (n == null || hondo > 6 || s.length() > 160 || n.isPassword()) return;
        String t = dice(n);
        if (!t.isEmpty()) s.append(s.length() > 0 ? " · " : "").append(t);
        for (int i = 0; i < n.getChildCount(); i++) { AccessibilityNodeInfo h = n.getChild(i); if (h != null && !h.isClickable() && !h.isEditable()) junta(h, s, hondo + 1); }
    }
    private void recorre(AccessibilityNodeInfo n, JSONArray l, int hondo) throws JSONException {
        if (n == null || hondo > 45 || l.length() >= 110 || !n.isVisibleToUser()) return;
        boolean toca = n.isClickable() && n.isEnabled(), edita = n.isEditable();
        if (n.isPassword()) { l.put(new JSONObject().put("t", "Casilla de clave: la llena la persona")); return; }
        if (toca || edita) {
            StringBuilder s = new StringBuilder();
            junta(n, s, 0);
            String t = corto(s, 180), id = n.getViewIdResourceName();
            id = id == null ? "" : id.substring(id.lastIndexOf('/') + 1).replace('_', ' ');
            JSONObject o = new JSONObject().put("n", nodos.size()).put("t", t.isEmpty() && !id.isEmpty() ? "[" + id + "]" : t);
            if (edita) { o.put("escribe", true); if (n.getHintText() != null) o.put("pista", corto(n.getHintText(), 60)); }
            if (n.isCheckable()) o.put("marcado", n.isChecked());
            nodos.add(n);
            nombres.add(t.isEmpty() ? id : t);
            l.put(o);
            for (int i = 0; i < n.getChildCount(); i++) { AccessibilityNodeInfo h = n.getChild(i); if (h != null && (h.isClickable() || h.isEditable() || hondo(h))) recorre(h, l, hondo + 1); }
            return;
        }
        String t = dice(n);
        if (!t.isEmpty()) l.put(new JSONObject().put("t", t));
        for (int i = 0; i < n.getChildCount(); i++) recorre(n.getChild(i), l, hondo + 1);
    }
    private static boolean hondo(AccessibilityNodeInfo n) { for (int i = 0; i < n.getChildCount(); i++) { AccessibilityNodeInfo h = n.getChild(i); if (h != null && (h.isClickable() || h.isEditable())) return true; } return false; }

    // ------------------------------------------------------------------ actuar
    private AccessibilityNodeInfo nodo(int n) throws IOException {
        cuida();
        synchronized (nodos) {
            if (n < 0 || n >= nodos.size()) throw new IOException("Ese botón no está en la pantalla.");
            AccessibilityNodeInfo x = nodos.get(n);
            if (!x.refresh() || !x.isVisibleToUser()) throw new IOException("Ese botón ya no está en la pantalla.");
            return x;
        }
    }
    private Object toca(int n, boolean si) throws Exception {
        AccessibilityNodeInfo x = nodo(n);
        StringBuilder s = new StringBuilder();
        junta(x, s, 0);
        String id = x.getViewIdResourceName(), t = s.toString();
        id = id == null ? "" : id.substring(id.lastIndexOf('/') + 1).replaceAll("([a-z])([A-Z])", "$1 $2");
        String antes;
        synchronized (nodos) { antes = nombres.get(n); }
        if (!si && (delicado(t.isEmpty() ? id : t) || (!id.isEmpty() && delicado(id)) || delicado(antes))) return new JSONObject().put("pide", t.isEmpty() ? "un botón sin nombre" : "«" + corto(t, 70) + "»");
        if (x.performAction(AccessibilityNodeInfo.ACTION_CLICK)) return new JSONObject().put("ok", true);
        Rect r = new Rect();
        x.getBoundsInScreen(r);
        return new JSONObject().put("ok", gesto(r.centerX(), r.centerY(), r.centerX(), r.centerY(), 60));
    }
    private Object escribe(int n, String t) throws Exception {
        AccessibilityNodeInfo x = nodo(n);
        if (!x.isEditable() || x.isPassword()) throw new IOException("Ahí no se puede escribir.");
        Bundle b = new Bundle();
        b.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, t);
        x.performAction(AccessibilityNodeInfo.ACTION_FOCUS);
        if (!x.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, b)) throw new IOException("Esa aplicación no me deja escribir ahí.");
        return new JSONObject().put("ok", true);
    }
    private Object desliza(String a) throws Exception {
        Rect r = new Rect();
        cuida().getBoundsInScreen(r);
        int x = r.centerX(), y = r.centerY(), h = r.height() / 4, w = r.width() / 3;
        return new JSONObject().put("ok", switch (a) { case "arriba" -> gesto(x, y - h, x, y + h, 320); case "izquierda" -> gesto(x - w, y, x + w, y, 260); case "derecha" -> gesto(x + w, y, x - w, y, 260); default -> gesto(x, y + h, x, y - h, 320); });
    }
    private boolean gesto(int x0, int y0, int x1, int y1, long ms) throws InterruptedException {
        Path p = new Path();
        p.moveTo(x0, y0);
        if (x0 != x1 || y0 != y1) p.lineTo(x1, y1);
        java.util.concurrent.CompletableFuture<Boolean> f = new java.util.concurrent.CompletableFuture<>();
        if (!dispatchGesture(new GestureDescription.Builder().addStroke(new GestureDescription.StrokeDescription(p, 0, ms)).build(), new GestureResultCallback() {
            @Override public void onCompleted(GestureDescription g) { f.complete(true); }
            @Override public void onCancelled(GestureDescription g) { f.complete(false); }
        }, mano)) return false;
        try { return f.get(3, java.util.concurrent.TimeUnit.SECONDS); } catch (java.util.concurrent.ExecutionException | java.util.concurrent.TimeoutException e) { return false; }
    }

    // ------------------------------------------------------------------ el aviso a la vista
    private int dp(float v) { return Math.round(v * getResources().getDisplayMetrics().density); }
    private void quitaAviso() { if (aviso != null) { getSystemService(WindowManager.class).removeView(aviso); aviso = null; } }
    private static long ultimo;
    private TextView boton(String t, boolean fuerte, String que) {
        TextView b = new TextView(this);
        b.setText(t);
        b.setTextSize(15);
        b.setGravity(Gravity.CENTER);
        b.setMinHeight(dp(44));
        b.setMinWidth(dp(64));
        b.setPadding(dp(16), 0, dp(16), 0);
        int ac = Despierto.sp(this).getInt("color", Color.rgb(79, 195, 247));
        b.setTextColor(fuerte ? Color.rgb(6, 19, 31) : ac);
        if (fuerte) { GradientDrawable g = new GradientDrawable(); g.setColor(ac); g.setCornerRadius(dp(22)); b.setBackground(g); }
        b.setFilterTouchesWhenObscured(true);               // otra aplicación no puede tapar el botón para robarse el toque
        b.setOnClickListener(v -> {
            if (SystemClock.uptimeMillis() - ultimo < 500) return;      // recién apareció: nadie alcanzó a leerlo
            Motor m = Motor.actual();
            if (que.equals("para")) termina();
            if (m != null) m.evento("manos", que);
        });
        return b;
    }
    private void avisa(String t, boolean siNo) {
        quitaAviso();
        if (!activa) return;
        LinearLayout f = new LinearLayout(this);
        f.setOrientation(siNo ? LinearLayout.VERTICAL : LinearLayout.HORIZONTAL);
        f.setGravity(Gravity.CENTER_VERTICAL);
        f.setPadding(dp(18), dp(siNo ? 14 : 4), dp(8), dp(siNo ? 8 : 4));
        GradientDrawable g = new GradientDrawable();
        g.setColor(Color.argb(244, 12, 18, 34));
        g.setCornerRadius(dp(26));
        g.setStroke(dp(1), Color.argb(150, 190, 230, 255));
        f.setBackground(g);
        TextView x = new TextView(this);
        x.setText(t);
        x.setTextSize(siNo ? 16 : 14);
        x.setMaxLines(siNo ? 8 : 1);
        x.setEllipsize(android.text.TextUtils.TruncateAt.END);
        x.setTextColor(Color.rgb(236, 243, 251));
        f.addView(x, siNo ? new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT) : new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1));
        if (siNo) { LinearLayout b = new LinearLayout(this); b.setGravity(Gravity.END); b.setPadding(0, dp(8), 0, 0); b.addView(boton("No", false, "no")); b.addView(boton("Sí", true, "si")); f.addView(b, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT)); }
        else f.addView(boton("Parar", false, "para"));
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(Math.min(dp(460), getResources().getDisplayMetrics().widthPixels - dp(24)), WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT);
        p.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        p.y = dp(44);
        aviso = f;
        ultimo = SystemClock.uptimeMillis();
        getSystemService(WindowManager.class).addView(f, p);
    }
}
