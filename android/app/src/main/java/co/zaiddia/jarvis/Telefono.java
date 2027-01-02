package co.zaiddia.jarvis;

import android.Manifest;
import android.app.NotificationManager;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.ContentResolver;
import android.content.ContentUris;
import android.content.ContentValues;
import android.content.Intent;
import android.database.Cursor;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.PowerManager;
import android.provider.CalendarContract;
import android.provider.MediaStore;
import android.provider.Settings;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.io.OutputStream;
import java.util.List;
import java.util.Map;
import java.util.TimeZone;

/** Los poderes nuevos de la 2.0: notificaciones, pantalla, conversación en vivo, correo, casa, mapa, brillo y bloqueo. */
final class Telefono {
    static final Object NADA = new Object();

    static Object hace(Motor a, Puente p, Caja caja, String accion, JSONObject d) throws Exception {
        switch (accion) {
            case "poderes": return poderes(a);
            case "poder": p.espera(pantalla(a, d.getString("cual"))); return poderes(a);
            case "permiso": { boolean[] r = {true}; for (String x : d.getString("cual").split(",")) r[0] &= p.permiso(permiso(x)); return r[0]; }
            case "despierto": return despierto(a, p, d);
            case "reposo": a.runOnUiThread(() -> Despierto.reposa(d.optBoolean("on", true))); return true;
            case "atento": a.runOnUiThread(() -> Burbuja.atento(a, d.optBoolean("on"))); return true;
            case "burbujaDatos": {                            // los caracteres y el color, para el menú de la burbuja
                Despierto.sp(a).edit().putString("personas", d.getJSONArray("personas").toString()).putString("persona", d.getString("persona")).putInt("color", d.getInt("color")).apply();
                a.runOnUiThread(Burbuja::repinta);
                return true;
            }
            case "tarjeta": {                                 // contestar encima de la otra aplicación; false si Jarvis ya está a la vista
                java.util.concurrent.CompletableFuture<Boolean> f = new java.util.concurrent.CompletableFuture<>();
                a.runOnUiThread(() -> f.complete(Burbuja.muestra(a, d.optString("pregunta"), d.optString("texto"), d.optBoolean("siNo"))));
                return f.get(5, java.util.concurrent.TimeUnit.SECONDS);
            }
            case "fotoRapida": return Foto.toma(a);
            case "manos": return Manos.hace(a, d);
            case "tecladoDa": Teclado.da(d.getString("id"), d.optString("texto"), d.optString("error")); return true;
            case "ventana": new Caja(a).escribir("ventana.bin", d.toString()); Ventana.pinta(a); return true;
            case "ventanaPon": {
                android.appwidget.AppWidgetManager w = a.getSystemService(android.appwidget.AppWidgetManager.class);
                if (w == null || !w.isRequestPinAppWidgetSupported() || !w.requestPinAppWidget(new ComponentName(a, Ventana.class), null, null)) throw new IOException("Deja presionada la pantalla de inicio, toca Widgets y busca Jarvis.");
                return true;
            }
            case "abrePanel": a.runOnUiThread(() -> Burbuja.abrePanel(a)); return Settings.canDrawOverlays(a);
            case "cierraPanel": a.runOnUiThread(Burbuja::cierraPanel); return true;
            case "notis": return Lector.lista(a);
            case "responderNoti": Lector.responder(a, d.getString("id"), d.getString("texto")); return true;
            case "sonando": return Lector.suena(a);
            case "ponerMusica": {
                Intent i = new Intent(MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH).putExtra(MediaStore.EXTRA_MEDIA_FOCUS, "vnd.android.cursor.item/*").putExtra("query", d.getString("q"));
                if (!d.optString("paquete").isEmpty()) i.setPackage(d.getString("paquete"));
                a.startActivity(i); return true;
            }
            case "brillo": return brillo(a, d);
            case "bloquear": {
                DevicePolicyManager dp = a.getSystemService(DevicePolicyManager.class);
                if (!dp.isAdminActive(new ComponentName(a, Admin.class))) throw new IOException("Para bloquear la pantalla, enciende «Bloquear la pantalla» en Ajustes › Poderes del teléfono.");
                dp.lockNow(); return true;
            }
            case "sonido": return sonido(a, d.getString("modo"));
            case "panelAjuste": {
                String q = d.getString("cual");
                a.startActivity(new Intent(q.equals("bluetooth") ? Settings.ACTION_BLUETOOTH_SETTINGS : q.equals("datos") ? (Build.VERSION.SDK_INT >= 29 ? Settings.Panel.ACTION_INTERNET_CONNECTIVITY : Settings.ACTION_WIRELESS_SETTINGS) : q.equals("ubicacion") ? Settings.ACTION_LOCATION_SOURCE_SETTINGS
                        : q.equals("avion") ? Settings.ACTION_AIRPLANE_MODE_SETTINGS : Build.VERSION.SDK_INT >= 29 ? Settings.Panel.ACTION_WIFI : Settings.ACTION_WIFI_SETTINGS));
                return true;
            }
            case "inicio": a.startActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)); return true;
            case "pantalla": return Captura.toma(a);
            case "vivo": return vivo(a, p, caja, d);
            case "oidoBajar": Oido.bajar(a, n -> a.evento("oido%", String.valueOf(n))); a.runOnUiThread(() -> Despierto.revisa(a)); return true;
            case "oidoQuitar": Oido.quitar(a); return true;
            case "correo": return correo(caja, d);
            case "casaBuscar": { JSONArray r = new JSONArray(); for (String ip : Casa.buscar(3500)) r.put(ip); return r; }
            case "casaPide": {
                String ip = d.getString("ip");
                if (!Red.privada(ip) || !ip.matches("[\\d.]+")) throw new IOException("Solo hablo con aparatos de tu wifi.");
                return Casa.pide(ip, d.getInt("cmd"), d.getJSONObject("msg").toString());
            }
            case "ubicacion": p.exige(Manifest.permission.ACCESS_FINE_LOCATION, "ubicación"); return Ubicacion.una(a);
            case "seguir": {
                boolean on = d.getBoolean("on");
                if (on) p.exige(Manifest.permission.ACCESS_FINE_LOCATION, "ubicación");
                IOException[] e = {null};
                java.util.concurrent.CountDownLatch l = new java.util.concurrent.CountDownLatch(1);
                a.runOnUiThread(() -> { try { Ubicacion.seguir(a, on); MainActivity m = a.tarea(); if (m != null) m.encendida(on); Despierto.viaje(a, on && d.optBoolean("viaje")); } catch (IOException x) { e[0] = x; } l.countDown(); });
                l.await();
                if (e[0] != null) throw e[0];
                return true;
            }
            case "alarmaPropia": {
                if (Build.VERSION.SDK_INT >= 33) p.permiso(Manifest.permission.POST_NOTIFICATIONS);
                long t = d.optLong("t");
                String di = d.optString("dias"), h = d.optString("h");
                if (!di.isEmpty()) t = Avisos.siguiente(h, di, System.currentTimeMillis());
                if (t <= System.currentTimeMillis()) throw new IOException("Esa hora ya pasó.");
                boolean ex = Avisos.poner(a, d.getString("id"), new JSONObject().put("t", d.getString("texto")).put("k", d.optString("tipo", "alarma")).put("dias", di).put("h", h).toString(), t);
                return new JSONObject().put("t", t).put("aviso", ex ? "" : "Puede sonar unos minutos tarde.");
            }
            case "evento": return evento(a, p, d);
            case "archivo": return archivo(a, d);
            case "sonar": { byte[] b = Base64.decode(d.getString("b64"), Base64.DEFAULT); int hz = d.optInt("hz", 24000); a.runOnUiThread(() -> p.voz().sonar(b, hz)); return true; }
            case "leeMapa": { java.io.File fijo = Ciudad.calles(a, clave(d)); if (fijo.exists()) try (java.io.InputStream in = Ciudad.lee(fijo)) { return new JSONObject().put("t", fijo.lastModified()).put("fijo", true).put("txt", new String(Red.todo(in, 12_000_000), java.nio.charset.StandardCharsets.UTF_8)); } java.io.File f = calles(a, clave(d)); if (!f.exists()) return null; try (java.io.InputStream in = new java.io.FileInputStream(f)) { return new JSONObject().put("t", f.lastModified()).put("txt", new String(Red.todo(in, 8_000_000), java.nio.charset.StandardCharsets.UTF_8)); } }
            case "guardaMapa": {                              // las calles ya vistas quedan en el celular: la próxima vez salen al instante y sin internet
                if (d.optBoolean("fijo")) { Ciudad.escribe(Ciudad.calles(a, clave(d)), d.getString("txt").getBytes(java.nio.charset.StandardCharsets.UTF_8)); return true; }
                java.io.File f = calles(a, clave(d));
                java.io.File[] l = f.getParentFile().listFiles();
                if (l != null && l.length > 160) { java.util.Arrays.sort(l, java.util.Comparator.comparingLong(java.io.File::lastModified)); for (int i = 0; i < 40; i++) if (!l[i].delete()) break; }
                try (OutputStream o = new java.io.FileOutputStream(f)) { o.write(d.getString("txt").getBytes(java.nio.charset.StandardCharsets.UTF_8)); }
                return true;
            }
            case "mapaBaja": return Ciudad.baja(a, d.getString("url"));
            case "mapaOcupa": return Ciudad.ocupa(a);
            case "mapaQuita": Ciudad.quitar(a); return true;
            case "llamada": return Copiloto.hace(a, d.getString("haz"));
            case "carro": {                                   // qué Bluetooth es el carro, y entrar o salir a mano
                if (d.has("nombre")) { Despierto.sp(a).edit().putString("carro", d.getString("nombre")).apply(); a.runOnUiThread(() -> { Copiloto.vigila(a, false); Despierto.revisa(a); }); }
                if (d.has("on")) { boolean on = d.getBoolean("on"); if (on) { p.exige(Manifest.permission.ACCESS_FINE_LOCATION, "ubicación"); p.permiso(Manifest.permission.RECORD_AUDIO); } a.runOnUiThread(() -> Copiloto.cambia(a, on)); }
                return new JSONObject().put("conectados", Copiloto.conectados(a)).put("nombre", Despierto.sp(a).getString("carro", "")).put("conduce", Copiloto.conduce);
            }
            case "lugar": return lugar(a, p, d);
            case "ojos": p.exige(Manifest.permission.CAMERA, "cámara"); a.ojos = d.getBoolean("on"); { boolean on = a.ojos; a.runOnUiThread(() -> { MainActivity m = a.tarea(); if (m != null) m.encendida(on); }); } return true;
            case "despierta": { boolean on = d.getBoolean("on"); a.runOnUiThread(() -> { MainActivity m = a.tarea(); if (m != null) m.encendida(on); }); return true; }
            case "pip": a.runOnUiThread(() -> { try { android.media.ToneGenerator g = new android.media.ToneGenerator(AudioManager.STREAM_MUSIC, 45); g.startTone(d.optBoolean("baja") ? android.media.ToneGenerator.TONE_PROP_NACK : android.media.ToneGenerator.TONE_PROP_BEEP, 90); a.luego(g::release, 400); } catch (RuntimeException e) { /* sin sonido libre */ } }); return true;
            case "tono": a.runOnUiThread(() -> p.voz().tono((float) d.optDouble("tono", 1), (float) d.optDouble("ritmo", 1))); return true;
            default: return NADA;
        }
    }

    private static String clave(JSONObject d) throws JSONException, IOException { String k = d.getString("k"); if (!k.matches("[-\\w]{1,40}")) throw new IOException("Ese pedazo de mapa no existe."); return k; }
    /** Recordatorios por lugar y el resumen al salir de casa. */
    private static Object lugar(Motor a, Puente p, JSONObject d) throws Exception {
        switch (d.getString("haz")) {
            case "poner": {
                p.exige(Manifest.permission.ACCESS_FINE_LOCATION, "ubicación");
                if (!Lugares.puede(a) && Build.VERSION.SDK_INT >= 29 && !p.permiso(Manifest.permission.ACCESS_BACKGROUND_LOCATION))
                    throw new IOException("Para avisarte al llegar o salir necesito la ubicación en «Permitir todo el tiempo»: Ajustes del celular › Aplicaciones › Jarvis › Permisos › Ubicación.");
                if (Build.VERSION.SDK_INT >= 33) p.permiso(Manifest.permission.POST_NOTIFICATIONS);
                Lugares.poner(a, d); return true;
            }
            case "quitar": Lugares.quitar(a, d.getString("id")); return true;
            default: return Lugares.ver(a);
        }
    }
    private static java.io.File calles(Motor a, String k) throws IOException {
        java.io.File c = new java.io.File(a.getCacheDir(), "calles");
        if (!c.isDirectory() && !c.mkdirs()) throw new IOException("No hay espacio para el mapa.");
        return new java.io.File(c, k + ".json");
    }
    private static String permiso(String x) throws IOException {
        return switch (x) {
            case "microfono" -> Manifest.permission.RECORD_AUDIO;
            case "ubicacion" -> Manifest.permission.ACCESS_FINE_LOCATION;
            case "avisos" -> Build.VERSION.SDK_INT >= 33 ? Manifest.permission.POST_NOTIFICATIONS : Manifest.permission.INTERNET;
            case "contactos" -> Manifest.permission.READ_CONTACTS;
            case "calendario" -> Manifest.permission.WRITE_CALENDAR;
            default -> throw new IOException("No conozco ese permiso.");
        };
    }

    private static JSONObject poderes(Motor a) throws JSONException {
        return new JSONObject().put("encima", Settings.canDrawOverlays(a)).put("notis", Lector.permitido(a)).put("brillo", Settings.System.canWrite(a))
                .put("bloqueo", a.getSystemService(DevicePolicyManager.class).isAdminActive(new ComponentName(a, Admin.class))).put("nomolestar", a.getSystemService(NotificationManager.class).isNotificationPolicyAccessGranted())
                .put("libre", a.getSystemService(PowerManager.class).isIgnoringBatteryOptimizations(a.getPackageName())).put("completa", Build.VERSION.SDK_INT < 34 || a.getSystemService(NotificationManager.class).canUseFullScreenIntent())
                .put("teclado", Teclado.encendido(a)).put("manos", Manos.listas()).put("widget", Ventana.hay(a)).put("oidoListo", Oido.listo(a)).put("oidoBajando", Oido.bajando()).put("oye", Despierto.oye()).put("reposo", Despierto.reposo)
                .put("burbuja", Despierto.quiere(a, "burbuja")).put("oido", Despierto.quiere(a, "oido")).put("bateria", Despierto.quiere(a, "bateria")).put("leer", Despierto.quiere(a, "leer")).put("conductor", Despierto.quiere(a, "conductor")).put("llamadas", Despierto.quiere(a, "llamadas")).put("salida", Despierto.quiere(a, "salida")).put("carro", Despierto.sp(a).getString("carro", "")).put("conduce", Copiloto.conduce).put("siempre", Lugares.puede(a));
    }
    /** La pantalla de Android donde la persona da (o quita) cada poder. */
    private static Intent pantalla(Motor a, String q) throws IOException {
        Uri yo = Uri.fromParts("package", a.getPackageName(), null);
        return switch (q) {
            case "encima" -> new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, yo);
            case "notis" -> new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS);
            case "brillo" -> new Intent(Settings.ACTION_MANAGE_WRITE_SETTINGS, yo);
            case "bloqueo" -> new Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, new ComponentName(a, Admin.class)).putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, "Solo para bloquear la pantalla cuando se lo pidas a Jarvis. No puede borrar datos ni cambiar tu clave.");
            case "nomolestar" -> new Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS);
            case "libre" -> new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, yo);
            case "completa" -> new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, yo);
            case "teclado" -> new Intent(Settings.ACTION_INPUT_METHOD_SETTINGS);
            case "manos" -> new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS);
            case "app" -> new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, yo);
            default -> throw new IOException("No conozco ese permiso.");
        };
    }

    private static JSONObject despierto(Motor a, Puente p, JSONObject d) throws Exception {
        for (String q : new String[]{"burbuja", "oido", "bateria", "leer", "conductor", "llamadas", "salida"}) {
            if (!d.has(q)) continue;
            boolean on = d.getBoolean(q);
            if (on && q.equals("burbuja") && !Settings.canDrawOverlays(a)) throw new IOException("Primero permite «Mostrar sobre otras aplicaciones».");
            if (on && q.equals("leer") && !Lector.permitido(a)) throw new IOException("Primero dale a Jarvis el «Acceso a notificaciones».");
            if (on && q.equals("llamadas")) { if (!Lector.permitido(a)) throw new IOException("Primero dale a Jarvis el «Acceso a notificaciones»."); p.exige(Manifest.permission.RECORD_AUDIO, "micrófono"); p.permiso(Manifest.permission.ANSWER_PHONE_CALLS); }
            if (on && q.equals("conductor")) p.exige(Manifest.permission.ACCESS_FINE_LOCATION, "ubicación");
            if (on && q.equals("oido")) { p.exige(Manifest.permission.RECORD_AUDIO, "micrófono"); if (!Oido.listo(a)) throw new IOException("Primero baja el oído sin internet."); }
            if (on && Build.VERSION.SDK_INT >= 33) p.permiso(Manifest.permission.POST_NOTIFICATIONS);
            Despierto.sp(a).edit().putBoolean(q, on).apply();
        }
        Despierto.reposo = false;
        a.runOnUiThread(() -> Despierto.revisa(a));
        Thread.sleep(700);
        return poderes(a);
    }

    private static JSONObject brillo(Motor a, JSONObject d) throws Exception {
        if (!Settings.System.canWrite(a)) throw new IOException("Para cambiar el brillo, enciende «Cambiar el brillo» en Ajustes › Poderes del teléfono.");
        ContentResolver c = a.getContentResolver();
        if (d.optBoolean("auto")) { Settings.System.putInt(c, Settings.System.SCREEN_BRIGHTNESS_MODE, Settings.System.SCREEN_BRIGHTNESS_MODE_AUTOMATIC); return new JSONObject().put("auto", true); }
        int v = Settings.System.getInt(c, Settings.System.SCREEN_BRIGHTNESS, 128) * 100 / 255;
        v = Math.max(1, Math.min(100, d.has("a") ? d.getInt("a") : v + d.getInt("mas")));
        Settings.System.putInt(c, Settings.System.SCREEN_BRIGHTNESS_MODE, Settings.System.SCREEN_BRIGHTNESS_MODE_MANUAL);
        Settings.System.putInt(c, Settings.System.SCREEN_BRIGHTNESS, Math.max(2, v * 255 / 100));
        return new JSONObject().put("a", v);
    }
    private static Object sonido(Motor a, String m) throws IOException {
        NotificationManager nm = a.getSystemService(NotificationManager.class);
        if (!nm.isNotificationPolicyAccessGranted() && !m.equals("vibrar")) throw new IOException("Para eso, enciende «No molestar» en Ajustes › Poderes del teléfono.");
        AudioManager am = a.getSystemService(AudioManager.class);
        try {
            switch (m) {
                case "nomolestar" -> nm.setInterruptionFilter(NotificationManager.INTERRUPTION_FILTER_PRIORITY);
                case "molestar" -> nm.setInterruptionFilter(NotificationManager.INTERRUPTION_FILTER_ALL);
                case "silencio" -> am.setRingerMode(AudioManager.RINGER_MODE_SILENT);
                case "vibrar" -> am.setRingerMode(AudioManager.RINGER_MODE_VIBRATE);
                default -> am.setRingerMode(AudioManager.RINGER_MODE_NORMAL);
            }
        } catch (SecurityException e) { throw new IOException("Android no me dejó cambiar el sonido: enciende «No molestar» en Poderes del teléfono."); }
        return true;
    }

    private static Object vivo(Motor a, Puente p, Caja caja, JSONObject d) throws Exception {
        switch (d.getString("haz")) {
            case "empieza": {
                JSONObject c = caja.secretos().optJSONObject("clave_gemini");
                if (c == null) throw new IOException("Para conversar en vivo necesito tu clave de Google Gemini (es gratis). Pégala en Ajustes.");
                p.exige(Manifest.permission.RECORD_AUDIO, "micrófono");
                if (Build.VERSION.SDK_INT >= 33) p.permiso(Manifest.permission.POST_NOTIFICATIONS);
                a.runOnUiThread(() -> { p.voz().callar(); p.voz().sueltaMicro(); });
                Oido.pausa("vivo");
                Thread.sleep(Oido.oyendo() ? 140 : 30);
                EnVivo.empieza(a, c.getString("v"), d);
                return true;
            }
            case "termina": EnVivo.termina(""); return true;
            case "mudo": return EnVivo.mudo(d.getBoolean("on"));
            case "texto": EnVivo.texto(d.getString("texto")); return true;
            case "contexto": EnVivo.contexto(d.getString("texto")); return true;
            case "calla": EnVivo.calle(); return true;
            case "olvida": EnVivo.olvida(); return true;
            case "imagen": EnVivo.imagen(d.getString("img")); return true;
            case "respuesta": EnVivo.respuesta(d.getString("id"), d.getString("nombre"), d.getString("texto")); return true;
            default: return EnVivo.activo();
        }
    }

    private static Object correo(Caja caja, JSONObject d) throws Exception {
        JSONObject s = caja.secretos().optJSONObject("correo");
        if (s == null) throw new IOException("Primero conecta tu Gmail en Ajustes › Correo.");
        String u = d.getString("cuenta"), c = s.getString("v");
        if (!("imap.gmail.com/" + u).equalsIgnoreCase(s.getString("h"))) throw new IOException("Vuelve a conectar tu Gmail: cambió la cuenta.");
        try {
            switch (d.getString("haz")) {
                case "ver": { JSONArray r = new JSONArray(); for (Map<String, String> m : Correo.ver(u, c, d.optString("busca"), Math.min(25, d.optInt("n", 10)))) r.put(new JSONObject(m)); return r; }
                case "leer": return new JSONObject(Correo.leer(u, c, d.getString("id")));
                case "enviar": Correo.enviar(u, c, d.getString("para"), d.getString("asunto"), d.getString("texto"), d.optString("mid")); return true;
                default: throw new IOException("No sé hacer eso con el correo.");
            }
        } catch (java.net.UnknownHostException | java.net.ConnectException e) { throw new IOException("Sin internet.");
        } catch (java.net.SocketTimeoutException e) { throw new IOException("Gmail no respondió a tiempo."); }
    }

    /** Crear, mover o borrar una cita del calendario del teléfono (Google la sincroniza solo). Borrar se confirma antes, en la página. */
    private static Object evento(Motor a, Puente p, JSONObject d) throws Exception {
        p.exige(Manifest.permission.READ_CALENDAR, "calendario");
        p.exige(Manifest.permission.WRITE_CALENDAR, "calendario");
        ContentResolver cr = a.getContentResolver();
        String haz = d.getString("haz");
        if (haz.equals("crear")) {
            long cal = -1;
            try (Cursor c = cr.query(CalendarContract.Calendars.CONTENT_URI, new String[]{CalendarContract.Calendars._ID}, CalendarContract.Calendars.CALENDAR_ACCESS_LEVEL + ">=" + CalendarContract.Calendars.CAL_ACCESS_CONTRIBUTOR + " AND " + CalendarContract.Calendars.VISIBLE + "=1", null,
                    CalendarContract.Calendars.IS_PRIMARY + " DESC, " + CalendarContract.Calendars.ACCOUNT_TYPE + "='com.google' DESC")) { if (c != null && c.moveToFirst()) cal = c.getLong(0); }
            if (cal < 0) throw new IOException("No encontré un calendario en el celular. Abre Google Calendar una vez e inicia sesión.");
            ContentValues v = new ContentValues();
            v.put(CalendarContract.Events.CALENDAR_ID, cal);
            v.put(CalendarContract.Events.TITLE, d.getString("titulo"));
            v.put(CalendarContract.Events.DTSTART, d.getLong("a"));
            v.put(CalendarContract.Events.DTEND, d.getLong("b"));
            v.put(CalendarContract.Events.ALL_DAY, d.optBoolean("todo") ? 1 : 0);
            v.put(CalendarContract.Events.EVENT_TIMEZONE, d.optBoolean("todo") ? "UTC" : TimeZone.getDefault().getID());
            Uri u = cr.insert(CalendarContract.Events.CONTENT_URI, v);
            if (u == null) throw new IOException("El calendario no la aceptó.");
            if (!d.optBoolean("todo")) { ContentValues r = new ContentValues(); r.put(CalendarContract.Reminders.EVENT_ID, ContentUris.parseId(u)); r.put(CalendarContract.Reminders.MINUTES, 15); r.put(CalendarContract.Reminders.METHOD, CalendarContract.Reminders.METHOD_ALERT); cr.insert(CalendarContract.Reminders.CONTENT_URI, r); }
            return ContentUris.parseId(u);
        }
        Uri u = ContentUris.withAppendedId(CalendarContract.Events.CONTENT_URI, d.getLong("id"));
        try (Cursor c = cr.query(u, new String[]{CalendarContract.Events.RRULE}, null, null, null)) {
            if (c == null || !c.moveToFirst()) throw new IOException("Esa cita ya no está.");
            if (c.getString(0) != null && !c.getString(0).isEmpty()) throw new IOException("Esa cita se repite. Cámbiala en Google Calendar para no dañar las demás.");
        }
        if (haz.equals("borrar")) return cr.delete(u, null, null) > 0;
        ContentValues v = new ContentValues();
        v.put(CalendarContract.Events.DTSTART, d.getLong("a"));
        v.put(CalendarContract.Events.DTEND, d.getLong("b"));
        return cr.update(u, v, null, null) > 0;
    }

    /** Guarda un archivo hecho por Jarvis en Descargas › Jarvis y lo abre. */
    private static Object archivo(Motor a, JSONObject d) throws Exception {
        if (Build.VERSION.SDK_INT < 29) throw new IOException("Para crear documentos necesito Android 10 o más nuevo.");
        String nombre = d.getString("nombre").replaceAll("[\\\\/:*?\"<>|]", "_"), tipo = d.getString("tipo");
        ContentValues v = new ContentValues();
        v.put(MediaStore.Downloads.DISPLAY_NAME, nombre);
        v.put(MediaStore.Downloads.MIME_TYPE, tipo);
        boolean foto = tipo.startsWith("image/");
        v.put(MediaStore.Downloads.RELATIVE_PATH, (foto ? Environment.DIRECTORY_PICTURES : Environment.DIRECTORY_DOWNLOADS) + "/Jarvis");
        ContentResolver cr = a.getContentResolver();
        Uri u = cr.insert(foto ? MediaStore.Images.Media.EXTERNAL_CONTENT_URI : MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
        if (u == null) throw new IOException("No pude crear el archivo.");
        try (OutputStream o = cr.openOutputStream(u)) { if (o == null) throw new IOException("No pude guardar el archivo."); o.write(Base64.decode(d.getString("b64"), Base64.DEFAULT)); }
        boolean abre = d.optBoolean("abrir");
        if (abre) try { a.startActivity(new Intent(Intent.ACTION_VIEW).setDataAndType(u, tipo).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)); } catch (android.content.ActivityNotFoundException e) { abre = false; }
        return new JSONObject().put("donde", (foto ? "Imágenes" : "Descargas") + " › Jarvis").put("abierto", abre);
    }
    private Telefono() { }
}
