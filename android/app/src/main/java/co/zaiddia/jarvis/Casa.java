package co.zaiddia.jarvis;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Set;

/** Enchufes y luces CozyLife por la wifi de la casa, sin nube: una línea JSON de ida y otra de vuelta. Java puro: se prueba fuera del teléfono. */
final class Casa {
    static int PUERTO = 5555, BUSCA = 6095;
    private static String sn() { return String.valueOf(System.currentTimeMillis()); }

    /** Una línea al aparato y su respuesta. */
    static String pide(String ip, int cmd, String msg) throws IOException {
        try (Socket s = new Socket()) {
            s.connect(new InetSocketAddress(ip, PUERTO), 2500);
            s.setSoTimeout(3000);
            s.getOutputStream().write(("{\"cmd\":" + cmd + ",\"pv\":0,\"sn\":\"" + sn() + "\",\"msg\":" + msg + "}\r\n").getBytes(StandardCharsets.UTF_8));
            BufferedReader r = new BufferedReader(new InputStreamReader(s.getInputStream(), StandardCharsets.UTF_8));
            for (int k = 0; k < 4; k++) {
                String l = r.readLine();
                if (l == null) break;
                if (l.contains("\"cmd\":" + cmd) || l.contains("\"cmd\": " + cmd)) return l;       // los otros son avisos del aparato
            }
        } catch (SocketTimeoutException | java.net.ConnectException | java.net.NoRouteToHostException e) {
            throw new IOException("Ese aparato no contesta: revisa que esté conectado a la misma wifi.");
        }
        throw new IOException("Ese aparato no es CozyLife o no entendió.");
    }

    /** Pregunta a toda la red quién es CozyLife. → las direcciones que contestaron. */
    static Set<String> buscar(int ms) throws IOException {
        Set<String> r = new LinkedHashSet<>();
        try (DatagramSocket s = new DatagramSocket()) {
            s.setBroadcast(true);
            s.setSoTimeout(400);
            byte[] q = ("{\"cmd\":0,\"pv\":0,\"sn\":\"" + sn() + "\",\"msg\":{}}").getBytes(StandardCharsets.UTF_8);
            Set<InetAddress> a = new LinkedHashSet<>();
            a.add(InetAddress.getByName("255.255.255.255"));
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) if (n.isUp() && !n.isLoopback()) for (InterfaceAddress x : n.getInterfaceAddresses()) if (x.getBroadcast() != null) a.add(x.getBroadcast());
            long fin = System.currentTimeMillis() + ms, otra = 0;
            byte[] b = new byte[2048];
            while (System.currentTimeMillis() < fin) {
                if (System.currentTimeMillis() > otra) { for (InetAddress x : a) try { s.send(new DatagramPacket(q, q.length, x, BUSCA)); } catch (IOException e) { /* esa red no deja */ } otra = System.currentTimeMillis() + 1000; }
                DatagramPacket p = new DatagramPacket(b, b.length);
                try { s.receive(p); } catch (SocketTimeoutException e) { continue; }
                if (new String(b, 0, p.getLength(), StandardCharsets.UTF_8).contains("\"cmd\"")) r.add(p.getAddress().getHostAddress());
            }
        }
        return r;
    }
    private Casa() { }
}
