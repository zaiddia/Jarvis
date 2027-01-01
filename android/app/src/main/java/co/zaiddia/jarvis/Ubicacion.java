package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.content.Context;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Looper;
import android.os.SystemClock;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/** Dónde está el teléfono, solo mientras se usa el mapa o el clima. No se guarda ni se manda a nadie más que a quien traza la ruta. */
@SuppressLint("MissingPermission")                        // el permiso lo exige Puente antes de llamar aquí
final class Ubicacion {
    private static LocationListener oye;

    private static LocationManager lm(Context c) { return c.getSystemService(LocationManager.class); }
    private static List<String> fuentes(Context c) {
        List<String> r = new ArrayList<>();
        for (String p : new String[]{Build.VERSION.SDK_INT >= 31 ? LocationManager.FUSED_PROVIDER : LocationManager.GPS_PROVIDER, LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER})
            if (!r.contains(p) && lm(c).getAllProviders().contains(p) && lm(c).isProviderEnabled(p)) r.add(p);
        return r;
    }
    static JSONObject json(Location l) throws JSONException {
        return new JSONObject().put("lat", l.getLatitude()).put("lon", l.getLongitude()).put("prec", l.hasAccuracy() ? l.getAccuracy() : 999).put("vel", l.hasSpeed() ? l.getSpeed() : -1).put("rumbo", l.hasBearing() ? l.getBearing() : -1)
                .put("t", l.getTime()).put("edad", (SystemClock.elapsedRealtimeNanos() - l.getElapsedRealtimeNanos()) / 1_000_000);
    }
    private interface Da { void de(Location l); }
    private static LocationListener lector(Da d) {
        return new LocationListener() {
            @Override public void onLocationChanged(Location l) { d.de(l); }
            @Override public void onProviderEnabled(String p) { }
            @Override public void onProviderDisabled(String p) { }
            @SuppressWarnings("deprecation") @Override public void onStatusChanged(String p, int s, Bundle b) { }
        };
    }

    /** La de ahora (o la última, si es de hace menos de dos minutos). Desde un hilo de trabajo. */
    static JSONObject una(Motor m) throws Exception {
        List<String> fs = fuentes(m);
        if (fs.isEmpty()) throw new IOException("Enciende la ubicación del celular y vuelve a intentarlo.");
        Location mejor = null;
        for (String f : fs) { Location l = lm(m).getLastKnownLocation(f); if (l != null && (mejor == null || l.getTime() > mejor.getTime())) mejor = l; }
        if (mejor != null && System.currentTimeMillis() - mejor.getTime() < 120_000) return json(mejor);
        CompletableFuture<Location> q = new CompletableFuture<>();
        LocationListener o = lector(q::complete);
        for (String f : fs) lm(m).requestLocationUpdates(f, 0, 0, o, Looper.getMainLooper());
        try { return json(q.get(20, TimeUnit.SECONDS)); }
        catch (java.util.concurrent.TimeoutException e) { if (mejor != null) return json(mejor); throw new IOException("No logré ubicarte. Acércate a una ventana o sal a cielo abierto."); }
        finally { lm(m).removeUpdates(o); }
    }
    static void seguir(Motor m, boolean on) throws IOException {
        if (oye != null) { lm(m).removeUpdates(oye); oye = null; }
        if (!on) return;
        List<String> fs = fuentes(m);
        if (fs.isEmpty()) throw new IOException("Enciende la ubicación del celular y vuelve a intentarlo.");
        oye = lector(l -> { try { m.js("Jv.evento('gps'," + json(l) + ")"); } catch (JSONException e) { /* sin datos */ } });
        for (String f : fs.contains(LocationManager.GPS_PROVIDER) ? List.of(LocationManager.GPS_PROVIDER) : fs.subList(0, 1)) lm(m).requestLocationUpdates(f, 900, 0, oye, Looper.getMainLooper());
        if (fs.contains(LocationManager.NETWORK_PROVIDER)) { Location l = lm(m).getLastKnownLocation(LocationManager.NETWORK_PROVIDER); if (l != null) try { m.js("Jv.evento('gps'," + json(l) + ")"); } catch (JSONException e) { /* sin datos */ } }
    }
    private Ubicacion() { }
}
