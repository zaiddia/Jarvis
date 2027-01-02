package co.zaiddia.jarvis;

import android.util.Base64;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Iterator;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/** Las conexiones. Una clave solo viaja a la dirección para la que se guardó, y http solo se permite dentro de la red de la casa. */
final class Red {
    private static final Pattern HUECO = Pattern.compile("\\{\\{([a-z_]+)\\}\\}");
    private static final byte[] AAD = "jarvis".getBytes(StandardCharsets.UTF_8);
    private static final int TOPE = 12_000_000;

    static boolean privada(String h) {
        Matcher m = Pattern.compile("^(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})$").matcher(h);
        if (!m.matches()) return h.equals("localhost") || h.endsWith(".local");
        int a = Integer.parseInt(m.group(1)), b = Integer.parseInt(m.group(2));
        return a == 10 || a == 127 || (a == 192 && b == 168) || (a == 172 && b >= 16 && b <= 31) || (a == 100 && b >= 64 && b <= 127);
    }

    /** No se pudo ni abrir la conexión: nada llegó al otro lado, así que se puede intentar por otro camino sin repetir la orden. */
    static final class SinLlegar extends IOException { SinLlegar(String m) { super(m); } }
    @android.annotation.SuppressLint("StaticFieldLeak")      // es el contexto de la aplicación
    static volatile android.content.Context app;
    private static volatile Cerca.Sitio buena;              // por dónde contestó el PC la última vez

    interface Linea { void llega(String l); }
    private static final java.util.Map<String, HttpURLConnection> abiertas = new java.util.concurrent.ConcurrentHashMap<>();
    static JSONObject pedir(JSONObject d, JSONObject secretos) throws Exception { return pedir(d, secretos, null); }
    /** Deja de recibir una respuesta que venía a pedazos. */
    static void corta(String id) { HttpURLConnection c = abiertas.remove(id); if (c != null) new Thread(c::disconnect).start(); }
    /** Saluda al servidor antes de necesitarlo: la primera respuesta se ahorra ese tiempo. */
    static void calienta(String host) {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL("https://" + host + "/").openConnection();
            c.setConnectTimeout(5000);
            c.setReadTimeout(5000);
            c.setInstanceFollowRedirects(false);
            int st = c.getResponseCode();
            try (InputStream in = st >= 400 ? c.getErrorStream() : c.getInputStream()) { if (in != null) todo(in, 400_000); }
        } catch (IOException e) { /* sin internet: ya se verá al pedir */ }
    }

    /** Con «l», cada renglón de la respuesta se entrega apenas llega. */
    static JSONObject pedir(JSONObject d, JSONObject secretos, Linea l) throws Exception {
        URL u = new URL(d.getString("url"));
        String host = u.getHost().toLowerCase(java.util.Locale.ROOT), pr = u.getProtocol();
        if (!pr.equals("https") && !(pr.equals("http") && privada(host))) throw new IOException("Esa dirección no es segura (http).");
        android.net.Network red = d.opt("red") instanceof android.net.Network n ? n : null;
        HttpURLConnection c = (HttpURLConnection) (red == null ? u.openConnection() : red.openConnection(u));
        String fl = l == null ? "" : d.optString("flujo");
        boolean bien = false;
        try {
            if (!fl.isEmpty()) abiertas.put(fl, c);
            int t = d.optInt("espera", 25) * 1000;
            c.setConnectTimeout(Math.min(t, 10000));
            c.setReadTimeout(t);
            c.setInstanceFollowRedirects(false);
            c.setRequestProperty("User-Agent", "JarvisAndroid/" + BuildConfig.VERSION_NAME + " (https://github.com/zaiddia/Jarvis)");
            JSONObject h = d.optJSONObject("headers");
            if (h != null) for (Iterator<String> it = h.keys(); it.hasNext(); ) {
                String k = it.next();
                c.setRequestProperty(k, rellenar(h.getString(k), secretos, host));
            }
            String body = d.optString("body", "");
            c.setRequestMethod(d.optString("method", "GET"));
            if (!body.isEmpty()) {
                byte[] b = body.getBytes(StandardCharsets.UTF_8);
                c.setDoOutput(true);
                c.setFixedLengthStreamingMode(b.length);
                if (privada(host)) llega(c);
                try (OutputStream o = c.getOutputStream()) { o.write(b); }
            }
            int st = c.getResponseCode();
            try (InputStream in = st >= 400 ? c.getErrorStream() : c.getInputStream()) {
                if (l != null && st == 200 && in != null) {
                    java.io.BufferedReader r = new java.io.BufferedReader(new java.io.InputStreamReader(in, StandardCharsets.UTF_8));
                    for (String x; (x = r.readLine()) != null; ) if (!x.isEmpty()) l.llega(x);
                    bien = true;
                    return new JSONObject().put("status", 200).put("text", "");
                }
                String ir = st >= 300 && st < 400 ? c.getHeaderField("Location") : null;
                JSONObject r = new JSONObject().put("status", st).put("ir", ir == null ? "" : ir).put("text", in == null ? "" : new String(todo(in, TOPE), StandardCharsets.UTF_8));
                bien = true;
                return r;
            }
        } catch (java.net.SocketTimeoutException e) {
            throw new IOException("No respondió a tiempo.");
        } catch (java.net.UnknownHostException | java.net.ConnectException | java.net.NoRouteToHostException e) {
            throw new IOException(privada(host) ? "No contesta en la wifi." : "Sin internet.");
        } finally {
            if (!fl.isEmpty()) abiertas.remove(fl);
            if (!bien) c.disconnect();                     // si salió bien, la conexión queda lista para la próxima y responde antes
        }
    }

    private static void llega(HttpURLConnection c) throws IOException {
        try { c.connect(); } catch (java.net.SocketTimeoutException | java.net.SocketException | java.net.UnknownHostException e) { throw new SinLlegar("No contesta en la wifi."); }
    }

    /** Igual que pedir, pero si la clave se quedó sin cuota (o no sirve) y hay otra guardada, sigue con esa sin que se note. */
    static JSONObject conLlaves(JSONObject d, JSONObject secretos, Linea l) throws Exception {
        String clave = "", v = "";
        JSONObject h = d.optJSONObject("headers");
        if (h != null) for (Iterator<String> it = h.keys(); it.hasNext(); ) { Matcher m = HUECO.matcher(h.getString(it.next())); if (m.find() && m.group(1).startsWith("clave_") && secretos.optJSONObject(m.group(1)) != null) v = secretos.getJSONObject(m.group(1)).getString("v"); }
        for (int n = Llaves.lista(v).size(); ; n--) {
            clave = Llaves.activa(v, System.currentTimeMillis());
            JSONObject r = pedir(d, secretos, l);
            int c = d.optBoolean("aparte") || clave.isEmpty() || r.getInt("status") == 200 ? 0 : Llaves.culpa(r.getInt("status"), r.optString("text"));
            if (c == 0 || !Llaves.castiga(v, clave, c, System.currentTimeMillis()) || n <= 1) return r;
        }
    }

    private static volatile long desfase;               // cuánto se adelanta el reloj del PC, en milisegundos

    /**
     * Una petición al PC dentro de un sobre cifrado (AES-GCM). La llave sale del código del QR, que no viaja. Prueba primero por donde contestó la
     * última vez; si no llega, todas las direcciones que dio el QR a la vez, y por último internet (si el PC lo permite y es una orden).
     */
    static JSONObject sobre(JSONObject d, JSONObject secretos) throws Exception {
        JSONObject s = secretos.optJSONObject("pc");
        if (s == null) throw new IOException("Falta conectar el PC.");
        URL base = new URL(d.getString("base"));
        int puerto = base.getPort() < 0 ? base.getDefaultPort() : base.getPort();
        java.util.LinkedHashSet<String> hs = new java.util.LinkedHashSet<>();
        hs.add(base.getHost());
        org.json.JSONArray mas = d.optJSONArray("bases");
        for (int i = 0; mas != null && i < mas.length(); i++) hs.add(mas.getString(i));
        hs.removeIf(h -> !privada(h) && !h.equalsIgnoreCase(s.optString("h")));      // el sobre solo sale hacia la red de la casa, o hacia la dirección del QR
        if (hs.isEmpty()) throw new IOException("Ese código no es de ese PC.");
        String v = s.getString("v"), ruta = d.getString("ruta");
        Cerca.Sitio q = buena;
        if (q == null || q.puerto() != puerto || !hs.contains(q.host())) q = null;
        for (int vez = 0; vez < 2; vez++) {
            if (q == null) q = Cerca.primera(app, new java.util.ArrayList<>(hs), puerto, 2500);
            if (q == null) break;
            try {
                JSONObject r = porWifi(base.getProtocol(), q, v, d);
                buena = q;
                return r.put("host", q.host()).put("via", "wifi");
            } catch (SinLlegar e) { buena = q = null; }
        }
        if (d.optBoolean("net") && (ruta.equals("/api/estado") || ruta.equals("/api/orden") || ruta.equals("/api/aprobar")))
            return new JSONObject().put("status", 200).put("text", Relevo.pide(v, ruta, d.getJSONObject("cuerpo"), d.optInt("espera", 20)).toString()).put("via", "internet");
        throw new IOException(d.optBoolean("net") ? "Eso solo funciona en la misma wifi que el PC." : "No contesta en la wifi.");
    }
    private static JSONObject porWifi(String pr, Cerca.Sitio q, String codigo, JSONObject d) throws Exception {
        byte[] llave = MessageDigest.getInstance("SHA-256").digest(("jarvis-sobre-v1:" + codigo).getBytes(StandardCharsets.UTF_8));
        SecretKeySpec k = new SecretKeySpec(llave, "AES");
        for (int vez = 0; ; vez++) {
            JSONObject carta = new JSONObject().put("ruta", d.getString("ruta")).put("cuerpo", d.getJSONObject("cuerpo")).put("id", UUID.randomUUID().toString())
                    .put("t", (System.currentTimeMillis() + desfase) / 1000.0);
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.ENCRYPT_MODE, k);
            c.updateAAD(AAD);
            byte[] ct = c.doFinal(carta.toString().getBytes(StandardCharsets.UTF_8));
            JSONObject r = pedir(new JSONObject().put("url", pr + "://" + q.host() + ":" + q.puerto() + "/api/sobre").put("method", "POST").put("espera", d.optInt("espera", 8)).put("red", q.red())
                    .put("headers", new JSONObject().put("Content-Type", "application/json"))
                    .put("body", new JSONObject().put("iv", b64(c.getIV())).put("ct", b64(ct)).toString()), new JSONObject());
            if (r.getInt("status") == 409 && vez == 0) {            // los relojes no coinciden: se ajusta y se repite una vez
                double h = new JSONObject(r.getString("text")).optDouble("hora", 0);
                if (h > 0) { desfase = (long) (h * 1000) - System.currentTimeMillis(); continue; }
            }
            if (r.getInt("status") != 200) return r.put("text", "");
            JSONObject v = new JSONObject(r.getString("text"));
            c.init(Cipher.DECRYPT_MODE, k, new GCMParameterSpec(128, Base64.decode(v.getString("iv"), Base64.NO_WRAP)));
            c.updateAAD(AAD);
            return r.put("text", new String(c.doFinal(Base64.decode(v.getString("ct"), Base64.NO_WRAP)), StandardCharsets.UTF_8));
        }
    }
    /** El módem le cambió la dirección al PC: se busca en la red y se reconoce porque es el único que abre el sobre. → la dirección, o "". */
    static String buscaPc(int puerto, JSONObject secretos) throws Exception {
        JSONObject s = secretos.optJSONObject("pc");
        if (s == null) throw new IOException("Falta conectar el PC.");
        for (Cerca.Sitio q : Cerca.busca(app, puerto)) {
            try {
                if (porWifi("http", q, s.getString("v"), new JSONObject().put("ruta", "/api/estado").put("cuerpo", new JSONObject()).put("espera", 8)).getInt("status") == 200) { buena = q; return q.host(); }
            } catch (Exception e) { /* era otro aparato */ }
        }
        return "";
    }
    private static String b64(byte[] b) { return Base64.encodeToString(b, Base64.NO_WRAP); }

    private static String rellenar(String v, JSONObject secretos, String host) throws Exception {
        Matcher m = HUECO.matcher(v);
        StringBuffer sb = new StringBuffer();
        while (m.find()) {
            JSONObject s = secretos.optJSONObject(m.group(1));
            if (s == null) throw new IOException("Falta la clave.");
            if (!s.getString("h").equalsIgnoreCase(host)) throw new IOException("Esa clave no es para esa dirección.");
            m.appendReplacement(sb, Matcher.quoteReplacement(m.group(1).startsWith("clave_") ? Llaves.activa(s.getString("v"), System.currentTimeMillis()) : s.getString("v")));
        }
        m.appendTail(sb);
        return sb.toString();
    }

    static byte[] todo(InputStream in, int tope) throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        byte[] b = new byte[16384];
        for (int n; (n = in.read(b)) > 0; ) {
            o.write(b, 0, n);
            if (o.size() > tope) throw new IOException("Es demasiado grande.");
        }
        return o.toByteArray();
    }

    private Red() { }
}
