package co.zaiddia.jarvis;

import android.annotation.SuppressLint;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.media.MediaRecorder;
import android.os.Build;
import android.os.IBinder;

import java.io.File;
import java.io.IOException;

/** Graba una clase o una reunión aunque se apague la pantalla. Siempre con un aviso fijo a la vista, que también la termina. */
public final class Grabadora extends Service {
    private static final String CANAL = "grabacion", PARAR = "co.zaiddia.jarvis.PARAR";
    private static final int AVISO = 7001, TOPE_MS = 3 * 3600 * 1000;
    private static volatile MediaRecorder rec;
    static volatile String id = "";
    static volatile long desde;
    static volatile String fallo = "";

    static File carpeta(Context c) throws IOException {
        File d = new File(c.getFilesDir(), "grabaciones");
        if (!d.isDirectory() && !d.mkdirs()) throw new IOException("No hay espacio para grabar.");
        return d;
    }
    static File archivo(Context c, String id) throws IOException {
        if (!id.matches("[a-z0-9-]{4,40}")) throw new IOException("Esa grabación no existe.");
        return new File(carpeta(c), id + ".aac");
    }
    static boolean grabando() { return rec != null; }

    static void empezar(Context c, String nueva) throws Exception {
        if (rec != null) throw new IOException("Ya estoy grabando.");
        fallo = "";
        Intent i = new Intent(c, Grabadora.class).putExtra("id", nueva);
        c.startForegroundService(i);
        for (int k = 0; k < 50 && rec == null && fallo.isEmpty(); k++) Thread.sleep(100);
        if (rec == null) throw new IOException(fallo.isEmpty() ? "El celular no me dejó grabar." : fallo);
    }
    static void parar(Context c) throws InterruptedException {
        c.stopService(new Intent(c, Grabadora.class));
        for (int k = 0; k < 50 && rec != null; k++) Thread.sleep(100);
    }

    @Override public IBinder onBind(Intent i) { return null; }

    @SuppressLint("MissingPermission")                              // el permiso lo exige Puente antes de llamar aquí
    @SuppressWarnings("deprecation")
    @Override public int onStartCommand(Intent i, int f, int n) {
        if (i == null || PARAR.equals(i.getAction())) { stopSelf(); return START_NOT_STICKY; }
        if (rec != null) return START_NOT_STICKY;
        try {
            NotificationManager nm = getSystemService(NotificationManager.class);
            nm.createNotificationChannel(new NotificationChannel(CANAL, "Grabación", NotificationManager.IMPORTANCE_LOW));
            PendingIntent abre = PendingIntent.getActivity(this, 1, new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE);
            PendingIntent para = PendingIntent.getService(this, 2, new Intent(this, Grabadora.class).setAction(PARAR), PendingIntent.FLAG_IMMUTABLE);
            Notification no = new Notification.Builder(this, CANAL).setSmallIcon(R.drawable.aviso).setContentTitle("Jarvis está grabando").setContentText("Toca para abrir").setOngoing(true)
                    .setUsesChronometer(true).setWhen(System.currentTimeMillis()).setShowWhen(true).setContentIntent(abre).addAction(new Notification.Action.Builder(null, "Terminar", para).build()).build();
            if (Build.VERSION.SDK_INT >= 30) startForeground(AVISO, no, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE);
            else startForeground(AVISO, no);
            String q = i.getStringExtra("id");
            MediaRecorder r = Build.VERSION.SDK_INT >= 31 ? new MediaRecorder(this) : new MediaRecorder();
            r.setAudioSource(MediaRecorder.AudioSource.MIC);
            r.setOutputFormat(MediaRecorder.OutputFormat.AAC_ADTS);     // si se apaga el celular, lo grabado hasta ahí sirve
            r.setAudioEncoder(MediaRecorder.AudioEncoder.AAC);
            r.setAudioChannels(1);
            r.setAudioSamplingRate(16000);
            r.setAudioEncodingBitRate(32000);
            r.setMaxDuration(TOPE_MS);
            r.setOutputFile(archivo(this, String.valueOf(q)).getPath());
            r.setOnInfoListener((x, que, extra) -> stopSelf());
            r.setOnErrorListener((x, que, extra) -> stopSelf());
            r.prepare();
            r.start();
            id = q;
            desde = System.currentTimeMillis();
            rec = r;
        } catch (Exception e) {
            Oido.sigue("graba");
            fallo = "El celular no me dejó usar el micrófono. Si otra aplicación lo está usando, ciérrala.";
            stopSelf();
        }
        return START_NOT_STICKY;
    }

    @Override public void onDestroy() {
        MediaRecorder r = rec;
        if (r != null) {
            try { r.stop(); } catch (RuntimeException e) { /* paró sin alcanzar a grabar */ }
            r.release();
            rec = null;
            Oido.sigue("graba");
        }
        super.onDestroy();
    }
}
