package co.zaiddia.jarvis;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.MediaStore;

import java.io.IOException;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/** «Foto» en la burbuja: abre la cámara del teléfono y devuelve lo que se tomó, sin pasar por la pantalla de Jarvis. La foto no se queda en la galería. */
public final class Foto extends Activity {
    private static volatile CompletableFuture<Uri> espera;
    private Uri u;

    /** Desde un hilo de trabajo. → data:image/jpeg, o null si se canceló. */
    static String toma(Motor m) throws Exception {
        if (Build.VERSION.SDK_INT < 29) throw new IOException("En este Android abre Jarvis y toca la cámara.");
        CompletableFuture<Uri> f = new CompletableFuture<>();
        espera = f;
        m.runOnUiThread(() -> m.startActivity(new Intent(m, Foto.class)));
        Uri r = null;
        try {
            r = f.get(5, TimeUnit.MINUTES);
            return r == null ? null : Puente.achicar(m.getContentResolver(), r);
        } catch (java.util.concurrent.TimeoutException e) {
            return null;
        } catch (java.util.concurrent.ExecutionException e) {
            throw new IOException(e.getCause() == null ? "No pude abrir la cámara." : e.getCause().getMessage());
        } finally {
            espera = null;
            if (r != null) m.getContentResolver().delete(r, null, null);
        }
    }
    private void acaba(Uri r, String mal) {
        CompletableFuture<Uri> f = espera;
        if (r == null && u != null) getContentResolver().delete(u, null, null);
        if (f != null) { if (mal == null) f.complete(r); else f.completeExceptionally(new IOException(mal)); }
        finish();
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        if (b != null) { u = b.getParcelable("u"); return; }
        if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) abre(); else requestPermissions(new String[]{Manifest.permission.CAMERA}, 1);
    }
    @Override protected void onSaveInstanceState(Bundle b) { super.onSaveInstanceState(b); b.putParcelable("u", u); }
    private void abre() {
        ContentValues v = new ContentValues();
        v.put(MediaStore.Images.Media.DISPLAY_NAME, "jarvis_" + System.currentTimeMillis() + ".jpg");
        v.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
        u = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
        if (u == null) { acaba(null, "No hay espacio para la foto."); return; }
        try { startActivityForResult(new Intent(MediaStore.ACTION_IMAGE_CAPTURE).putExtra(MediaStore.EXTRA_OUTPUT, u).addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION), 2); }
        catch (ActivityNotFoundException e) { acaba(null, "No encontré una aplicación de cámara."); }
    }
    @Override public void onRequestPermissionsResult(int q, String[] p, int[] r) {
        super.onRequestPermissionsResult(q, p, r);
        if (r.length > 0 && r[0] == PackageManager.PERMISSION_GRANTED) abre(); else acaba(null, "Sin el permiso de la cámara no puedo tomar la foto.");
    }
    @Override protected void onActivityResult(int q, int r, Intent d) { super.onActivityResult(q, r, d); acaba(r == RESULT_OK ? u : null, null); }
}
