package co.zaiddia.jarvis;

import android.util.Base64;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.UUID;

import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * El camino al PC cuando no están en la misma wifi: el mismo sobre cifrado, llevado por ntfy.sh, que solo ve texto cifrado. Va la orden y vuelve la
 * respuesta en pedazos. El PC solo lo atiende si allá encendieron «También por internet».
 */
final class Relevo {
    private static final String SITIO = "https://ntfy.sh/";
    private static final byte[] AAD = "jarvis".getBytes(StandardCharsets.UTF_8);

    static String canal(String codigo) throws Exception {
        byte[] b = MessageDigest.getInstance("SHA-256").digest(("jarvis-relevo-v1:" + codigo).getBytes(StandardCharsets.UTF_8));
        StringBuilder s = new StringBuilder("jarvis");
        for (int i = 0; i < 20; i++) s.append(String.format("%02x", b[i]));
        return s.toString();
    }
    /** Junta los pedazos de una respuesta. → el texto completo cuando ya llegaron todos, o null. */
    static String junta(String[][] caja, JSONObject p, String id) throws JSONException {
        if (!id.equals(p.optString("i"))) return null;
        int n = p.getInt("n"), k = p.getInt("k");
        if (n < 1 || n > 60 || k < 0 || k >= n) return null;
        if (caja[0] == null || caja[0].length != n) caja[0] = new String[n];
        caja[0][k] = p.getString("p");
        StringBuilder s = new StringBuilder();
        for (String x : caja[0]) { if (x == null) return null; s.append(x); }
        return s.toString();
    }

    /** → lo mismo que contesta el PC por la wifi: {"status", "cuerpo"}. */
    static JSONObject pide(String codigo, String ruta, JSONObject cuerpo, int espera) throws Exception {
        String canal = canal(codigo), id = UUID.randomUUID().toString();
        SecretKeySpec k = new SecretKeySpec(MessageDigest.getInstance("SHA-256").digest(("jarvis-sobre-v1:" + codigo).getBytes(StandardCharsets.UTF_8)), "AES");
        long t0 = System.currentTimeMillis(), fin = t0 + Math.max(espera, 15) * 1000L, corre = 0;
        for (int vez = 0; vez < 2; vez++) {
            long hora = publica(canal, cierra(k, new JSONObject().put("ruta", ruta).put("cuerpo", cuerpo).put("id", id).put("t", (System.currentTimeMillis() + corre) / 1000.0)));
            corre = hora * 1000 - System.currentTimeMillis();
            if (vez == 0 && Math.abs(corre) > 120_000) continue;      // el reloj del celular va mal: se repite con la hora buena (el PC descarta la primera)
            break;
        }
        String[][] caja = new String[1][];
        while (System.currentTimeMillis() < fin) {
            HttpURLConnection c = (HttpURLConnection) new URL(SITIO + canal + "r/json?since=" + ((System.currentTimeMillis() - t0) / 1000 + 20) + "s").openConnection();
            try {
                c.setConnectTimeout(8000);
                c.setReadTimeout((int) Math.max(1000, Math.min(50_000, fin - System.currentTimeMillis())));
                try (BufferedReader r = new BufferedReader(new InputStreamReader(c.getInputStream(), StandardCharsets.UTF_8))) {
                    for (String s; System.currentTimeMillis() < fin && (s = r.readLine()) != null; ) {
                        JSONObject m = new JSONObject(s);
                        if (!"message".equals(m.optString("event"))) continue;
                        String todo;
                        try { todo = junta(caja, new JSONObject(m.optString("message")), id); } catch (JSONException e) { continue; }
                        if (todo == null) continue;
                        JSONObject v = abre(k, new JSONObject(todo));
                        if (id.equals(v.optString("para"))) return v;
                    }
                }
            } catch (java.net.SocketTimeoutException e) { /* se vuelve a mirar hasta que se acabe el tiempo */
            } catch (java.net.UnknownHostException | java.net.ConnectException e) { throw new IOException("Sin internet.");
            } catch (IOException e) { Thread.sleep(1500);            // se cortó, o el sitio está ocupado: se vuelve a intentar
            } finally { c.disconnect(); }
        }
        throw new IOException("El PC no contestó ni por la wifi ni por internet. Revisa que esté encendido, con Jarvis abierto.");
    }

    private static long publica(String canal, String cuerpo) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(SITIO + canal).openConnection();
        try {
            byte[] b = cuerpo.getBytes(StandardCharsets.UTF_8);
            if (b.length > 4000) throw new IOException("Eso es muy largo para mandarlo por internet. Hazlo en la misma wifi.");
            c.setConnectTimeout(8000);
            c.setReadTimeout(12_000);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setFixedLengthStreamingMode(b.length);
            try (OutputStream o = c.getOutputStream()) { o.write(b); }
            int st = c.getResponseCode();
            if (st == 429) throw new IOException("Por hoy se acabó el cupo gratis del camino por internet. En la misma wifi sigue funcionando.");
            if (st != 200) throw new IOException("El camino por internet no está disponible ahora (" + st + ").");
            return new JSONObject(new String(Red.todo(c.getInputStream(), 20_000), StandardCharsets.UTF_8)).optLong("time", System.currentTimeMillis() / 1000);
        } catch (java.net.UnknownHostException | java.net.ConnectException | java.net.SocketTimeoutException e) { throw new IOException("Sin internet."); } finally { c.disconnect(); }
    }
    private static String cierra(SecretKeySpec k, JSONObject d) throws Exception {
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE, k);
        c.updateAAD(AAD);
        byte[] ct = c.doFinal(d.toString().getBytes(StandardCharsets.UTF_8));
        return new JSONObject().put("iv", Base64.encodeToString(c.getIV(), Base64.NO_WRAP)).put("ct", Base64.encodeToString(ct, Base64.NO_WRAP)).toString();
    }
    private static JSONObject abre(SecretKeySpec k, JSONObject s) throws Exception {
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.DECRYPT_MODE, k, new GCMParameterSpec(128, Base64.decode(s.getString("iv"), Base64.NO_WRAP)));
        c.updateAAD(AAD);
        return new JSONObject(new String(c.doFinal(Base64.decode(s.getString("ct"), Base64.NO_WRAP)), StandardCharsets.UTF_8));
    }
    private Relevo() { }
}
