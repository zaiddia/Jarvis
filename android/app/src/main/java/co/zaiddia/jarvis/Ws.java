package co.zaiddia.jarvis;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.EOFException;
import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.util.Base64;

import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.SSLSocketFactory;

/** Un WebSocket sencillo (RFC 6455), solo para conversar en vivo. Java puro: se prueba fuera del teléfono. */
final class Ws implements AutoCloseable {
    private static final int TOPE = 16_000_000;
    private final Socket s;
    private final DataInputStream in;
    private final OutputStream out;
    private final SecureRandom azar = new SecureRandom();
    private volatile boolean cerrado;
    String motivo = "";
    int codigo;

    Ws(String host, int puerto, String ruta, boolean tls) throws IOException {
        Socket x = new Socket();
        try {
            x.connect(new InetSocketAddress(host, puerto), 12000);
            x.setTcpNoDelay(true);
            x.setSoTimeout(20000);
            if (tls) {
                SSLSocket t = (SSLSocket) ((SSLSocketFactory) SSLSocketFactory.getDefault()).createSocket(x, host, puerto, true);
                x = t;
                t.startHandshake();
                if (!HttpsURLConnection.getDefaultHostnameVerifier().verify(host, t.getSession())) throw new IOException("El certificado no es de ese sitio.");
            }
            in = new DataInputStream(new BufferedInputStream(x.getInputStream(), 65536));
            out = x.getOutputStream();
            byte[] r = new byte[16];
            azar.nextBytes(r);
            String k = Base64.getEncoder().encodeToString(r);
            out.write(("GET " + ruta + " HTTP/1.1\r\nHost: " + host + "\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: " + k + "\r\nSec-WebSocket-Version: 13\r\n\r\n").getBytes(StandardCharsets.US_ASCII));
            out.flush();
            String l = linea();
            if (!l.contains(" 101")) throw new IOException(l.contains(" 403") || l.contains(" 401") || l.contains(" 400") ? "La clave no sirve para conversar en vivo." : "No aceptó la conversación en vivo (" + l.replaceAll("^HTTP/\\S+ ", "") + ").");
            String ac = "";
            for (String h; !(h = linea()).isEmpty(); ) if (h.toLowerCase(java.util.Locale.ROOT).startsWith("sec-websocket-accept:")) ac = h.substring(21).trim();
            if (!ac.equals(acepta(k))) throw new IOException("El sitio no respondió como una conversación en vivo.");
            x.setSoTimeout(0);
            s = x;
        } catch (IOException | RuntimeException e) {
            try { x.close(); } catch (IOException z) { /* ya estaba cerrado */ }
            throw e;
        }
    }

    static String acepta(String k) {
        try { return Base64.getEncoder().encodeToString(MessageDigest.getInstance("SHA-1").digest((k + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").getBytes(StandardCharsets.US_ASCII))); }
        catch (NoSuchAlgorithmException e) { throw new IllegalStateException(e); }
    }
    private String linea() throws IOException {
        StringBuilder b = new StringBuilder();
        for (int c; (c = in.read()) != '\n'; ) { if (c < 0 || b.length() > 8000) throw new EOFException("Se cortó la conexión."); if (c != '\r') b.append((char) c); }
        return b.toString();
    }

    private void manda(int op, byte[] d) throws IOException {
        int n = d.length;
        ByteArrayOutputStream o = new ByteArrayOutputStream(n + 14);
        o.write(0x80 | op);
        if (n < 126) o.write(0x80 | n);
        else if (n < 65536) { o.write(0x80 | 126); o.write(n >> 8); o.write(n); }
        else { o.write(0x80 | 127); for (int i = 7; i >= 0; i--) o.write((int) ((long) n >> (8 * i))); }
        byte[] m = new byte[4], e = new byte[n];
        azar.nextBytes(m);
        o.write(m, 0, 4);
        for (int i = 0; i < n; i++) e[i] = (byte) (d[i] ^ m[i & 3]);
        o.write(e, 0, n);
        synchronized (out) { out.write(o.toByteArray()); out.flush(); }
    }
    void texto(String t) throws IOException { if (!cerrado) manda(1, t.getBytes(StandardCharsets.UTF_8)); }

    /** El siguiente mensaje completo, o null cuando se cerró. */
    String recibe() throws IOException {
        ByteArrayOutputStream j = new ByteArrayOutputStream();
        while (true) {
            int a, b;
            try { a = in.readUnsignedByte(); b = in.readUnsignedByte(); } catch (IOException e) { if (cerrado) return null; throw e; }
            int op = a & 15;
            long n = b & 127;
            if (n == 126) n = in.readUnsignedShort(); else if (n == 127) n = in.readLong();
            if ((b & 128) != 0 || n < 0 || n + j.size() > TOPE) throw new IOException("Mensaje no válido.");
            byte[] d = new byte[(int) n];
            in.readFully(d);
            if (op == 9) { manda(10, d); continue; }
            if (op == 10) continue;
            if (op == 8) {
                if (d.length >= 2) { codigo = (d[0] & 255) << 8 | d[1] & 255; motivo = new String(d, 2, d.length - 2, StandardCharsets.UTF_8); }
                if (!cerrado) try { manda(8, new byte[]{3, (byte) 232}); } catch (IOException e) { /* ya se fue */ }
                close();
                return null;
            }
            j.write(d, 0, d.length);
            if ((a & 128) != 0) return new String(j.toByteArray(), StandardCharsets.UTF_8);
        }
    }

    @Override public void close() {
        if (cerrado) return;
        cerrado = true;
        try { s.close(); } catch (IOException e) { /* ya estaba cerrado */ }
    }
}
