package co.zaiddia.jarvis;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.Socket;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.SSLSocketFactory;

/** Gmail con la clave de aplicación de cada quien: ver, leer (sin marcar como leído) y enviar. Habla directo con Google. Java puro: se prueba fuera del teléfono. */
final class Correo implements AutoCloseable {
    interface Linea { Socket abre(String host, int puerto) throws IOException; }
    static Linea linea = (h, p) -> {
        SSLSocket s = (SSLSocket) SSLSocketFactory.getDefault().createSocket(h, p);
        s.setSoTimeout(25000);
        s.startHandshake();
        if (!HttpsURLConnection.getDefaultHostnameVerifier().verify(h, s.getSession())) { s.close(); throw new IOException("El certificado no es de Google."); }
        return s;
    };
    private final Socket s;
    private final InputStream in;
    private final OutputStream out;
    private int n;

    private Correo(String host, int puerto) throws IOException { s = linea.abre(host, puerto); in = new BufferedInputStream(s.getInputStream()); out = s.getOutputStream(); }
    @Override public void close() { try { s.close(); } catch (IOException e) { /* ya */ } }

    private byte[] renglon() throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        for (int c; (c = in.read()) != '\n'; ) { if (c < 0) throw new IOException("Gmail cortó la conexión."); if (c != '\r') o.write(c); if (o.size() > 1_000_000) throw new IOException("Gmail respondió algo que no entiendo."); }
        return o.toByteArray();
    }
    private void manda(String t) throws IOException { out.write((t + "\r\n").getBytes(StandardCharsets.UTF_8)); out.flush(); }
    private static String dato(String t) throws IOException { if (t.matches("(?s).*[\\r\\n\\x00].*")) throw new IOException("Ese texto no es válido."); return "\"" + t.replace("\\", "\\\\").replace("\"", "\\\"") + "\""; }

    private static final Pattern LIT = Pattern.compile("\\{(\\d+)\\}$");
    /** Una orden IMAP. Devuelve los renglones; lo que viene en bloque queda como un renglón aparte. */
    private List<byte[]> orden(String t) throws IOException {
        String id = "j" + (++n);
        manda(id + " " + t);
        List<byte[]> r = new ArrayList<>();
        int va = 0;
        while (true) {
            byte[] l = renglon();
            String x = new String(l, StandardCharsets.ISO_8859_1);
            if (x.startsWith(id + " ")) {
                if (x.startsWith(id + " OK")) return r;
                throw new IOException(x.toUpperCase(Locale.ROOT).contains("AUTHENTICATIONFAILED") || x.toUpperCase(Locale.ROOT).contains("INVALID CREDENTIALS") ? "Google no aceptó la clave de aplicación." : "Gmail no pudo hacerlo.");
            }
            r.add(l);
            Matcher m = LIT.matcher(x);
            if (m.find()) {
                int k = Integer.parseInt(m.group(1));
                if ((va += k) > 8_000_000) throw new IOException("Ese correo es demasiado grande.");
                byte[] b = new byte[k];
                for (int i = 0; i < k; ) { int q = in.read(b, i, k - i); if (q < 0) throw new IOException("Gmail cortó la conexión."); i += q; }
                r.add(b);
            }
        }
    }
    private static Correo imap(String u, String c) throws IOException {
        Correo k = new Correo("imap.gmail.com", 993);
        try { k.renglon(); k.orden("LOGIN " + dato(u) + " " + dato(c.replaceAll("\\s", ""))); k.orden("EXAMINE INBOX"); return k; } catch (IOException e) { k.close(); throw e; }      // EXAMINE: solo mirar
    }

    private static final Pattern UID = Pattern.compile("UID (\\d+)"), BANDERAS = Pattern.compile("FLAGS \\(([^)]*)\\)");
    /** Los últimos correos (los que cumplan la búsqueda de Gmail, si la hay). */
    static List<Map<String, String>> ver(String u, String c, String busca, int cuantos) throws IOException {
        try (Correo k = imap(u, c)) {
            List<String> ids = new ArrayList<>();
            String q = busca.trim();
            if (!q.isEmpty() && !StandardCharsets.US_ASCII.newEncoder().canEncode(q)) q = java.text.Normalizer.normalize(q, java.text.Normalizer.Form.NFD).replaceAll("\\p{M}", "").replaceAll("[^\\x20-\\x7e]", " ");
            for (byte[] l : k.orden(q.isEmpty() ? "UID SEARCH ALL" : "UID SEARCH X-GM-RAW " + dato(q))) { String x = new String(l, StandardCharsets.US_ASCII); if (x.startsWith("* SEARCH")) for (String i : x.substring(8).trim().split(" ")) if (!i.isEmpty()) ids.add(i); }
            List<Map<String, String>> r = new ArrayList<>();
            if (ids.isEmpty()) return r;
            List<String> ult = ids.subList(Math.max(0, ids.size() - cuantos), ids.size());
            List<byte[]> l = k.orden("UID FETCH " + String.join(",", ult) + " (UID FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])");
            for (int i = 0; i + 1 < l.size(); i++) {
                String x = new String(l.get(i), StandardCharsets.ISO_8859_1);
                Matcher m = UID.matcher(x), f = BANDERAS.matcher(x);
                if (!LIT.matcher(x).find() || !m.find()) continue;
                Map<String, String> h = cabeza(new String(l.get(i + 1), StandardCharsets.UTF_8)), o = new LinkedHashMap<>();
                o.put("id", m.group(1));
                o.put("de", letras(h.getOrDefault("from", "")));
                o.put("asunto", letras(h.getOrDefault("subject", "(sin asunto)")));
                o.put("fecha", h.getOrDefault("date", ""));
                o.put("nuevo", f.find() && f.group(1).contains("\\Seen") ? "" : "1");
                r.add(0, o);
                i++;
            }
            r.sort((a, b) -> Long.compare(Long.parseLong(b.get("id")), Long.parseLong(a.get("id"))));
            return r;
        }
    }
    static Map<String, String> leer(String u, String c, String id) throws IOException {
        if (!id.matches("\\d{1,12}")) throw new IOException("Ese correo no existe.");
        try (Correo k = imap(u, c)) {
            List<byte[]> l = k.orden("UID FETCH " + id + " (BODY.PEEK[]<0.400000>)");
            for (int i = 0; i + 1 < l.size(); i++) if (LIT.matcher(new String(l.get(i), StandardCharsets.ISO_8859_1)).find()) return mensaje(l.get(i + 1));
            throw new IOException("Ese correo ya no está.");
        }
    }

    // ------------------------------------------------------------------ entender un correo
    static Map<String, String> cabeza(String t) {
        Map<String, String> r = new LinkedHashMap<>();
        for (String l : t.replaceAll("\\r?\\n[ \\t]+", " ").split("\\r?\\n")) { int i = l.indexOf(':'); if (i > 0) r.putIfAbsent(l.substring(0, i).trim().toLowerCase(Locale.ROOT), l.substring(i + 1).trim()); }
        return r;
    }
    private static Charset juego(String n) { try { return Charset.forName(n.replaceAll("[\"']", "").trim()); } catch (RuntimeException e) { return StandardCharsets.UTF_8; } }
    private static final Pattern LETRAS = Pattern.compile("=\\?([^?]+)\\?([bBqQ])\\?([^?]*)\\?=");
    static String letras(String t) {
        Matcher m = LETRAS.matcher(t.replaceAll("\\?=\\s+=\\?", "?==?"));
        StringBuffer o = new StringBuffer();
        while (m.find()) { byte[] b = m.group(2).equalsIgnoreCase("b") ? b64(m.group(3)) : qp(m.group(3).replace('_', ' ')); m.appendReplacement(o, Matcher.quoteReplacement(new String(b, juego(m.group(1))))); }
        m.appendTail(o);
        return o.toString().replaceAll("[\\x00-\\x1f]", " ").trim();
    }
    private static byte[] b64(String t) { try { String x = t.replaceAll("[^A-Za-z0-9+/]", ""); return Base64.getDecoder().decode(x.substring(0, x.length() - (x.length() % 4 == 1 ? 1 : 0))); } catch (IllegalArgumentException e) { return new byte[0]; } }
    private static byte[] qp(String t) {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        for (int i = 0; i < t.length(); i++) {
            char c = t.charAt(i);
            if (c != '=') { o.write(c); continue; }
            if (i + 2 < t.length() && t.substring(i + 1, i + 3).matches("[0-9A-Fa-f]{2}")) { o.write(Integer.parseInt(t.substring(i + 1, i + 3), 16)); i += 2; }
            else { while (i + 1 < t.length() && t.charAt(i + 1) != '\n') i++; i++; }      // salto blando
        }
        return o.toByteArray();
    }
    private static String valor(String h, String k) { Matcher m = Pattern.compile("(?i)[;\\s]" + k + "\\s*=\\s*(\"[^\"]*\"|[^;\\s]+)").matcher(h); return m.find() ? m.group(1).replace("\"", "") : ""; }

    static Map<String, String> mensaje(byte[] b) {
        String t = new String(b, StandardCharsets.ISO_8859_1);      // un carácter por byte: se vuelve a su letra al final
        int i = corte(t);
        Map<String, String> h = cabeza(new String(t.substring(0, i).getBytes(StandardCharsets.ISO_8859_1), StandardCharsets.UTF_8)), r = new LinkedHashMap<>();
        r.put("de", letras(h.getOrDefault("from", "")));
        r.put("para", letras(h.getOrDefault("to", "")));
        r.put("asunto", letras(h.getOrDefault("subject", "(sin asunto)")));
        r.put("fecha", h.getOrDefault("date", ""));
        r.put("mid", h.getOrDefault("message-id", ""));
        r.put("responder", letras(h.getOrDefault("reply-to", h.getOrDefault("from", ""))));
        String[] q = {"", ""};
        List<String> adj = new ArrayList<>();
        parte(t, 0, q, adj);
        String x = !q[0].trim().isEmpty() ? q[0] : plano(q[1]);
        x = x.replace("\r", "").replaceAll("[ \\t\\u00a0]+\\n", "\n").replaceAll("\\n{3,}", "\n\n").trim();
        r.put("texto", x.length() > 20000 ? x.substring(0, 20000) + "…" : x);
        r.put("adjuntos", String.join(", ", adj));
        return r;
    }
    private static int corte(String t) { int a = t.indexOf("\r\n\r\n"), b = t.indexOf("\n\n"); return a >= 0 && (b < 0 || a < b) ? a : b >= 0 ? b : t.length(); }
    private static void parte(String t, int nivel, String[] q, List<String> adj) {
        int i = corte(t);
        Map<String, String> h = cabeza(t.substring(0, i));
        String tipo = h.getOrDefault("content-type", "text/plain"), disp = h.getOrDefault("content-disposition", ""), cu = t.substring(i).replaceFirst("^(\\r?\\n){1,2}", "");
        String lim = valor(" " + tipo, "boundary"), nom = valor(" " + disp, "filename");
        if (nom.isEmpty()) nom = valor(" " + tipo, "name");
        if (tipo.toLowerCase(Locale.ROOT).startsWith("multipart/") && !lim.isEmpty() && nivel < 8) {
            String[] p = ("\n" + cu).split("\\r?\\n--" + Pattern.quote(lim));
            for (int k = 1; k < p.length && !p[k].startsWith("--"); k++) parte(p[k].replaceFirst("^[ \\t]*\\r?\\n", ""), nivel + 1, q, adj);
            return;
        }
        if (!nom.isEmpty() || disp.toLowerCase(Locale.ROOT).startsWith("attachment")) { adj.add(nom.isEmpty() ? "archivo" : letras(nom)); return; }
        int k = tipo.toLowerCase(Locale.ROOT).startsWith("text/html") ? 1 : tipo.toLowerCase(Locale.ROOT).startsWith("text/") ? 0 : -1;
        if (k < 0 || !q[k].isEmpty()) return;
        String co = h.getOrDefault("content-transfer-encoding", "").toLowerCase(Locale.ROOT);
        byte[] b = co.startsWith("base64") ? b64(cu) : co.startsWith("quoted") ? qp(cu) : cu.getBytes(StandardCharsets.ISO_8859_1);
        String cs = valor(" " + tipo, "charset");
        q[k] = new String(b, juego(cs.isEmpty() ? "UTF-8" : cs));
    }
    private static final Map<String, String> ENT = Map.ofEntries(Map.entry("amp", "&"), Map.entry("lt", "<"), Map.entry("gt", ">"), Map.entry("quot", "\""), Map.entry("nbsp", " "), Map.entry("aacute", "á"), Map.entry("eacute", "é"), Map.entry("iacute", "í"), Map.entry("oacute", "ó"), Map.entry("uacute", "ú"), Map.entry("ntilde", "ñ"), Map.entry("Ntilde", "Ñ"), Map.entry("iquest", "¿"), Map.entry("iexcl", "¡"), Map.entry("zwnj", ""));
    static String plano(String h) {
        String x = h.replaceAll("(?is)<(script|style|head|title)\\b.*?</\\1>", " ").replaceAll("(?s)<!--.*?-->", " ").replaceAll("\\s+", " ").replaceAll("(?i)<(br|/p|/div|/tr|/h\\d|/li)\\b[^>]*>", "\n").replaceAll("(?i)<li\\b[^>]*>", "- ").replaceAll("<[^>]+>", "");
        Matcher m = Pattern.compile("&(#x?[0-9A-Fa-f]{1,6}|\\w{2,8});").matcher(x);
        StringBuffer o = new StringBuffer();
        while (m.find()) {
            String e = m.group(1), v = ENT.getOrDefault(e, m.group());
            if (e.startsWith("#")) try { v = new String(Character.toChars(e.charAt(1) == 'x' ? Integer.parseInt(e.substring(2), 16) : Integer.parseInt(e.substring(1)))); } catch (IllegalArgumentException z) { v = " "; }
            m.appendReplacement(o, Matcher.quoteReplacement(v));
        }
        m.appendTail(o);
        return o.toString().replaceAll(" *\\n *", "\n");
    }

    // ------------------------------------------------------------------ enviar
    private static final Pattern DIR = Pattern.compile("^[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(\\.[A-Za-z0-9-]+)+$");
    static boolean direccion(String d) { return DIR.matcher(d).matches(); }
    private void espera(int c) throws IOException {
        String x;
        do { x = new String(renglon(), StandardCharsets.UTF_8); } while (x.length() > 3 && x.charAt(3) == '-');
        if (!x.startsWith(String.valueOf(c))) throw new IOException(x.startsWith("535") || x.startsWith("534") ? "Google no aceptó la clave de aplicación." : x.startsWith("55") ? "Gmail no aceptó esa dirección." : "Gmail no pudo enviarlo.");
    }
    private static String may(String t) { return "=?UTF-8?B?" + Base64.getEncoder().encodeToString(t.replaceAll("[\\r\\n]+", " ").getBytes(StandardCharsets.UTF_8)) + "?="; }
    static void enviar(String u, String c, String para, String asunto, String texto, String mid) throws IOException {
        if (!direccion(u) || !direccion(para)) throw new IOException("Esa dirección de correo no es válida.");
        try (Correo k = new Correo("smtp.gmail.com", 465)) {
            k.espera(220);
            k.manda("EHLO jarvis"); k.espera(250);
            k.manda("AUTH PLAIN " + Base64.getEncoder().encodeToString(("\0" + u + "\0" + c.replaceAll("\\s", "")).getBytes(StandardCharsets.UTF_8))); k.espera(235);
            k.manda("MAIL FROM:<" + u + ">"); k.espera(250);
            k.manda("RCPT TO:<" + para + ">"); k.espera(250);
            k.manda("DATA"); k.espera(354);
            StringBuilder b = new StringBuilder("From: <" + u + ">\r\nTo: <" + para + ">\r\nSubject: " + may(asunto) + "\r\nDate: " + java.time.ZonedDateTime.now().format(java.time.format.DateTimeFormatter.RFC_1123_DATE_TIME)
                    + "\r\nMessage-ID: <" + java.util.UUID.randomUUID() + "@jarvis.local>\r\n");
            if (mid.matches("<[^<>\\s]{3,300}>")) b.append("In-Reply-To: ").append(mid).append("\r\nReferences: ").append(mid).append("\r\n");
            b.append("MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n").append(Base64.getMimeEncoder().encodeToString(texto.getBytes(StandardCharsets.UTF_8))).append("\r\n.");
            k.manda(b.toString()); k.espera(250);
            k.manda("QUIT");
        }
    }
}
