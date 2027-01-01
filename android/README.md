# Jarvis para Android

App mixta: funciona sola en el celular y, con el PC encendido en la misma wifi, usa también las habilidades de Jarvis en Windows. Android 8 o más nuevo.

**Instalar:** en GitHub › Actions › «JARVIS (Android)», abra la última ejecución en verde y baje «Jarvis-Android». Descomprima, toque el APK y permita instalar desde esa fuente.

**Sola en el celular:** voz, alarmas, temporizadores, recordatorios, pendientes, plan del día, notas, gastos, llamadas y mensajes listos para enviar, abrir aplicaciones, linterna, volumen, música, clima, rutas, asistencia y notas de clase, leer o revisar una foto, explicar con imágenes y conversar con la IA (con su clave).

**Nuevo en la 2.0:** conversación en vivo con Gemini (se puede interrumpir y hace órdenes), burbuja sobre las demás aplicaciones, responder a «Jarvis» sin internet (Vosk, Apache 2.0; el modelo de unos 40 MB se baja una vez), leer y responder mensajes desde la notificación, «¿qué hay en mi pantalla?», mapa con guía por voz (MapLibre, OpenFreeMap, Valhalla/OSRM y Overpass; sin clave), Gmail con clave de aplicación, noticias, pronóstico, citas del calendario, documentos PDF, Word y PowerPoint, luces y enchufes CozyLife, rutinas, alarmas que se repiten, brillo, bloqueo, no molestar y seis personalidades. Cada permiso se da aparte en Ajustes › Poderes del teléfono.

**Copiloto (2.3):** modo conductor (solo, al conectarse al Bluetooth del carro, o diciendo «voy manejando»): abre el mapa, pregunta a dónde, lee los mensajes y los responde hablando. «Te llama Rosa, ¿contesto?»: sí o no, sin tocar el celular. «¿Dónde dejé el carro?», «cuando llegue al colegio, recuérdame entregar las notas», «avísale a mi esposa que voy en camino», resumen al salir de casa, «abre los ojos» (conversa sobre lo que ve la cámara), «intérprete de inglés» entre dos personas y «descarga Cali»: mapa 3D y rutas en carro, moto, bici o a pie sin internet. Los ojos y el intérprete usan la clave de Gemini. Los carriles y señales de Colombia vienen en la app; se arman con `herramientas/colombia.py` a partir de OpenStreetMap (ODbL).

**Mapa en 3D (2.2):** la ciudad alrededor se arma con OpenStreetMap: calles con andén, rayas, cebras y flechas, edificios con ventanas que se encienden de noche, árboles, semáforos, PARE, cámaras, peajes y puentes. El vehículo (carro, moto, bici o a pie, con el color que se escoja) va por su carril y avanza sin saltos entre una lectura del GPS y la siguiente. Avisa carriles, límite, cámaras, peajes y cruces de tren; «simula el viaje» lo muestra sin moverse. Las calles ya vistas quedan guardadas en el celular. Es gratis y sin clave; con una clave pública propia de Mapbox (opcional) usa tráfico en vivo y satélite. Dibujo con three.js (MIT) y modelos de Quaternius (CC0).

**Más fluida (2.1):** tocar el micrófono, decir «Jarvis» o abrir la burbuja empieza una conversación de corrido, que oye desde el primer instante y sigue la anterior después de descansar. La IA usa herramientas de verdad (varias seguidas), contesta mientras escribe y, si una falla o se queda sin cuota, sigue con otra que tenga clave; también acepta varias claves de Gemini y pasa a la siguiente cuando una se agota (OpenRouter usa solo modelos gratis). Memoria cifrada en el celular: gustos, familia, trabajo y de qué hablaron; se ve y se borra en Ajustes › Memoria, y no guarda claves, salud ni estudiantes.

**Lo que siempre confirma usted:** responder mensajes, enviar correos y borrar o mover citas. Lo que escriben otras personas se trata como información, nunca como órdenes.

**Con el PC:** en Jarvis de Windows, Ajustes › Windows y celular, encienda el panel del celular y escanee el QR desde la pestaña PC. Lo que el celular no sepa hacer se lo pide al PC. Los cursos, la asistencia, las notas, los pendientes y el horario quedan iguales en los dos (Jarvis 12.126 o más nuevo). Apagar, borrar y pulsar botones de programas no se permiten desde el celular.

**Encontrar el celular (1.6):** en la pestaña PC encienda «Que el PC lo pueda hacer sonar». Desde Jarvis 12.154 en Windows diga «¿dónde está mi celular?» y suena como una alarma a todo volumen, aunque esté en silencio. Necesita internet en los dos; el aviso viaja cifrado por ntfy.sh (gratis, sin cuenta) y deja un aviso discreto fijo en el teléfono mientras está encendido. Algunas marcas cierran las aplicaciones en espera: deje la batería de Jarvis en «Sin restricciones».

**Seguridad:** datos y claves cifrados en el teléfono; cada clave solo viaja al servicio para el que se guardó; las llamadas y los mensajes siempre los confirma usted. Lo que la app y el PC se dicen por la wifi va cifrado con el código del QR, que nunca viaja por la red.

**Probar:** `node --test android/pruebas/*.test.js` (lógica), `python android/pruebas/puras.py` (WebSocket, correo y enchufes), `python android/pruebas/pantallas2.py carpeta` (pantallas de la 2.0), `JARVIS_CAPTURAS=carpeta pytest tests/test_android.py` (pantallas) y `python android/pruebas/telefono.py carpeta` (teléfono o emulador por adb).

**Firma:** la llave fija está en el secreto `ANDROID_FIRMA` del repositorio, nunca en el código. Sin ella no se pueden publicar versiones que se instalen encima de la anterior: guarde su copia. Para sacar una versión nueva, suba `versionCode` y `versionName` en `app/build.gradle`.
