package co.zaiddia.jarvis;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Iterator;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Las conexiones. Una clave solo viaja a la dirección para la que se guardó, y http solo se permite dentro de la red de la casa. */
final class Red {
    private static final Pattern HUECO = Pattern.compile("\\{\\{([a-z_]+)\\}\\}");
    private static final int TOPE = 12_000_000;

    static boolean privada(String h) {
        Matcher m = Pattern.compile("^(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})$").matcher(h);
        if (!m.matches()) return h.equals("localhost") || h.endsWith(".local");
        int a = Integer.parseInt(m.group(1)), b = Integer.parseInt(m.group(2));
        return a == 10 || a == 127 || (a == 192 && b == 168) || (a == 172 && b >= 16 && b <= 31) || (a == 100 && b >= 64 && b <= 127);
    }

    static JSONObject pedir(JSONObject d, JSONObject secretos) throws Exception {
        URL u = new URL(d.getString("url"));
        String host = u.getHost().toLowerCase(java.util.Locale.ROOT), pr = u.getProtocol();
        if (!pr.equals("https") && !(pr.equals("http") && privada(host))) throw new IOException("Esa dirección no es segura (http).");
        HttpURLConnection c = (HttpURLConnection) u.openConnection();
        try {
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
                try (OutputStream o = c.getOutputStream()) { o.write(b); }
            }
            int st = c.getResponseCode();
            try (InputStream in = st >= 400 ? c.getErrorStream() : c.getInputStream()) {
                return new JSONObject().put("status", st).put("text", in == null ? "" : new String(todo(in, TOPE), StandardCharsets.UTF_8));
            }
        } catch (java.net.SocketTimeoutException e) {
            throw new IOException("No respondió a tiempo.");
        } catch (java.net.UnknownHostException | java.net.ConnectException | java.net.NoRouteToHostException e) {
            throw new IOException(privada(host) ? "No contesta en la wifi." : "Sin internet.");
        } finally {
            c.disconnect();
        }
    }

    private static String rellenar(String v, JSONObject secretos, String host) throws Exception {
        Matcher m = HUECO.matcher(v);
        StringBuffer sb = new StringBuffer();
        while (m.find()) {
            JSONObject s = secretos.optJSONObject(m.group(1));
            if (s == null) throw new IOException("Falta la clave.");
            if (!s.getString("h").equalsIgnoreCase(host)) throw new IOException("Esa clave no es para esa dirección.");
            m.appendReplacement(sb, Matcher.quoteReplacement(s.getString("v")));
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
