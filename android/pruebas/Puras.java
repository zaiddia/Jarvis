package co.zaiddia.jarvis;

import java.net.Socket;
import java.util.List;
import java.util.Map;

/** Las partes sin Android (WebSocket, Gmail y enchufes) contra los servidores de mentira de puras.py. */
public final class Puras {
    static void ve(boolean ok, String que) { System.out.println((ok ? "bien  " : "MAL   ") + que); if (!ok) System.exit(1); }
    static String falla(java.util.concurrent.Callable<?> c) { try { c.call(); return ""; } catch (Exception e) { return String.valueOf(e.getMessage()); } }
    public static void main(String[] a) throws Exception {
        int ws = Integer.parseInt(a[0]), imap = Integer.parseInt(a[1]), smtp = Integer.parseInt(a[2]), casa = Integer.parseInt(a[3]), udp = Integer.parseInt(a[4]);
        try (Ws w = new Ws("127.0.0.1", ws, "/vivo?key=x", false)) {
            for (int n : new int[]{5, 125, 126, 4000, 65535, 65536, 300000}) { String t = "ñ".repeat(n); w.texto(t); ve(w.recibe().equals("eco " + t), "va y vuelve: " + n); }
            w.texto("partido"); ve("unodostres".equals(w.recibe()), "mensaje en pedazos");
            w.texto("adiós"); ve(w.recibe() == null && w.codigo == 1008 && w.motivo.equals("clave mala"), "cierre con motivo: " + w.motivo);
        }
        ve(falla(() -> new Ws("127.0.0.1", ws, "/no", false)).contains("clave no sirve"), "clave mala");
        Correo.linea = (h, p) -> new Socket("127.0.0.1", p == 993 ? imap : smtp);
        List<Map<String, String>> l = Correo.ver("profe@gmail.com", "abcd efgh", "", 5);
        ve(l.size() == 2 && l.get(0).get("id").equals("12") && l.get(0).get("asunto").equals("Reunión de área") && l.get(0).get("de").contains("Rectoría") && l.get(0).get("nuevo").equals("1") && l.get(1).get("nuevo").isEmpty(), "lista: " + l);
        Map<String, String> m = Correo.leer("profe@gmail.com", "abcdefgh", "12");
        ve(m.get("texto").equals("Mañana hay reunión a las 7.\nTraer el acta.") && m.get("adjuntos").equals("acta número 3.pdf") && m.get("mid").equals("<a1@x>"), "correo con partes: " + m);
        ve(Correo.leer("profe@gmail.com", "abcdefgh", "9").get("texto").equals("Hola profe,\nla nota es 4 > 3 & ya"), "correo en HTML: " + Correo.leer("profe@gmail.com", "abcdefgh", "9"));
        ve(falla(() -> Correo.ver("profe@gmail.com", "mala", "", 5)).contains("no aceptó la clave"), "clave de aplicación mala");
        ve(falla(() -> Correo.leer("profe@gmail.com", "abcdefgh", "1) (UID STORE")).contains("no existe"), "no se cuela una orden");
        Correo.enviar("profe@gmail.com", "abcdefgh", "rosa@colegio.edu.co", "Notas del período", "Hola Rosa:\n.\nVa el informe.", "<a1@x>");
        ve(falla(() -> { Correo.enviar("profe@gmail.com", "x", "a@b.co>\r\nRCPT TO:<otro@x.co", "", "", ""); return 0; }).contains("no es válida"), "no se cuela un destinatario");
        Casa.PUERTO = casa; Casa.BUSCA = udp;
        ve(Casa.pide("127.0.0.1", 3, "{\"attr\":[1],\"data\":{\"1\":1}}").contains("\"res\":0"), "enchufe");
        ve(Casa.pide("127.0.0.1", 2, "{\"attr\":[0]}").contains("\"1\":1"), "estado del enchufe");
        Puerta pu = new Puerta();                           // el eco de Jarvis no pasa; la voz de la persona sí, con su comienzo
        java.util.function.BiFunction<Integer, Integer, byte[]> ruido = (amp, sem) -> { byte[] b = new byte[1920]; java.util.Random r = new java.util.Random(sem); for (int i = 0; i < 1920; i += 2) { int v = (int) (r.nextGaussian() * amp); b[i] = (byte) v; b[i + 1] = (byte) (v >> 8); } return b; };
        int colado = 0;
        for (int i = 0; i < 60; i++) for (byte[] b : pu.pasa(ruido.apply(700 + 120 * (i % 5), i), 60)) if (Puerta.rms(b, b.length) > 0) colado++;
        ve(colado == 0 && !pu.abierta(), "el eco no lo interrumpe: " + colado);
        int k = 0, pedazos = 0;
        while (!pu.abierta() && k < 10) { byte[][] t = pu.pasa(ruido.apply(4000, 100 + k++), 60); pedazos = t.length; }
        ve(k <= 2 && pedazos >= 3, "una voz encima sí lo interrumpe, en " + k * 60 + " ms y sin perder el comienzo (" + pedazos + ")");
        String v = "a1\nb2, c3";                            // varias claves: la que se agota descansa y sigue la próxima
        ve(Llaves.lista(v).size() == 3 && Llaves.activa(v, 1000).equals("a1") && Llaves.culpa(429, "") == 1 && Llaves.culpa(400, "API key not valid") == 2 && Llaves.culpa(400, "Invalid JSON") == 0 && Llaves.culpa(500, "") == 0, "reconoce cuándo es culpa de la clave");
        ve(Llaves.castiga(v, "a1", 1, 1000) && Llaves.activa(v, 1001).equals("b2") && Llaves.castiga(v, "b2", 2, 1002) && Llaves.activa(v, 1003).equals("c3") && !Llaves.castiga(v, "c3", 1, 1004), "rota y avisa cuando se acaban todas");
        ve(Llaves.activa(v, 1005).equals("a1") && Llaves.activa(v, 70_000).equals("a1") && !Llaves.descansa("c3", 70_000) && Llaves.descansa("b2", 70_000), "la que descansó vuelve a entrar");
        System.out.println("TODO BIEN");
    }
}
