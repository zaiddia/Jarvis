package co.zaiddia.jarvis;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.AtomicFile;

import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.util.Arrays;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** Los datos y las claves, cifrados con una llave que vive en el chip seguro del teléfono (no sale de ahí). */
final class Caja {
    private static final String LLAVE = "jarvis";
    private final File dir;

    Caja(Context c) { dir = c.getFilesDir(); }

    private static SecretKey llave() throws Exception {
        KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);
        SecretKey k = (SecretKey) ks.getKey(LLAVE, null);
        if (k != null) return k;
        KeyGenerator g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        g.init(new KeyGenParameterSpec.Builder(LLAVE, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).setKeySize(256).build());
        return g.generateKey();
    }

    synchronized void escribir(String nombre, String texto) throws Exception {
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE, llave());
        byte[] iv = c.getIV(), ct = c.doFinal(texto.getBytes(StandardCharsets.UTF_8));
        AtomicFile f = new AtomicFile(new File(dir, nombre));
        FileOutputStream o = f.startWrite();
        try {
            o.write(iv.length);
            o.write(iv);
            o.write(ct);
            f.finishWrite(o);
        } catch (IOException e) {
            f.failWrite(o);
            throw e;
        }
    }

    /** null si no existe; lanza error si no se puede abrir (el archivo dañado se aparta, no se pisa). */
    synchronized String leer(String nombre) throws Exception {
        File file = new File(dir, nombre);
        AtomicFile f = new AtomicFile(file);
        byte[] b;
        try {
            b = f.readFully();
        } catch (java.io.FileNotFoundException e) {
            return null;
        }
        try {
            int n = b[0];
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.DECRYPT_MODE, llave(), new GCMParameterSpec(128, Arrays.copyOfRange(b, 1, 1 + n)));
            return new String(c.doFinal(b, 1 + n, b.length - 1 - n), StandardCharsets.UTF_8);
        } catch (Exception e) {
            File malo = new File(dir, nombre + "." + System.currentTimeMillis() + ".danado");
            if (!file.renameTo(malo)) throw new IOException("No pude apartar el archivo dañado");
            throw e;
        }
    }

    synchronized JSONObject secretos() {
        try {
            String s = leer("claves.bin");
            return s == null ? new JSONObject() : new JSONObject(s);
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    synchronized void secreto(String nombre, String valor, String host) throws Exception {
        JSONObject j = secretos();
        if (valor.isEmpty()) j.remove(nombre);
        else j.put(nombre, new JSONObject().put("v", valor).put("h", host));
        escribir("claves.bin", j.toString());
    }
}
