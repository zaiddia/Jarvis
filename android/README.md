# Jarvis para Android

App mixta: funciona sola en el celular y, con el PC encendido en la misma wifi, usa también las habilidades de Jarvis en Windows. Android 8 o más nuevo.

**Instalar:** en GitHub › Actions › «JARVIS (Android)», abra la última ejecución en verde y baje «Jarvis-Android». Descomprima, toque el APK y permita instalar desde esa fuente.

**Sola en el celular:** voz, alarmas, temporizadores, recordatorios, pendientes, plan del día, notas, gastos, llamadas y mensajes listos para enviar, abrir aplicaciones, linterna, volumen, música, clima, rutas, asistencia y notas de clase, leer o revisar una foto, explicar con imágenes y conversar con la IA (con su clave).

**Con el PC:** en Jarvis de Windows, Ajustes › Windows y celular, encienda el panel del celular y escanee el QR desde la pestaña PC. Lo que el celular no sepa hacer se lo pide al PC. Apagar, borrar y pulsar botones de programas no se permiten desde el celular.

**Seguridad:** datos y claves cifrados en el teléfono; cada clave solo viaja al servicio para el que se guardó; las llamadas y los mensajes siempre los confirma usted. La conexión con el PC va por http dentro de la wifi: úsela solo en redes de confianza.

**Probar:** `node --test android/pruebas/*.test.js` (lógica), `JARVIS_CAPTURAS=carpeta pytest tests/test_android.py` (pantallas) y `python android/pruebas/telefono.py carpeta` (teléfono o emulador por adb).

**Firma:** la llave fija está en el secreto `ANDROID_FIRMA` del repositorio, nunca en el código. Sin ella no se pueden publicar versiones que se instalen encima de la anterior: guarde su copia. Para sacar una versión nueva, suba `versionCode` y `versionName` en `app/build.gradle`.
