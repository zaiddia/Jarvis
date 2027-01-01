package co.zaiddia.jarvis;

import java.util.regex.Pattern;

/** De quién es una llamada, según lo que traiga la notificación. Cada marca de teléfono lo pone en un sitio distinto. */
final class Quien {
    private static final Pattern VACIO = Pattern.compile("(?iu)(tel[eé]fono|phone|llamadas?|calls?|incoming( voice)?( video)? ?call.*|llamada( de voz| de video)?( de| entrante).*|videollamada.*|entrante|incoming|whatsapp.*)?");

    static String es(String app, String... pistas) {
        for (String p : pistas) {
            String t = p == null ? "" : p.replaceAll("\\p{C}", "").replaceAll("\\s+", " ").trim();
            t = t.replaceFirst("(?iu)^(llamada (entrante )?de|incoming call from|call from) ", "");
            if (!t.isEmpty() && !t.equalsIgnoreCase(app) && !VACIO.matcher(t).matches()) return t;
        }
        return "un número desconocido";
    }
    private Quien() { }
}
