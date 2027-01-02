package co.zaiddia.jarvis;

import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.graphics.Bitmap;
import android.graphics.PixelFormat;
import android.hardware.display.DisplayManager;
import android.hardware.display.VirtualDisplay;
import android.media.Image;
import android.media.ImageReader;
import android.media.projection.MediaProjection;
import android.media.projection.MediaProjectionManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.util.Base64;
import android.util.DisplayMetrics;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/** Una sola foto de la pantalla, cuando se pide. Android pregunta cada vez, y la imagen no se guarda. */
public final class Captura extends Activity {
    private static volatile CompletableFuture<String> espera;

    /** Desde un hilo de trabajo. → la imagen como data:image/jpeg, o null si se canceló. */
    static String toma(Motor m) throws Exception {
        String ya = Asistente.captura();
        if (ya != null) return ya;
        CompletableFuture<String> f = new CompletableFuture<>();
        espera = f;
        m.runOnUiThread(() -> { Burbuja.cierraPanel(); Burbuja.esconde(true); m.startActivity(new Intent(m, Captura.class)); });
        try { return f.get(2, TimeUnit.MINUTES); }
        catch (java.util.concurrent.TimeoutException e) { return null; }
        catch (java.util.concurrent.ExecutionException e) { throw e.getCause() instanceof IOException x ? x : new IOException("No pude capturar la pantalla."); }
        finally { espera = null; m.runOnUiThread(() -> Burbuja.esconde(false)); }
    }
    private static void da(String v) { CompletableFuture<String> f = espera; if (f != null) f.complete(v); }
    private static void falla() { CompletableFuture<String> f = espera; if (f != null) f.completeExceptionally(new IOException("No pude capturar la pantalla.")); }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        if (b == null) startActivityForResult(getSystemService(MediaProjectionManager.class).createScreenCaptureIntent(), 1);
    }
    @Override protected void onActivityResult(int q, int r, Intent d) {
        super.onActivityResult(q, r, d);
        if (r != RESULT_OK || d == null) da(null);
        else {
            Motor m = Motor.actual();
            MainActivity a = m == null ? null : m.tarea();
            if (a != null) a.moveTaskToBack(true);               // que se vea lo que estabas mirando, no Jarvis
            startForegroundService(new Intent(this, Toma.class).putExtra("r", r).putExtra("d", d));
        }
        finish();
    }

    /** Android exige un servicio con aviso a la vista mientras se mira la pantalla: dura un segundo. */
    public static final class Toma extends Service {
        private MediaProjection pr;
        private VirtualDisplay vd;
        private ImageReader re;
        private boolean ya;

        @Override public IBinder onBind(Intent i) { return null; }
        @SuppressWarnings("deprecation")
        @Override public int onStartCommand(Intent i, int f, int n) {
            NotificationManager nm = getSystemService(NotificationManager.class);
            nm.createNotificationChannel(new NotificationChannel("captura", "Mirar la pantalla", NotificationManager.IMPORTANCE_LOW));
            Notification no = new Notification.Builder(this, "captura").setSmallIcon(R.drawable.aviso).setContentTitle("Jarvis está mirando la pantalla").setOngoing(true).build();
            if (Build.VERSION.SDK_INT >= 29) startForeground(7003, no, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION); else startForeground(7003, no);
            Intent d = i == null ? null : i.getParcelableExtra("d");
            if (d == null) { falla(); stopSelf(); return START_NOT_STICKY; }
            Handler h = new Handler(Looper.getMainLooper());
            h.postDelayed(() -> {
                try {
                    pr = getSystemService(MediaProjectionManager.class).getMediaProjection(i.getIntExtra("r", 0), d);
                    pr.registerCallback(new MediaProjection.Callback() { @Override public void onStop() { stopSelf(); } }, h);
                    DisplayMetrics t = new DisplayMetrics();
                    getSystemService(android.view.WindowManager.class).getDefaultDisplay().getRealMetrics(t);
                    re = ImageReader.newInstance(t.widthPixels, t.heightPixels, PixelFormat.RGBA_8888, 2);
                    vd = pr.createVirtualDisplay("jarvis", t.widthPixels, t.heightPixels, t.densityDpi, DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, re.getSurface(), null, h);
                    mira(h, 0);
                } catch (RuntimeException e) { falla(); stopSelf(); }
            }, 900);
            return START_NOT_STICKY;
        }
        private void mira(Handler h, int vez) {
            h.postDelayed(() -> {
                if (ya || re == null) return;
                try (Image g = re.acquireLatestImage()) {
                    if (g == null) { if (vez < 12) mira(h, vez + 1); else { falla(); stopSelf(); } return; }
                    ya = true;
                    Image.Plane p = g.getPlanes()[0];
                    int ancho = p.getRowStride() / p.getPixelStride();
                    Bitmap b = Bitmap.createBitmap(ancho, g.getHeight(), Bitmap.Config.ARGB_8888);
                    b.copyPixelsFromBuffer(p.getBuffer());
                    float k = Math.min(1f, 1600f / Math.max(g.getWidth(), g.getHeight()));
                    Bitmap c = Bitmap.createBitmap(b, 0, 0, g.getWidth(), g.getHeight());
                    Bitmap e = Bitmap.createScaledBitmap(c, Math.round(g.getWidth() * k), Math.round(g.getHeight() * k), true);
                    ByteArrayOutputStream o = new ByteArrayOutputStream();
                    e.compress(Bitmap.CompressFormat.JPEG, 85, o);
                    da("data:image/jpeg;base64," + Base64.encodeToString(o.toByteArray(), Base64.NO_WRAP));
                    stopSelf();
                } catch (RuntimeException e) { falla(); stopSelf(); }
            }, 250);
        }
        @Override public void onDestroy() {
            if (vd != null) vd.release();
            if (re != null) { re.close(); re = null; }
            if (pr != null) pr.stop();
            if (!ya) falla();
            super.onDestroy();
        }
    }
}
