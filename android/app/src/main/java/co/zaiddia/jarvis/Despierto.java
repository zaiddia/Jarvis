package co.zaiddia.jarvis;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.os.BatteryManager;
import android.os.Build;
import android.os.IBinder;
import android.provider.Settings;

/** «Siempre despierto»: la burbuja, la espera de la palabra «Jarvis» y los avisos de batería. Siempre con un aviso fijo a la vista, que también lo apaga. */
public final class Despierto extends Service {
    static final String ABRE = "co.zaiddia.jarvis.ABRE", APAGA = "co.zaiddia.jarvis.APAGA", REPOSA = "co.zaiddia.jarvis.REPOSA";
    private static final String CANAL = "despierto";
    private static final int AVISO = 7002;
    private static volatile Despierto yo;
    private static volatile boolean conMic, conGps, viaje, enVivo, pantalla;
    static volatile boolean reposo;
    private BroadcastReceiver bateria;
    private int dicho = 101;
    private Boolean cargaba;

    static SharedPreferences sp(Context c) { return c.getSharedPreferences("despierto", Context.MODE_PRIVATE); }
    static boolean quiere(Context c, String q) { return sp(c).getBoolean(q, false); }
    /** Todo lo que puede mantenerlo despierto. */
    static final String[] COSAS = {"burbuja", "oido", "bateria", "conductor", "llamadas", "salida"};
    private static boolean algo(Context c) { if (viaje || enVivo || Copiloto.conduce) return true; for (String q : COSAS) if (quiere(c, q)) return true; return false; }
    static boolean vivo() { return yo != null; }
    static boolean oye() { return yo != null && quiere(yo, "oido") && conMic && !reposo; }

    /** Vuelve a mirar qué está encendido y arranca, cambia o para. Con la app a la vista puede tomar el micrófono; desde el arranque del teléfono, no. */
    static void revisa(Context c) {
        Intent i = new Intent(c, Despierto.class);
        if (!algo(c)) { c.stopService(i); return; }
        try { c.startForegroundService(i); } catch (RuntimeException e) { /* Android no lo deja desde aquí: arranca al abrir la app */ }
    }
    static void viaje(Context c, boolean on) { viaje = on; revisa(c); }
    static void enVivo(Context c, boolean on) { enVivo = on; revisa(c); }
    static void enPantalla(boolean on) {
        pantalla = on;
        if (on) Burbuja.vuelve();
        Despierto d = yo;
        if (d == null) return;
        if (on && ((!conMic && voz(d)) || (!conGps && Copiloto.conduce))) revisa(d);
        d.burbuja();
    }
    /** Lo que necesita el micrófono: la palabra «Jarvis», contestar hablando y «Hablar» en la burbuja (Android solo lo presta si se pidió con la app a la vista). */
    private static boolean voz(Context c) { return quiere(c, "burbuja") || quiere(c, "oido") || quiere(c, "llamadas") || Copiloto.conduce; }
    static void reposa(boolean on) { reposo = on; Despierto d = yo; if (d != null) d.aplica(); }

    @Override public IBinder onBind(Intent i) { return null; }

    private PendingIntent va(int n, Intent i, boolean act) {
        return act ? PendingIntent.getActivity(this, n, i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT) : PendingIntent.getService(this, n, i, PendingIntent.FLAG_IMMUTABLE);
    }
    private Notification aviso() {
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CANAL, "Siempre despierto", NotificationManager.IMPORTANCE_LOW));
        boolean oido = quiere(this, "oido");
        String t = enVivo ? "Conversación en vivo" : viaje ? "Guiando tu viaje" : Copiloto.conduce ? "Modo conductor" : oido && conMic && !reposo ? "Di «Jarvis» cuando me necesites" : oido && !conMic ? "Toca para que vuelva a oírte" : reposo ? "Descansando: no estoy oyendo" : "Jarvis está listo";
        Notification.Builder b = new Notification.Builder(this, CANAL).setSmallIcon(R.drawable.aviso).setContentTitle("Jarvis").setContentText(t).setOngoing(true).setShowWhen(false)
                .setContentIntent(va(1, new Intent(this, MainActivity.class), true));
        if (oido && conMic) b.addAction(new Notification.Action.Builder(null, reposo ? "Volver a oír" : "Descansar", va(2, new Intent(this, Despierto.class).setAction(REPOSA), false)).build());
        b.addAction(new Notification.Action.Builder(null, "Apagar", va(3, new Intent(this, Despierto.class).setAction(APAGA), false)).build());
        return b.build();
    }

    @Override public int onStartCommand(Intent i, int f, int n) {
        String ac = i == null ? null : i.getAction();
        if (APAGA.equals(ac)) {
            SharedPreferences.Editor ed = sp(this).edit();
            for (String q : COSAS) ed.putBoolean(q, false);
            ed.apply();
            viaje = Copiloto.conduce = false;
            if (enVivo) { enVivo = false; EnVivo.termina(""); }
            Motor m = Motor.actual();
            if (m != null) m.evento("despierto", "");
        }
        if (REPOSA.equals(ac)) reposo = !reposo;
        boolean mic = (voz(this) || enVivo) && checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
        boolean gps = (viaje || Copiloto.conduce) && checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
        boolean puede = mic && (pantalla || conMic);
        try {
            arranca(puede, gps);
            conMic = puede;
            conGps = gps;
        } catch (RuntimeException e) {                     // sin la app a la vista, Android no presta el micrófono
            conMic = conGps = false;
            try { arranca(false, false); } catch (RuntimeException x) { stopSelf(); return START_NOT_STICKY; }
        }
        yo = this;
        if (!algo(this)) { stopForeground(STOP_FOREGROUND_REMOVE); stopSelf(); return START_NOT_STICKY; }
        aplica();
        return START_STICKY;
    }
    private void arranca(boolean mic, boolean gps) {
        if (Build.VERSION.SDK_INT >= 34) startForeground(AVISO, aviso(), ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE | (mic ? ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE : 0) | (gps ? ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION : 0));
        else if (Build.VERSION.SDK_INT >= 30) startForeground(AVISO, aviso(), mic || gps ? (mic ? ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE : 0) | (gps ? ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION : 0) : ServiceInfo.FOREGROUND_SERVICE_TYPE_MANIFEST);
        else startForeground(AVISO, aviso());
    }

    private void aplica() {
        getSystemService(NotificationManager.class).notify(AVISO, aviso());
        burbuja();
        Copiloto.vigila(this, quiere(this, "conductor"));
        if (quiere(this, "oido") && conMic && !reposo && Oido.listo(this)) Oido.espera(this, this::llamaron); else if (!enVivo || !quiere(this, "oido")) Oido.para();
        if (quiere(this, "bateria") && bateria == null) {
            bateria = new BroadcastReceiver() { @Override public void onReceive(Context c, Intent i) { carga(i); } };
            registerReceiver(bateria, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        } else if (!quiere(this, "bateria") && bateria != null) { unregisterReceiver(bateria); bateria = null; }
    }
    private void burbuja() {
        Motor m = Motor.actual();
        if (m == null) m = Motor.de(this);
        m.carga();
        if (quiere(this, "burbuja") && Settings.canDrawOverlays(this) && !pantalla) Burbuja.poner(this); else Burbuja.quitar();
    }

    /** Alguien dijo «Jarvis». */
    private void llamaron() {
        Motor m = Motor.actual();
        if (m == null) { Oido.sigue("llamada"); return; }
        m.runOnUiThread(() -> { Burbuja.atento(this, true); m.evento("llamado", pantalla ? "1" : ""); });
        m.luego(() -> Oido.sigue("llamada"), 20000);       // por si nadie respondió, vuelve a esperar
    }

    /** Lo que toca decir de la batería (se prueba aparte). Cada aviso sale una vez por descarga. */
    static String frase(int nivel, boolean carga, int ya) {
        if (carga) return nivel >= 100 && ya != 100 ? "La batería está completa. Ya puedes desconectar el cargador." : "";
        for (int u : new int[]{5, 10, 20}) if (nivel <= u) return ya > u ? "Queda " + nivel + " por ciento de batería." + (u == 5 ? " Conéctalo ya." : u == 10 ? " Conéctalo pronto." : "") : "";
        return "";
    }
    private void carga(Intent i) {
        int n = i.getIntExtra(BatteryManager.EXTRA_LEVEL, 0) * 100 / Math.max(1, i.getIntExtra(BatteryManager.EXTRA_SCALE, 100)), s = i.getIntExtra(BatteryManager.EXTRA_STATUS, 0);
        boolean c = s == BatteryManager.BATTERY_STATUS_CHARGING || s == BatteryManager.BATTERY_STATUS_FULL;
        if (cargaba == null) { cargaba = c; if (!c) dicho = n <= 5 ? 5 : n <= 10 ? 10 : n <= 20 ? 20 : 101; else if (n >= 100) dicho = 100; return; }
        if (c != cargaba) { cargaba = c; dicho = 101; }
        String t = frase(n, c, dicho);
        if (t.isEmpty()) return;
        dicho = c ? 100 : n <= 5 ? 5 : n <= 10 ? 10 : 20;
        if (!Grabadora.grabando() && !EnVivo.activo()) Voz.decir(this, t);
    }

    @Override public void onTaskRemoved(Intent i) { /* sigue despierto aunque se quite de las recientes */ }
    @Override public void onDestroy() {
        yo = null;
        conMic = false;
        Oido.para();
        Burbuja.quitar();
        Copiloto.vigila(this, false);
        if (bateria != null) unregisterReceiver(bateria);
        Motor m = Motor.actual();
        if (m != null) m.siSobra();
        super.onDestroy();
    }
}
