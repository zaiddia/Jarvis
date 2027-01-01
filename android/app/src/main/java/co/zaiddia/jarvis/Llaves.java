package co.zaiddia.jarvis;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/** Varias claves del mismo servicio: se usa la primera que esté disponible y la que se queda sin cuota o no sirve descansa. Java puro: se prueba aparte. */
final class Llaves {
    private static final Map<String, long[]> reposo = new ConcurrentHashMap<>();      // clave → {hasta cuándo, cuándo falló, cuántas veces seguidas}

    static List<String> lista(String v) { List<String> r = new ArrayList<>(); for (String k : v.split("[\\s,;]+")) if (!k.isEmpty() && !r.contains(k)) r.add(k); return r; }
    static boolean descansa(String k, long ahora) { long[] x = reposo.get(k); return x != null && x[0] > ahora; }
    /** La que toca usar. Si todas descansan, la que se libera primero. */
    static String activa(String v, long ahora) {
        String mejor = "";
        long t = Long.MAX_VALUE;
        for (String k : lista(v)) { if (!descansa(k, ahora)) return k; long q = reposo.get(k)[0]; if (q < t) { t = q; mejor = k; } }
        return mejor;
    }
    /** ¿La respuesta dice que esta clave no da más? 0 no, 1 sin cuota, 2 no sirve. */
    static int culpa(int st, String t) {
        String x = t == null ? "" : t.toLowerCase(Locale.ROOT);
        if (st == 429 || x.contains("resource_exhausted") || x.contains("exceeded your current quota") || x.contains("quota exceeded")) return 1;
        return st == 401 || (st == 400 || st == 403 || st == 0) && (x.contains("api key") || x.contains("api_key")) ? 2 : 0;
    }
    /** → true si queda otra lista para usar. Sin cuota: un minuto y, si vuelve a pasar pronto, una hora. Mala: seis horas. */
    static boolean castiga(String v, String k, int culpa, long ahora) {
        long[] x = reposo.get(k);
        long n = x != null && ahora - x[1] < 1_200_000 ? x[2] + 1 : 1;
        reposo.put(k, new long[]{ahora + (culpa == 2 ? 21_600_000 : n > 2 ? 3_600_000 : 65_000), ahora, n});
        for (String q : lista(v)) if (!descansa(q, ahora)) return true;
        return false;
    }
    static void perdona(String k) { reposo.remove(k); }
    private Llaves() { }
}
