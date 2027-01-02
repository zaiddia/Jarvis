package co.zaiddia.jarvis;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.List;
import java.util.Locale;

/** El widget de la pantalla de inicio: la clase de ahora o la que sigue, lo pendiente, hablar y calificar. Los datos los deja la app, cifrados. */
public final class Ventana extends AppWidgetProvider {
    private static final String TOCA = "co.zaiddia.jarvis.VENTANA";
    private static final String[] DIAS = {"Domingo", "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"};

    /** {arriba, grande, minutos hasta que cambie}. Lógica pura: «dia» va de 0 (domingo) a 6 y «ya» es HH:MM. */
    static String[] clase(JSONArray h, int dia, String ya) throws JSONException {
        for (int k = 0; k < 8; k++) {
            JSONObject m = null;
            for (int i = 0; i < h.length(); i++) {
                JSONObject x = h.getJSONObject(i);
                if (x.getInt("dia") != (dia + k) % 7 || (k == 0 && x.getString("fin").compareTo(ya) <= 0) || (k == 7 && x.getString("fin").compareTo(ya) > 0)) continue;
                if (m == null || x.getString("ini").compareTo(m.getString("ini")) < 0) m = x;
            }
            if (m == null) continue;
            String ini = m.getString("ini"), fin = m.getString("fin"), mat = m.optString("materia"), g = m.getString("curso") + (mat.isEmpty() ? "" : ", " + mat);
            boolean en = k == 0 && ini.compareTo(ya) <= 0;
            int falta = k == 0 ? min(en ? fin : ini) - min(ya) : 24 * 60 - min(ya);
            return new String[]{en ? "Ahora, hasta las " + hora(fin) : k == 0 ? "Sigue a las " + hora(ini) : (k == 1 ? "Mañana" : DIAS[(dia + k) % 7]) + " a las " + hora(ini), g, String.valueOf(Math.max(1, falta))};
        }
        return new String[]{"", "Sin clases en el horario", "720"};
    }
    private static int min(String h) { return Integer.parseInt(h.substring(0, 2)) * 60 + Integer.parseInt(h.substring(3, 5)); }
    static String hora(String h) { int m = min(h), k = m / 60; return String.format(Locale.ROOT, "%d:%02d %s", k % 12 == 0 ? 12 : k % 12, m % 60, k < 12 ? "a. m." : "p. m."); }
    /** Los tres pendientes que más corren: primero lo de hoy y lo atrasado. */
    static List<String> pendientes(JSONArray p, String hoy) throws JSONException {
        List<String> r = new ArrayList<>();
        for (int v = 0; v < 2; v++) for (int i = 0; i < p.length(); i++) {
            JSONObject x = p.getJSONObject(i);
            String f = x.optString("f");
            boolean corre = !f.isEmpty() && f.compareTo(hoy) <= 0;
            if (corre == (v == 0)) r.add((f.isEmpty() || !corre ? "" : f.equals(hoy) ? "Hoy: " : "Atrasado: ") + x.getString("t"));
        }
        return r;
    }

    private static int[] puestos(Context c) { return AppWidgetManager.getInstance(c).getAppWidgetIds(new ComponentName(c, Ventana.class)); }
    static boolean hay(Context c) { return puestos(c).length > 0; }

    static void pinta(Context c) {
        int[] ids = puestos(c);
        if (ids.length == 0) return;
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.ventana);
        int falta = 30;
        try {
            String s = new Caja(c).leer("ventana.bin");
            JSONObject d = s == null ? new JSONObject() : new JSONObject(s);
            Calendar h = Calendar.getInstance();
            JSONArray ho = d.optJSONArray("horario"), pe = d.optJSONArray("pend");
            String[] k = clase(ho == null ? new JSONArray() : ho, h.get(Calendar.DAY_OF_WEEK) - 1, String.format(Locale.ROOT, "%02d:%02d", h.get(Calendar.HOUR_OF_DAY), h.get(Calendar.MINUTE)));
            List<String> l = pendientes(pe == null ? new JSONArray() : pe, String.format(Locale.ROOT, "%tF", h));
            falta = Integer.parseInt(k[2]);
            v.setTextViewText(R.id.v_cuando, k[0]);
            v.setViewVisibility(R.id.v_cuando, k[0].isEmpty() ? View.GONE : View.VISIBLE);
            v.setTextViewText(R.id.v_clase, s == null ? "Abre Jarvis una vez" : k[1]);
            int[] f = {R.id.v_p1, R.id.v_p2, R.id.v_p3};
            for (int i = 0; i < 3; i++) {
                String t = i < l.size() ? l.get(i) : i == 0 ? "Sin pendientes" : "";
                if (i == 2 && l.size() > 3) t = "Y " + (l.size() - 2) + " más";
                v.setTextViewText(f[i], t);
                v.setViewVisibility(f[i], t.isEmpty() ? View.GONE : View.VISIBLE);
            }
        } catch (Exception e) {
            v.setTextViewText(R.id.v_clase, "Abre Jarvis para ver tu día");
        }
        v.setOnClickPendingIntent(R.id.v_todo, va(c, 1, new Intent(c, MainActivity.class).setAction(Despierto.ABRE).putExtra("ver", "hoy")));
        v.setOnClickPendingIntent(R.id.v_habla, va(c, 2, new Intent(c, MainActivity.class).setAction(Intent.ACTION_ASSIST)));
        v.setOnClickPendingIntent(R.id.v_califica, va(c, 3, new Intent(c, MainActivity.class).setAction(Despierto.ABRE).putExtra("ver", "calificar")));
        AppWidgetManager.getInstance(c).updateAppWidget(ids, v);
        c.getSystemService(AlarmManager.class).set(AlarmManager.RTC, System.currentTimeMillis() + falta * 60_000L + 5_000, toca(c));      // cuando cambie la clase
    }
    private static PendingIntent va(Context c, int n, Intent i) { return PendingIntent.getActivity(c, 7100 + n, i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT); }
    private static PendingIntent toca(Context c) { return PendingIntent.getBroadcast(c, 7100, new Intent(c, Ventana.class).setAction(TOCA), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT); }

    @Override public void onReceive(Context c, Intent i) { super.onReceive(c, i); if (TOCA.equals(i.getAction())) pinta(c); }
    @Override public void onUpdate(Context c, AppWidgetManager m, int[] ids) { pinta(c); }
    @Override public void onDisabled(Context c) { c.getSystemService(AlarmManager.class).cancel(toca(c)); }
}
