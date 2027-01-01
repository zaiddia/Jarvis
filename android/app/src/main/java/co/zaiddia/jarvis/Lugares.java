package co.zaiddia.jarvis;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.location.LocationManager;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.Calendar;

/** Avisos al llegar a un sitio o al salir de él. Los vigila Android con su propio sistema; la app no anota por dónde anda la persona. Los sitios quedan cifrados. */
final class Lugares {
    static final String CRUZA = "co.zaiddia.jarvis.CRUZA", SALIDA = "salida";

    private static SharedPreferences sp(Context c) { return c.getSharedPreferences("lugares", Context.MODE_PRIVATE); }
    static boolean puede(Context c) {
        return c.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED && (Build.VERSION.SDK_INT < 29 || c.checkSelfPermission(Manifest.permission.ACCESS_BACKGROUND_LOCATION) == PackageManager.PERMISSION_GRANTED);
    }
    @SuppressLint("UnspecifiedImmutableFlag")
    private static PendingIntent pi(Context c, String id) {
        return PendingIntent.getBroadcast(c, ("lugar" + id).hashCode(), new Intent(c, Avisos.class).setAction(CRUZA).putExtra("id", id), PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0));      // Android le agrega si entró o salió
    }
    /** d: {id, texto, lugar, lat, lon, radio, sale, dentro} */
    static void poner(Context c, JSONObject d) throws Exception {
        new Caja(c).escribir("lugar-" + d.getString("id"), d.toString());
        sp(c).edit().putBoolean(d.getString("id"), d.optBoolean("dentro")).apply();
        vigila(c, d);
    }
    @SuppressLint("MissingPermission")
    private static void vigila(Context c, JSONObject d) throws JSONException {
        if (!puede(c)) return;
        LocationManager lm = c.getSystemService(LocationManager.class);
        PendingIntent p = pi(c, d.getString("id"));
        lm.removeProximityAlert(p);
        lm.addProximityAlert(d.getDouble("lat"), d.getDouble("lon"), (float) d.optDouble("radio", 150), -1, p);
    }
    @SuppressLint("MissingPermission")
    static void quitar(Context c, String id) {
        if (c.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED) c.getSystemService(LocationManager.class).removeProximityAlert(pi(c, id));
        sp(c).edit().remove(id).remove("~" + id).apply();
        c.deleteFile("lugar-" + id);
    }
    static JSONArray ver(Context c) {
        JSONArray r = new JSONArray();
        for (String id : sp(c).getAll().keySet()) if (!id.startsWith("~")) try { r.put(new JSONObject(new Caja(c).leer("lugar-" + id))); } catch (Exception e) { /* se perdió: no se muestra */ }
        return r;
    }
    /** Al encender el celular o actualizar la app, Android los olvida. */
    static void otraVez(Context c) { JSONArray l = ver(c); for (int i = 0; i < l.length(); i++) try { vigila(c, l.getJSONObject(i)); } catch (JSONException e) { /* ese no */ } }

    /** ¿Toca avisar? Solo cuando de verdad cambia de afuera a adentro (o al revés): Android repite el aviso al registrarse. */
    static boolean toca(boolean sale, boolean antes, boolean ahora) { return antes != ahora && ahora != sale; }

    static void cruza(Context c, Intent i) {
        String id = i.getStringExtra("id");
        if (id == null || !sp(c).contains(id) || !i.hasExtra(LocationManager.KEY_PROXIMITY_ENTERING)) return;
        boolean ahora = i.getBooleanExtra(LocationManager.KEY_PROXIMITY_ENTERING, false), antes = sp(c).getBoolean(id, false);
        sp(c).edit().putBoolean(id, ahora).apply();
        try {
            JSONObject d = new JSONObject(new Caja(c).leer("lugar-" + id));
            if (!toca(d.optBoolean("sale"), antes, ahora)) return;
            if (id.equals(SALIDA)) { salio(c); return; }
            String t = d.getString("texto");
            Avisos.poner(c, "l" + id, t, System.currentTimeMillis() + 300);
            if (Copiloto.conduce && !EnVivo.activo()) Voz.decir(c, "Recordatorio: " + t);
            quitar(c, id);
        } catch (Exception e) { /* sin datos */ }
    }
    /** El resumen de la mañana: una vez al día, entre las 4 y el mediodía. */
    private static void salio(Context c) {
        Calendar k = Calendar.getInstance();
        int dia = k.get(Calendar.YEAR) * 1000 + k.get(Calendar.DAY_OF_YEAR), h = k.get(Calendar.HOUR_OF_DAY);
        if (h < 4 || h > 11 || sp(c).getInt("~salida", 0) == dia) return;
        sp(c).edit().putInt("~salida", dia).apply();
        Motor m = Motor.actual();
        if (m != null && m.lista) m.evento("salida", "");
    }
    private Lugares() { }
}
