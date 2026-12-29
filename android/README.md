# Jarvis para Android

App mixta: funciona sola en el celular y, con el PC encendido en la misma wifi, usa también las habilidades de Jarvis en Windows. Android 8 o más nuevo.

**Instalar:** en GitHub › Actions › «JARVIS (Android)», abra la última ejecución en verde y baje «Jarvis-Android». Descomprima, toque el APK y permita instalar desde esa fuente.

**Sola en el celular:** voz, alarmas, temporizadores, recordatorios, pendientes, plan del día, notas, gastos, llamadas y mensajes listos para enviar, abrir aplicaciones, linterna, volumen, música, clima, rutas, asistencia y notas de clase, leer o revisar una foto, explicar con imágenes y conversar con la IA (con su clave).

**Con el PC:** en Jarvis de Windows, Ajustes › Windows y celular, encienda el panel del celular y escanee el QR desde la pestaña PC. Lo que el celular no sepa hacer se lo pide al PC. Los cursos, la asistencia, las notas, los pendientes y el horario quedan iguales en los dos (Jarvis 12.126 o más nuevo). Apagar, borrar y pulsar botones de programas no se permiten desde el celular.

**Encontrar el celular (1.6):** en la pestaña PC encienda «Que el PC lo pueda hacer sonar». Desde Jarvis 12.154 en Windows diga «¿dónde está mi celular?» y suena como una alarma a todo volumen, aunque esté en silencio. Necesita internet en los dos; el aviso viaja cifrado por ntfy.sh (gratis, sin cuenta) y deja un aviso discreto fijo en el teléfono mientras está encendido. Algunas marcas cierran las aplicaciones en espera: deje la batería de Jarvis en «Sin restricciones».

**Seguridad:** datos y claves cifrados en el teléfono; cada clave solo viaja al servicio para el que se guardó; las llamadas y los mensajes siempre los confirma usted. Lo que la app y el PC se dicen por la wifi va cifrado con el código del QR, que nunca viaja por la red.

**Probar:** `node --test android/pruebas/*.test.js` (lógica), `JARVIS_CAPTURAS=carpeta pytest tests/test_android.py` (pantallas) y `python android/pruebas/telefono.py carpeta` (teléfono o emulador por adb).

**Firma:** la llave fija está en el secreto `ANDROID_FIRMA` del repositorio, nunca en el código. Sin ella no se pueden publicar versiones que se instalen encima de la anterior: guarde su copia. Para sacar una versión nueva, suba `versionCode` y `versionName` en `app/build.gradle`.
