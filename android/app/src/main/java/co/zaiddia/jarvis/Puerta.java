package co.zaiddia.jarvis;

import java.util.ArrayDeque;

/**
 * Mientras Jarvis habla por el altavoz, el micrófono también lo oye a él. Esta puerta deja pasar solo una voz claramente más fuerte
 * que ese eco (que se mide todo el tiempo), con el pedacito anterior para no cortar la primera palabra. Java puro: se prueba aparte.
 */
final class Puerta {
    private final ArrayDeque<byte[]> antes = new ArrayDeque<>();
    private double eco = 250;
    private int fuerte;
    private boolean abierta;

    static double rms(byte[] b, int n) { double s = 0; int k = 0; for (int i = 0; i + 1 < n; i += 2, k++) { int v = (short) (b[i] & 255 | b[i + 1] << 8); s += (double) v * v; } return k == 0 ? 0 : Math.sqrt(s / k); }

    /** Jarvis empezó o terminó de hablar. */
    void reinicia() { abierta = false; fuerte = 0; antes.clear(); }
    /** → lo que hay que mandar: la voz, o silencio si era eco. ms: cuánto dura el pedazo. */
    byte[][] pasa(byte[] b, int ms) {
        if (abierta) return new byte[][]{b};
        double r = rms(b, b.length);
        antes.add(b);
        while (antes.size() > 400 / ms) antes.poll();
        if (r > Math.max(900, eco * 2.3)) {
            if ((fuerte += ms) >= 120) { abierta = true; byte[][] t = antes.toArray(new byte[0][]); antes.clear(); return t; }
        } else { fuerte = 0; eco = r > eco ? eco * .7 + r * .3 : eco * .98 + r * .02; }
        return new byte[][]{new byte[b.length]};
    }
    boolean abierta() { return abierta; }
}
