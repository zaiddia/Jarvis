package co.zaiddia.jarvis;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentResolver;
import android.content.ContentUris;
import android.content.ContentValues;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.ImageDecoder;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.media.AudioManager;
import android.net.Uri;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Environment;
import android.os.PowerManager;
import android.os.SystemClock;
import android.provider.AlarmClock;
import android.provider.CalendarContract;
import android.provider.ContactsContract.CommonDataKinds.Phone;
import android.provider.MediaStore;
import android.provider.Settings;
import android.util.Base64;
import android.view.KeyEvent;
import android.webkit.JavascriptInterface;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/** Lo que la página le puede pedir al teléfono. Llamar y enviar mensajes solo se deja listo: el último toque es de la persona. */
final class Puente {
    private final Motor a;
    private final Caja caja;
    private final Voz voz;
    private final ExecutorService hilos = Executors.newCachedThreadPool();
    private final Map<Integer, CompletableFuture<Object>> esperas = new ConcurrentHashMap<>();
    private int sig = 100;
    volatile JSONObject lanzado;

    Puente(Motor a, Caja caja) { this.a = a; this.caja = caja; voz = new Voz(a, a::evento); voz.prepara(); }

    @JavascriptInterface
    public void pide(int id, String accion, String json) {
        hilos.execute(() -> {
            JSONObject r = new JSONObject();
            try {
                Object v;
                try {
                    v = hace(accion, new JSONObject(json));
                    r.put("v", v == null ? JSONObject.NULL : v);
                } catch (ActivityNotFoundException e) {
                    r.put("error", "No hay una aplicación en el celular para hacer eso.");
                } catch (Exception e) {
                    r.put("error", e instanceof IOException && e.getMessage() != null ? e.getMessage() : "El celular no pudo hacerlo (" + e.getClass().getSimpleName() + ").");
                }
            } catch (JSONException e) { return; }
            a.js("Jv.vuelve(" + id + "," + r + ")");
        });
    }

    private synchronized int nueva(CompletableFuture<Object> f) { sig = sig >= 60000 ? 100 : sig + 1; esperas.put(sig, f); return sig; }

    private boolean tiene(String p) { return a.checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED; }

    Voz voz() { return voz; }
    private MainActivity frente() throws IOException { MainActivity x = a.pantalla(); if (x == null) throw new IOException("Abre Jarvis completo para hacer eso."); return x; }

    boolean permiso(String p) throws Exception {
        if (tiene(p)) return true;
        MainActivity x = frente();
        CompletableFuture<Object> f = new CompletableFuture<>();
        int q = nueva(f);
        a.runOnUiThread(() -> x.requestPermissions(new String[]{p}, q));
        f.get(5, TimeUnit.MINUTES);
        return tiene(p);
    }
    void exige(String p, String para) throws Exception { if (!permiso(p)) throw new IOException("Necesito el permiso de " + para + ". Dáselo a Jarvis en Ajustes del celular › Aplicaciones."); }
    void permisos(int q) { CompletableFuture<Object> f = esperas.remove(q); if (f != null) f.complete(true); }

    /** Abre otra pantalla y espera lo que devuelva (null si se canceló). */
    Intent espera(Intent i) throws Exception {
        MainActivity x = frente();
        CompletableFuture<Object> f = new CompletableFuture<>();
        int q = nueva(f);
        a.runOnUiThread(() -> { try { x.startActivityForResult(i, q); } catch (RuntimeException e) { f.completeExceptionally(e); } });
        try {
            return (Intent) f.get(30, TimeUnit.MINUTES);
        } catch (java.util.concurrent.ExecutionException e) {
            throw new IOException("No hay una aplicación en el celular para hacer eso.");
        }
    }
    void resultado(int q, int r, Intent d) { CompletableFuture<Object> f = esperas.remove(q); if (f != null) f.complete(r == Activity.RESULT_OK ? (d == null ? new Intent() : d) : null); }
    void pausa() { voz.sueltaMicro(); }
    void cerrar() { voz.cerrar(); hilos.shutdownNow(); }

    private Object hace(String accion, JSONObject d) throws Exception {
        switch (accion) {
            case "info": return info();
            case "guardar": caja.escribir("datos.bin", d.getString("json")); return true;
            case "secreto": caja.secreto(d.getString("nombre"), d.getString("valor"), d.getString("host")); return true;
            case "http": return Red.conLlaves(d, caja.secretos(), null);
            case "flujo": {                                 // la respuesta de la IA, a medida que la escribe
                StringBuilder j = new StringBuilder();
                long[] t = {0};
                String q = d.getString("flujo");
                Runnable suelta = () -> { if (j.length() > 0) { a.js("Jv.trozo(" + JSONObject.quote(q) + "," + JSONObject.quote(j.toString()) + ")"); j.setLength(0); } };
                JSONObject r = Red.conLlaves(d, caja.secretos(), l -> { j.append(l).append('\n'); long n = SystemClock.uptimeMillis(); if (n - t[0] > 45) { t[0] = n; suelta.run(); } });
                suelta.run();
                return r;
            }
            case "llaves": return llaves(d);
            case "flujoPara": Red.corta(d.getString("flujo")); return true;
            case "calienta": Red.calienta(d.getString("host")); return true;
            case "hablarTrozo": { String t = d.getString("texto"); boolean n = d.optBoolean("nuevo"), f = d.optBoolean("fin"); a.runOnUiThread(() -> voz.trozo(t, n, f)); return true; }
            case "pc": return Red.sobre(d, caja.secretos());
            case "pcBusca": return Red.buscaPc(d.getInt("puerto"), caja.secretos());
            case "chats": caja.escribir("chats.bin", d.getString("json")); return true;      // las conversaciones guardadas van aparte: no se reescriben con cada mensaje
            case "chatsLee": return caja.leer("chats.bin");
            case "copiaSube": return copiaSube(d);
            case "copiaBaja": return copiaBaja(d);
            case "escuchar": exige(Manifest.permission.RECORD_AUDIO, "micrófono"); { boolean sr = d.optBoolean("sinRed"); a.runOnUiThread(() -> voz.escuchar(sr)); } return true;
            case "dejaDeEscuchar": a.runOnUiThread(voz::sueltaMicro); return true;
            case "hablar": { String t = d.getString("texto"); a.runOnUiThread(() -> voz.hablar(t)); return true; }
            case "callar": a.runOnUiThread(voz::callar); return true;
            case "alarma": a.startActivity(new Intent(AlarmClock.ACTION_SET_ALARM).putExtra(AlarmClock.EXTRA_HOUR, d.getInt("hora")).putExtra(AlarmClock.EXTRA_MINUTES, d.getInt("min"))
                    .putExtra(AlarmClock.EXTRA_MESSAGE, d.optString("nombre")).putExtra(AlarmClock.EXTRA_SKIP_UI, true)); return true;
            case "temporizador": a.startActivity(new Intent(AlarmClock.ACTION_SET_TIMER).putExtra(AlarmClock.EXTRA_LENGTH, d.getInt("segundos"))
                    .putExtra(AlarmClock.EXTRA_MESSAGE, d.optString("nombre")).putExtra(AlarmClock.EXTRA_SKIP_UI, true)); return true;
            case "linterna": linterna(d.getBoolean("on")); return true;
            case "volumen": return volumen(d);
            case "musica": musica(d.getString("tecla")); return true;
            case "bateria": return bateria();
            case "contactos": return contactos();
            case "marcar": a.startActivity(new Intent(Intent.ACTION_DIAL, Uri.fromParts("tel", d.getString("numero"), null))); return true;
            case "sms": a.startActivity(new Intent(Intent.ACTION_SENDTO, Uri.fromParts("smsto", d.getString("numero"), null)).putExtra("sms_body", d.getString("texto"))); return true;
            case "abrirUrl": {
                Uri u = Uri.parse(d.getString("url"));
                if (!"https".equals(u.getScheme())) throw new IOException("Solo abro páginas seguras (https).");
                a.startActivity(new Intent(Intent.ACTION_VIEW, u)); return true;
            }
            case "apps": return apps();
            case "abrirApp": {
                Intent i = a.getPackageManager().getLaunchIntentForPackage(d.getString("paquete"));
                if (i == null) throw new IOException("Esa aplicación ya no está.");
                a.startActivity(i); return true;
            }
            case "recordar": {
                boolean av = Build.VERSION.SDK_INT < 33 || permiso(Manifest.permission.POST_NOTIFICATIONS);
                if (d.getLong("t") <= System.currentTimeMillis()) return new JSONObject().put("aviso", "Esa hora ya pasó, así que no sonará.");
                boolean ex = Avisos.poner(a, d.getString("id"), d.getString("texto"), d.getLong("t"));
                return new JSONObject().put("aviso", !av ? "Pero no sonará: Jarvis no tiene permiso de notificaciones." : ex ? "" : "Puede sonar unos minutos tarde.");
            }
            case "grabar": {
                exige(Manifest.permission.RECORD_AUDIO, "micrófono");
                if (Build.VERSION.SDK_INT >= 33) permiso(Manifest.permission.POST_NOTIFICATIONS);
                if (EnVivo.activo()) throw new IOException("Termina primero la conversación en vivo.");
                a.runOnUiThread(voz::sueltaMicro);
                Oido.pausa("graba");
                Grabadora.empezar(a, d.getString("id"));
                return true;
            }
            case "timbre": return timbre(d);
            case "dejaDeGrabar": Grabadora.parar(a); return grabaciones();
            case "grabaciones": return grabaciones();
            case "subirGrabacion": return subir(d);
            case "borrarGrabacion": { File f = Grabadora.archivo(a, d.getString("id")); return !f.exists() || f.delete(); }
            case "copiar": {
                String t = d.getString("texto");
                a.runOnUiThread(() -> a.getSystemService(ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("Jarvis", t)));
                return true;
            }
            case "olvidar": Avisos.quitar(a, d.getString("id")); return true;
            case "eventos": return eventos(d);
            case "foto": return foto(d.optBoolean("camara"));
            case "descargar": return descargar(d);
            case "leerArchivo": {
                Intent r = espera(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"));
                if (r == null || r.getData() == null) return null;
                try (InputStream in = a.getContentResolver().openInputStream(r.getData())) { if (in == null) throw new IOException("No pude abrir el archivo."); return new String(Red.todo(in, 8_000_000), StandardCharsets.UTF_8); }
            }
            case "asistente": asistente(); return true;
            case "salir": a.runOnUiThread(() -> { MainActivity x = a.pantalla(); if (x != null) x.moveTaskToBack(true); else Burbuja.cierraPanel(); }); return true;
            default: {
                Object r = Telefono.hace(a, this, caja, accion, d);
                if (r == Telefono.NADA) throw new IOException("No sé hacer «" + accion + "».");
                return r;
            }
        }
    }

    /** Las claves de Gemini: agregar (se comprueba con Google antes de guardarla), quitar una o ver cuáles descansan. Nunca se devuelven completas. */
    private JSONArray llaves(JSONObject d) throws Exception {
        String host = "generativelanguage.googleapis.com", haz = d.optString("haz");
        JSONObject s = caja.secretos().optJSONObject("clave_gemini");
        java.util.List<String> l = Llaves.lista(s == null ? "" : s.getString("v"));
        long ahora = System.currentTimeMillis();
        if (haz.equals("agregar")) for (String k : Llaves.lista(d.getString("valor"))) {
            if (l.contains(k)) continue;
            if (l.size() >= 10) throw new IOException("Ya hay 10 claves guardadas.");
            JSONObject r = Red.pedir(new JSONObject().put("url", "https://" + host + "/v1beta/models?pageSize=1").put("headers", new JSONObject().put("x-goog-api-key", k)), new JSONObject());
            if (r.getInt("status") != 200 && r.getInt("status") != 429) throw new IOException("Google no aceptó la clave que termina en " + fin(k) + ".");
            Llaves.perdona(k);
            l.add(k);
        }
        if (haz.equals("quitar") && d.getInt("n") < l.size()) l.remove(d.getInt("n"));
        if (!haz.isEmpty()) caja.secreto("clave_gemini", String.join("\n", l), host);
        JSONArray r = new JSONArray();
        String ac = Llaves.activa(String.join("\n", l), ahora);
        for (String k : l) r.put(new JSONObject().put("fin", fin(k)).put("descansa", Llaves.descansa(k, ahora)).put("usa", k.equals(ac)));
        return r;
    }
    private static String fin(String k) { return "…" + k.substring(Math.max(0, k.length() - 4)); }

    /** «Encontrar mi celular»: enciende o apaga la espera. Con «on» ausente solo dice cómo está. */
    private JSONObject timbre(JSONObject d) throws Exception {
        PowerManager pm = a.getSystemService(PowerManager.class);
        if (d.has("on")) {
            boolean on = d.getBoolean("on");
            if (on && Build.VERSION.SDK_INT >= 33 && !permiso(Manifest.permission.POST_NOTIFICATIONS)) throw new IOException("Necesito el permiso de notificaciones para poder sonar.");
            a.runOnUiThread(() -> Timbre.poner(a, on));
            if (on && !pm.isIgnoringBatteryOptimizations(a.getPackageName())) {
                try {
                    espera(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.fromParts("package", a.getPackageName(), null)));
                } catch (IOException e) { /* este teléfono no tiene esa pantalla */ }
            }
            return new JSONObject().put("on", on).put("libre", pm.isIgnoringBatteryOptimizations(a.getPackageName()));
        }
        Timbre.siHaceFalta(a);
        return new JSONObject().put("on", Timbre.activo(a)).put("libre", pm.isIgnoringBatteryOptimizations(a.getPackageName()));
    }

    /** Lo que hay grabado en el celular y, si está grabando, cuál y desde cuándo. */
    private JSONObject grabaciones() throws Exception {
        JSONObject r = new JSONObject(), fs = new JSONObject();
        File[] l = Grabadora.carpeta(a).listFiles();
        if (l != null) for (File f : l) if (f.getName().endsWith(".aac")) fs.put(f.getName().replace(".aac", ""), f.length());
        r.put("archivos", fs).put("on", Grabadora.grabando() ? Grabadora.id : "").put("desde", Grabadora.desde);
        return r;
    }

    /** Manda la grabación al PC por partes, dentro del sobre cifrado. Si se había cortado, sigue desde donde iba. */
    private JSONObject subir(JSONObject d) throws Exception {
        String id = d.getString("id");
        File f = Grabadora.archivo(a, id);
        long total = f.length();
        if (total == 0) throw new IOException("Esa grabación quedó vacía.");
        JSONObject r = parte(d, new JSONObject().put("id", id).put("accion", "estado"));
        long va = r.optLong("bytes");
        byte[] b = new byte[1_200_000];
        try (RandomAccessFile in = new RandomAccessFile(f, "r")) {
            for (int k = 0; k < 400; k++) {
                String e = r.optString("estado");
                if (e.equals("procesando") || e.equals("lista")) return r;
                if (va > total) throw new IOException("El PC tiene otra grabación con ese nombre.");
                in.seek(va);
                int n = Math.max(0, in.read(b, 0, (int) Math.min(b.length, total - va)));
                JSONObject c = new JSONObject().put("id", id).put("nombre", d.getString("nombre")).put("modo", d.optString("modo", "acta")).put("total", total).put("desde", va)
                        .put("datos", Base64.encodeToString(b, 0, n, Base64.NO_WRAP));
                r = parte(d, c);
                va = r.optLong("bytes");
                a.evento("subida", id + " " + va * 100 / total);
            }
        }
        throw new IOException("No pude terminar de enviarla.");
    }
    /** La copia de seguridad: comprimida y por partes, dentro del sobre cifrado de siempre. */
    private JSONObject copia(JSONObject d, JSONObject cuerpo) throws Exception {
        JSONObject r = Red.sobre(new JSONObject().put("base", d.getString("base")).put("bases", d.optJSONArray("bases")).put("ruta", "/api/copia").put("cuerpo", cuerpo).put("espera", 60), caja.secretos());
        int st = r.getInt("status");
        if (st == 404) throw new IOException("Actualiza Jarvis en el PC a la 12.163 o más nueva.");
        if (st != 200) throw new IOException(st == 403 ? "El PC no reconoce el código: vuelve a escanear el QR." : "El PC respondió " + st + ".");
        JSONObject v = new JSONObject(r.getString("text"));
        if (!v.optBoolean("ok")) throw new IOException(v.optString("motivo", "El PC no pudo con la copia."));
        return v;
    }
    private JSONObject copiaSube(JSONObject d) throws Exception {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        try (java.util.zip.GZIPOutputStream z = new java.util.zip.GZIPOutputStream(o)) { z.write(d.getString("json").getBytes(StandardCharsets.UTF_8)); }
        byte[] b = o.toByteArray();
        int va = 0;
        for (int k = 0; k < 120; k++) {
            int n = Math.min(1_200_000, b.length - va);
            JSONObject r = copia(d, new JSONObject().put("accion", "guarda").put("equipo", d.getString("equipo")).put("modelo", Build.MODEL).put("total", b.length).put("desde", va).put("datos", Base64.encodeToString(b, va, n, Base64.NO_WRAP)));
            if (r.optBoolean("lista")) return r;
            va = Math.max(0, Math.min(b.length - 1, r.getInt("bytes")));
        }
        throw new IOException("No pude terminar de guardar la copia.");
    }
    private String copiaBaja(JSONObject d) throws Exception {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        for (int total = 1; o.size() < total; ) {
            JSONObject r = copia(d, new JSONObject().put("accion", "baja").put("id", d.getString("id")).put("desde", o.size()));
            total = r.getInt("total");
            byte[] x = Base64.decode(r.getString("datos"), Base64.NO_WRAP);
            if (x.length == 0 || total > 60_000_000) throw new IOException("La copia llegó incompleta.");
            o.write(x);
        }
        try (InputStream z = new java.util.zip.GZIPInputStream(new java.io.ByteArrayInputStream(o.toByteArray()))) { return new String(Red.todo(z, 200_000_000), StandardCharsets.UTF_8); }
    }

    private JSONObject parte(JSONObject d, JSONObject cuerpo) throws Exception {
        JSONObject r = Red.sobre(new JSONObject().put("base", d.getString("base")).put("bases", d.optJSONArray("bases")).put("ruta", "/api/grabacion").put("cuerpo", cuerpo).put("espera", 60), caja.secretos());
        int st = r.getInt("status");
        if (st == 404) throw new IOException("Actualiza Jarvis en el PC a la 12.128 o más nueva.");
        if (st != 200) throw new IOException(st == 403 ? "El PC no reconoce el código: vuelve a escanear el QR." : "El PC respondió " + st + ".");
        JSONObject v = new JSONObject(r.getString("text"));
        if (!v.optBoolean("ok")) throw new IOException(v.optString("motivo", "El PC no la recibió."));
        return v;
    }

    private JSONObject info() throws Exception {
        JSONObject r = new JSONObject().put("version", BuildConfig.VERSION_NAME).put("secretos", new JSONArray());
        JSONObject s = caja.secretos();
        if (s.names() != null) r.put("secretos", s.names());
        try {
            r.put("datos", caja.leer("datos.bin"));
        } catch (Exception e) {
            r.put("aviso", "No pude abrir tus datos guardados. Los aparté sin borrarlos y empiezo de nuevo; si tienes una copia, recupérala en Ajustes.");
        }
        r.put("permisos", new JSONObject().put("calendario", tiene(Manifest.permission.READ_CALENDAR)));
        r.put("lanzado", lanzado);
        lanzado = null;
        return r;
    }

    private void linterna(boolean on) throws Exception {
        CameraManager cm = a.getSystemService(CameraManager.class);
        for (String id : cm.getCameraIdList())
            if (Boolean.TRUE.equals(cm.getCameraCharacteristics(id).get(CameraCharacteristics.FLASH_INFO_AVAILABLE))) { cm.setTorchMode(id, on); return; }
        throw new IOException("Este celular no tiene linterna.");
    }

    private JSONObject volumen(JSONObject d) throws JSONException, IOException {
        AudioManager am = a.getSystemService(AudioManager.class);
        int max = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC), v = am.getStreamVolume(AudioManager.STREAM_MUSIC);
        v = d.has("a") ? Math.round(d.getInt("a") * max / 100f) : v + d.getInt("mas") * Math.max(1, max / 15);
        try {
            am.setStreamVolume(AudioManager.STREAM_MUSIC, Math.max(0, Math.min(max, v)), AudioManager.FLAG_SHOW_UI);
        } catch (SecurityException e) { throw new IOException("El modo No molestar no me deja cambiar el volumen."); }
        return new JSONObject().put("a", Math.round(am.getStreamVolume(AudioManager.STREAM_MUSIC) * 100f / max));
    }

    private void musica(String t) {
        int k = switch (t) { case "siguiente" -> KeyEvent.KEYCODE_MEDIA_NEXT; case "anterior" -> KeyEvent.KEYCODE_MEDIA_PREVIOUS; case "sigue" -> KeyEvent.KEYCODE_MEDIA_PLAY; default -> KeyEvent.KEYCODE_MEDIA_PAUSE; };
        AudioManager am = a.getSystemService(AudioManager.class);
        long n = SystemClock.uptimeMillis();
        am.dispatchMediaKeyEvent(new KeyEvent(n, n, KeyEvent.ACTION_DOWN, k, 0));
        am.dispatchMediaKeyEvent(new KeyEvent(n, n, KeyEvent.ACTION_UP, k, 0));
    }

    private JSONObject bateria() throws JSONException, IOException {
        Intent i = a.registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if (i == null) throw new IOException("No pude leer la batería.");
        int s = i.getIntExtra(BatteryManager.EXTRA_STATUS, 0);
        return new JSONObject().put("nivel", i.getIntExtra(BatteryManager.EXTRA_LEVEL, 0) * 100 / Math.max(1, i.getIntExtra(BatteryManager.EXTRA_SCALE, 100)))
                .put("cargando", s == BatteryManager.BATTERY_STATUS_CHARGING || s == BatteryManager.BATTERY_STATUS_FULL);
    }

    private JSONArray contactos() throws Exception {
        exige(Manifest.permission.READ_CONTACTS, "contactos");
        JSONArray r = new JSONArray();
        try (Cursor c = a.getContentResolver().query(Phone.CONTENT_URI, new String[]{Phone.DISPLAY_NAME, Phone.NUMBER}, null, null, Phone.IS_SUPER_PRIMARY + " DESC")) {
            while (c != null && c.moveToNext()) if (c.getString(0) != null && c.getString(1) != null) r.put(new JSONObject().put("nombre", c.getString(0)).put("numero", c.getString(1)));
        }
        return r;
    }

    private JSONArray apps() throws JSONException {
        PackageManager pm = a.getPackageManager();
        JSONArray r = new JSONArray();
        for (ResolveInfo x : pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0))
            if (!x.activityInfo.packageName.equals(a.getPackageName())) r.put(new JSONObject().put("nombre", String.valueOf(x.loadLabel(pm))).put("paquete", x.activityInfo.packageName));
        return r;
    }

    private JSONArray eventos(JSONObject d) throws Exception {
        JSONArray r = new JSONArray();
        if (d.optBoolean("callado") ? !tiene(Manifest.permission.READ_CALENDAR) : !permiso(Manifest.permission.READ_CALENDAR)) return r;
        Uri.Builder u = CalendarContract.Instances.CONTENT_URI.buildUpon();
        long de = d.getLong("desde"), a1 = d.getLong("hasta");
        ContentUris.appendId(u, de);
        ContentUris.appendId(u, a1);
        try (Cursor c = a.getContentResolver().query(u.build(), new String[]{CalendarContract.Instances.TITLE, CalendarContract.Instances.BEGIN, CalendarContract.Instances.END, CalendarContract.Instances.ALL_DAY, CalendarContract.Instances.EVENT_ID},
                CalendarContract.Instances.VISIBLE + "=1", null, CalendarContract.Instances.BEGIN + " ASC")) {
            while (c != null && c.moveToNext()) {
                boolean todo = c.getInt(3) == 1;
                long ini = c.getLong(1), fin = c.getLong(2);
                if (todo) {                                         // los de todo el día vienen en hora universal
                    java.util.TimeZone z = java.util.TimeZone.getDefault();
                    ini -= z.getOffset(ini);
                    fin -= z.getOffset(fin);
                    if (fin <= de || ini >= a1) continue;
                }
                r.put(new JSONObject().put("titulo", c.getString(0) == null ? "Sin título" : c.getString(0)).put("a", ini).put("b", fin).put("todo", todo).put("id", c.getLong(4)));
            }
        }
        return r;
    }

    /** Una foto achicada, como data:image/jpeg. La que se toma con la cámara no se queda en la galería. */
    private Object foto(boolean camara) throws Exception {
        ContentResolver cr = a.getContentResolver();
        Uri u;
        if (camara) {
            exige(Manifest.permission.CAMERA, "cámara");       // al declararla para «ojos en vivo», Android la pide también para tomar fotos
            if (Build.VERSION.SDK_INT < 29) throw new IOException("En este Android toma la foto con la cámara y escógela de la galería.");
            ContentValues v = new ContentValues();
            v.put(MediaStore.Images.Media.DISPLAY_NAME, "jarvis_" + System.currentTimeMillis() + ".jpg");
            v.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
            u = cr.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
            if (u == null) throw new IOException("No hay espacio para la foto.");
        } else {
            Intent r = espera(new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*"));
            if (r == null || r.getData() == null) return null;
            u = r.getData();
        }
        try {
            if (camara && espera(new Intent(MediaStore.ACTION_IMAGE_CAPTURE).putExtra(MediaStore.EXTRA_OUTPUT, u).addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION)) == null) return null;
            return achicar(cr, u);
        } finally {
            if (camara) cr.delete(u, null, null);
        }
    }

    static String achicar(ContentResolver cr, Uri u) throws IOException {
        Bitmap b;
        if (Build.VERSION.SDK_INT >= 28) b = ImageDecoder.decodeBitmap(ImageDecoder.createSource(cr, u), (dec, inf, src) -> {
            dec.setAllocator(ImageDecoder.ALLOCATOR_SOFTWARE);
            float k = 1600f / Math.max(inf.getSize().getWidth(), inf.getSize().getHeight());
            if (k < 1) dec.setTargetSize(Math.max(1, Math.round(inf.getSize().getWidth() * k)), Math.max(1, Math.round(inf.getSize().getHeight() * k)));
        });
        else {
            b = MediaStore.Images.Media.getBitmap(cr, u);
            float k = 1600f / Math.max(b.getWidth(), b.getHeight());
            if (k < 1) b = Bitmap.createScaledBitmap(b, Math.max(1, Math.round(b.getWidth() * k)), Math.max(1, Math.round(b.getHeight() * k)), true);
        }
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        b.compress(Bitmap.CompressFormat.JPEG, 85, o);
        return "data:image/jpeg;base64," + Base64.encodeToString(o.toByteArray(), Base64.NO_WRAP);
    }

    private String descargar(JSONObject d) throws Exception {
        String nombre = d.getString("nombre").replaceAll("[\\\\/:*?\"<>|]", "_");
        byte[] b = d.getString("texto").getBytes(StandardCharsets.UTF_8);
        ContentResolver cr = a.getContentResolver();
        Uri u;
        if (Build.VERSION.SDK_INT >= 29) {
            ContentValues v = new ContentValues();
            v.put(MediaStore.Downloads.DISPLAY_NAME, nombre);
            v.put(MediaStore.Downloads.MIME_TYPE, d.getString("tipo"));
            v.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/Jarvis");
            u = cr.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
        } else {
            Intent r = espera(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(d.getString("tipo")).putExtra(Intent.EXTRA_TITLE, nombre));
            if (r == null) return "No guardé nada.";
            u = r.getData();
        }
        if (u == null) throw new IOException("No pude crear el archivo.");
        try (OutputStream o = cr.openOutputStream(u)) { if (o == null) throw new IOException("No pude guardar el archivo."); o.write(b); }
        return Build.VERSION.SDK_INT >= 29 ? "Quedó en Descargas › Jarvis: " + nombre : "Guardado: " + nombre;
    }

    private void asistente() {
        a.runOnUiThread(() -> {
            try {
                a.startActivity(new Intent(Settings.ACTION_VOICE_INPUT_SETTINGS));
            } catch (ActivityNotFoundException e) {
                a.startActivity(new Intent(Build.VERSION.SDK_INT >= 24 ? Settings.ACTION_MANAGE_DEFAULT_APPS_SETTINGS : Settings.ACTION_SETTINGS));
            }
        });
    }
}
