package co.zaiddia.jarvis;

import android.content.Context;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;

import java.io.IOException;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.Socket;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.ExecutorCompletionService;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

/** Encontrar el PC en la red de la casa: cuál de sus direcciones contesta, y por cuál conexión del celular. */
final class Cerca {
    /** Una dirección que contestó, y la red por la que se llegó (null: la de siempre). */
    record Sitio(String host, int puerto, Network red) { }

    /** La wifi, aunque el celular esté usando los datos móviles (pasa cuando esa wifi no tiene internet) o una VPN. */
    @SuppressWarnings("deprecation")
    static Network wifi(Context c) {
        if (c == null) return null;
        ConnectivityManager cm = c.getSystemService(ConnectivityManager.class);
        for (Network n : cm.getAllNetworks()) {
            NetworkCapabilities q = cm.getNetworkCapabilities(n);
            if (q != null && !q.hasTransport(NetworkCapabilities.TRANSPORT_VPN) && (q.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) || q.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET))) return n;
        }
        return null;
    }

    private static boolean toca(String h, int puerto, Network n, int ms) {
        try (Socket s = n == null ? new Socket() : n.getSocketFactory().createSocket()) { s.connect(new InetSocketAddress(h, puerto), ms); return true; } catch (IOException | RuntimeException e) { return false; }
    }

    /** Todas a la vez; gana la primera que conteste. */
    static Sitio primera(Context c, List<String> hosts, int puerto, int ms) {
        List<Sitio> l = todas(c, hosts, puerto, ms, true);
        return l.isEmpty() ? null : l.get(0);
    }
    private static List<Sitio> todas(Context c, List<String> hosts, int puerto, int ms, boolean una) {
        Network w = wifi(c);
        List<Sitio> prueba = new ArrayList<>(), r = new ArrayList<>();
        for (String h : hosts) { if (w != null) prueba.add(new Sitio(h, puerto, w)); if (w == null || hosts.size() < 9) prueba.add(new Sitio(h, puerto, null)); }
        if (prueba.isEmpty()) return r;
        ExecutorService ex = Executors.newFixedThreadPool(Math.min(64, prueba.size()));
        ExecutorCompletionService<Sitio> cs = new ExecutorCompletionService<>(ex);
        for (Sitio s : prueba) cs.submit(() -> toca(s.host, s.puerto, s.red, ms) ? s : null);
        try {
            for (int i = 0; i < prueba.size(); i++) {
                Future<Sitio> f = cs.poll(20, TimeUnit.SECONDS);
                Sitio s = f == null ? null : f.get();
                if (s != null) { r.add(s); if (una) break; }
            }
        } catch (InterruptedException e) { Thread.currentThread().interrupt(); } catch (java.util.concurrent.ExecutionException e) { /* toca() no lanza nada */ }
        ex.shutdownNow();
        return r;
    }

    /** Los vecinos de una dirección, en su misma red (hasta 254). Lógica pura. */
    static List<String> vecinos(String ip) {
        int i = ip.lastIndexOf('.');
        List<String> r = new ArrayList<>();
        if (i < 0) return r;
        for (int k = 1; k < 255; k++) { String h = ip.substring(0, i + 1) + k; if (!h.equals(ip)) r.add(h); }
        return r;
    }
    /** Las direcciones del propio celular en redes de casa: la wifi, o la zona wifi que él mismo comparte. */
    static Set<String> mias() {
        Set<String> r = new LinkedHashSet<>();
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback() || n.getName().matches("(tun|ppp|rmnet|ccmni|dummy).*")) continue;
                for (InterfaceAddress a : n.getInterfaceAddresses()) { InetAddress x = a.getAddress(); if (x instanceof Inet4Address && Red.privada(x.getHostAddress())) r.add(x.getHostAddress()); }
            }
        } catch (IOException e) { /* sin red */ }
        return r;
    }
    /** Los aparatos de la red que tienen abierto ese puerto. */
    static List<Sitio> busca(Context c, int puerto) {
        List<Sitio> r = new ArrayList<>();
        for (String ip : mias()) r.addAll(todas(c, vecinos(ip), puerto, 900, false));
        return r;
    }
    private Cerca() { }
}
