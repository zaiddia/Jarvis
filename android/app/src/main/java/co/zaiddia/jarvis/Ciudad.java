package co.zaiddia.jarvis;

import android.content.Context;
import android.net.ConnectivityManager;
import android.net.NetworkCapabilities;
import android.webkit.WebResourceResponse;

import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.HashMap;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.zip.GZIPInputStream;
import java.util.zip.GZIPOutputStream;

/** Los mapas descargados: con ellos el mapa se dibuja sin internet. Todo sale de OpenFreeMap y OpenStreetMap. */
final class Ciudad {
    private static final String CASA = "https://tiles.openfreemap.org/";
    private static final Pattern TEJA = Pattern.compile("https://tiles\\.openfreemap\\.org/planet/[^/]+/(\\d{1,2})/(\\d{1,6})/(\\d{1,6})\\.pbf");

    private static File carpeta(Context c) { return new File(c.getFilesDir(), "mapas"); }
    /** El nombre del archivo en el celular. La versión del mapa no cuenta: una teja vieja sirve igual. */
    static String nombre(String u) {
        Matcher m = TEJA.matcher(u);
        if (m.matches()) return "t_" + m.group(1) + "_" + m.group(2) + "_" + m.group(3);
        String p = u.substring(CASA.length()).replaceAll("%2C", ",").replaceAll("%20", " ").replaceAll("\\?.*$", "");
        return "r_" + p.replaceAll("[^A-Za-z0-9.@-]", "_");
    }
    static File calles(Context c, String k) { return new File(carpeta(c), "v_" + k); }

    private static boolean conRed(Context c) {
        ConnectivityManager cm = c.getSystemService(ConnectivityManager.class);
        NetworkCapabilities n = cm.getActiveNetwork() == null ? null : cm.getNetworkCapabilities(cm.getActiveNetwork());
        return n != null && n.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET);
    }
    /** Lo que pide el mapa: si está descargado sale del celular. Los estilos solo cuando no hay internet, para tener siempre el de ahora. */
    static WebResourceResponse sirve(Context c, String u) {
        if (!u.startsWith(CASA)) return null;
        String n = nombre(u);
        File f = new File(carpeta(c), n);
        boolean red = conRed(c);
        if (f.exists() && (!red || (n.startsWith("t_") && System.currentTimeMillis() - f.lastModified() < 120L * 86_400_000))) try {
            Map<String, String> h = new HashMap<>();
            h.put("Access-Control-Allow-Origin", "*");
            return new WebResourceResponse(n.endsWith(".png") ? "image/png" : n.startsWith("t_") || n.endsWith(".pbf") ? "application/x-protobuf" : "application/json", null, 200, "OK", h, lee(f));
        } catch (IOException e) { return null; }
        return null;
    }
    static InputStream lee(File f) throws IOException { return new GZIPInputStream(new BufferedInputStream(new FileInputStream(f)), 16384); }
    static void escribe(File f, byte[] b) throws IOException {
        File d = f.getParentFile(), t = new File(f.getPath() + ".tmp");
        if (!d.isDirectory() && !d.mkdirs()) throw new IOException("No hay espacio para el mapa.");
        try (OutputStream o = new GZIPOutputStream(new FileOutputStream(t))) { o.write(b); }
        if (!t.renameTo(f)) throw new IOException("No pude guardar el mapa.");
    }
    /** Baja un archivo del mapa. Devuelve cuánto ocupa (0 si ya estaba fresco). */
    static long baja(Context c, String u) throws IOException {
        if (!u.startsWith(CASA) || u.contains("..")) throw new IOException("Ese archivo no es del mapa.");
        File f = new File(carpeta(c), nombre(u));
        if (f.exists() && System.currentTimeMillis() - f.lastModified() < 20L * 86_400_000) return 0;
        HttpURLConnection h = (HttpURLConnection) new URL(u).openConnection();
        h.setConnectTimeout(10000);
        h.setReadTimeout(25000);
        h.setRequestProperty("User-Agent", "Jarvis-Android/" + BuildConfig.VERSION_NAME + " (github.com/zaiddia/Jarvis)");
        try {
            int st = h.getResponseCode();
            byte[] b = new byte[0];
            if (st == 200) try (InputStream in = h.getInputStream()) { b = Red.todo(in, 8_000_000); } else if (st != 404 && st != 204) throw new IOException("El servicio del mapa respondió " + st + ".");
            escribe(f, b);                                       // una teja vacía (el mar) también se guarda
        } finally { h.disconnect(); }
        return f.length();
    }
    static long ocupa(Context c) { long s = 0; File[] l = carpeta(c).listFiles(); if (l != null) for (File f : l) s += f.length(); return s; }
    static void quitar(Context c) { File[] l = carpeta(c).listFiles(); if (l != null) for (File f : l) if (!f.delete()) break; }
    private Ciudad() { }
}
