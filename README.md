# Jarvis 7.8 — Asistente virtual para Windows

Un HUD pequeño, semitransparente y siempre visible en una esquina de la pantalla. Escucha tu voz (Vosk, sin internet), responde con IA local (Ollama) o compatible OpenAI, habla con voz neuronal (Edge-TTS) y **controla el PC**: abre y cierra aplicaciones, maneja ventanas, volumen, brillo, música, web, archivos y energía.

## Instalación

1. **Descomprime el ZIP** (clic derecho › *Extraer todo*). No ejecutes nada desde dentro del ZIP.
   **No lo pongas dentro de OneDrive** (Escritorio, Documentos o Imágenes suelen estarlo): OneDrive sincroniza los miles de archivos que se instalan y todo va muy lento. Si lo detecta, `instalar.bat` ofrece copiar Jarvis a `C:\Jarvis`.
2. Doble clic en **`instalar.bat`**. Él solo:
   - Busca un Python que funcione (prefiere 3.12; acepta 3.10 a 3.14). Si no hay ninguno, **instala Python 3.12 automáticamente** con winget.
   - Crea el entorno `.venv` (y lo rehace si quedó dañado de un intento anterior).
   - Instala los componentes **uno por uno**: si alguno falla, los demás siguen y al final te dice cuál.
   - Descarga el modelo de voz, crea los accesos directos **Jarvis** e intenta los extras opcionales (Piper, Whisper, Spotify).
3. Abre Jarvis desde el acceso directo del Escritorio (o con doble clic en `Jarvis.vbs`).
4. IA: en *Ajustes › IA* elige proveedor (Gemini, Claude, ChatGPT, DeepSeek, Kimi, Grok, Mistral, Groq u OpenRouter), pega tu clave y pulsa **Probar**. O instala **Ollama** (https://ollama.com) para IA local sin internet.

Todo lo que hace el instalador queda en **`instalar.log`** (en la misma carpeta). Si algo falla, ese archivo dice el motivo exacto.

> **Python 3.14:** PyAudio y pygame no tienen instalador para esa versión. Jarvis usa en su lugar **sounddevice** (micrófono) y **pygame-ce** (audio), que sí funcionan, así que no necesitas Visual C++ ni bajar de versión.

**No se abre ninguna consola.** Solo aparece el HUD en la esquina y un icono junto al reloj. Si algo falla, usa `depurar.bat`, que sí muestra la consola, o mira `%APPDATA%\Jarvis\jarvis.log`.

## El HUD

| Tamaño | Qué muestra |
|---|---|
| **Orbe** (92 px) | Solo el reactor, que cambia de color y pulsa según lo que hace Jarvis |
| **Compacto** | Reactor, estado, la última respuesta y una barra para escribir órdenes |
| **Expandido** | Además, la conversación completa y el registro técnico |

- **Mover:** arrastra el reactor o el título. Jarvis recuerda dónde lo dejaste.
- **Cambiar de tamaño:** doble clic en el reactor, o los botones ⤢ y ◎.
- **Ocultar:** botón —. Vuelve con **Ctrl+Alt+J** o desde el icono de la bandeja.
- **Hablar sin decir «Jarvis»:** **Ctrl+Alt+Espacio**.
- **Discreto:** fondo semitransparente regulable. Se atenúa solo cuando no lo usas y reaparece al pasar el ratón o al hablar. No ocupa sitio en la barra de tareas.
- **Icono de la bandeja:** clic derecho para mostrar u ocultar, cambiar de tamaño, pausar el micrófono, abrir Ajustes, ver el registro o salir.

## Control del PC

> **Seguridad:** las acciones destructivas (apagar, reiniciar, suspender, cerrar sesión, vaciar la papelera, forzar cierre, cerrar todo) solo se activan con la orden directa y exacta, y siempre piden confirmación. La IA nunca puede elegirlas por su cuenta aunque entienda mal una orden.

Por voz, empieza con «Jarvis» (por ejemplo, «Jarvis, abre Spotify»). Por escrito, no hace falta.

| Qué | Ejemplos |
|---|---|
| Abrir aplicaciones | «abre Spotify», «abre Word», «abre la calculadora», «abre WhatsApp». Encuentra cualquier programa del menú Inicio, también los de la Microsoft Store |
| Cerrar aplicaciones | «cierra esto» o «cierra esta ventana» (cierra la de primer plano con Alt+F4), «cierra Chrome», «cierra el explorador», «cierra Word a la fuerza» ⚠, «cierra todo» ⚠ |
| Traer al frente | «cambia a Excel», «ve a Spotify» |
| Ventanas | «minimiza todo», «maximiza esta ventana», «restaura», «cambia de ventana» |
| Carpetas y ajustes | «abre descargas», «abre documentos», «abre la configuración del wifi», «abre bluetooth» |
| Web | «abre youtube», «abre github.com», «busca recetas de arepas», «pon Despacito en YouTube» |
| Audio y música | «volumen al 30», «sube el volumen», «silencio», «pausa», «siguiente canción» |
| Pantalla | «brillo al 70» (portátiles), «toma una captura de pantalla» |
| Escribir por ti | «escribe: Hola, llego en diez minutos» (lo pega en la ventana activa), «teclea buenos días» |
| Archivos | «busca el archivo presupuesto», «abre el archivo informe final» |
| Sistema | «¿cómo está el PC?», «qué ventanas tengo abiertas», «bloquea el equipo» |
| Energía ⚠ | «apaga el equipo», «reinicia el PC», «suspende el equipo», «cierra sesión», «vacía la papelera», «cancela el apagado» |
| Presentaciones | «siguiente diapositiva», «diapositiva anterior», «inicia la presentación», «sal de la presentación», «pantalla en negro» |
| Proyector / videobeam | «activa el videobeam», «proyector en duplicar», «proyector en extender», «solo proyector» |
| Dictado | «inicia el dictado» y habla; «modo matemáticas» para fórmulas; «nueva línea»; «terminar dictado» |
| Matemáticas | «cuánto es el 15% de 240», «resuelve 2x+3=7», «deriva x cuadrado», «factoriza x cuadrado menos 4» |
| Temporizadores | «pon un temporizador de 15 minutos para el examen», «cuánto queda», «cancela el temporizador» |
| Modo sigilo | «modo sigilo» o «escóndete» oculta el panel (sigue escuchando); «mostrar panel» lo trae de vuelta |
| Talleres | «abre el taller de estadística» abre tu formulario HTML de la carpeta de Talleres |
| Otros | hora y fecha, recordatorios, documentos STEAM, numerología, reporte matutino, WhatsApp (escrito: `whatsapp +57300… mensaje`) |

⚠ = Jarvis pide confirmación antes de hacerlo. Responde «confirmar» o «cancelar». El apagado y el reinicio esperan un minuto, así que aún puedes decir «cancela el apagado».

**Órdenes libres con IA:** si una frase no coincide con ninguna orden directa, la IA la interpreta y elige la acción adecuada. Por ejemplo, «quiero escuchar algo de salsa» abre YouTube y «hay demasiada luz en la pantalla» baja el brillo. Si no es una acción, simplemente responde. Puedes desactivarlo en *Ajustes › Control del PC*.

**Atajos personalizados:** en *Ajustes › Control del PC* puedes añadir líneas como `mi proyecto = C:\Users\yo\Documents\Proyecto`. Después basta con decir «abre mi proyecto».

Por seguridad, Jarvis nunca ejecuta comandos arbitrarios: solo las acciones de la lista.

## Ajustes (botón de ajustes del HUD o icono de la bandeja)

General · **HUD** (tamaño inicial, posición, opacidad, atenuar en reposo, siempre visible, ocultar de la barra de tareas) · Voz · Escucha · IA · **Control del PC** · Rutinas · Acerca de.

Se guardan en `%APPDATA%\Jarvis\config.json` y se aplican al momento.

### Conectar la IA
- **Ollama:** `http://127.0.0.1:11434`. Pulsa *Probar y listar*.
- **LM Studio:** activa su servidor, elige *Compatible OpenAI* y usa `http://127.0.0.1:1234/v1`.

## Ejecutable

**Descargarlo ya hecho:** en cada versión, en GitHub › Releases, está **`Ejecutable-Windows-vX.Y.zip`**: descomprímelo
(por ejemplo en `C:\Jarvis`) y abre `jarvis.exe`. No necesitas instalar Python; ya trae el modelo de voz. Tus ajustes,
notas y memoria se guardan aparte (en `%APPDATA%\Jarvis`), así que puedes cambiar entre el .exe y la versión de Python
sin perder nada. Para pasar a una versión nueva del .exe, descarga el zip nuevo y reemplaza la carpeta.

**Hacerlo tú:** `compilar.bat` genera `dist\jarvis\jarvis.exe`, con icono y sin consola. Los accesos directos pasan a apuntar al ejecutable. Para arrancar con Windows, activa *Ajustes › General › Iniciar con Windows*.

## Modo sigilo (arrancar oculto)

Para que Jarvis trabaje sin ocupar la pantalla:

- Di «modo sigilo» (o «escóndete») y el panel desaparece, pero el micrófono sigue activo. Di «mostrar panel» o pulsa **Ctrl+Alt+J** para traerlo de vuelta.
- Para que arranque así **al encender el PC**: *Ajustes › HUD › Modo sigilo › Arrancar oculto*. Combínalo con *Ajustes › General › Iniciar con Windows*. Al iniciar no verás nada, pero Jarvis ya está escuchando.
- Como no se ve, déjalo **confirmar por voz al iniciar** (activado por defecto): dirá en voz alta que el núcleo se cargó.

## Tu propio icono

Pon un archivo `icono.ico` en la carpeta `recursos`. Jarvis lo usará en el icono de la bandeja, y `compilar.bat` lo pondrá como icono del `jarvis.exe` y de los accesos directos. Si no hay ninguno, usa el icono cian que genera solo.

## Talleres HTML del aula

1. Guarda tus formularios o actividades en HTML en la carpeta de talleres (por defecto `Documentos\Jarvis\Talleres`; puedes cambiarla en *Ajustes › Control del PC*).
2. Di «Jarvis, abre el taller de estadística» y se abre en el navegador.
3. Para **rellenarlo por voz**: haz clic en el primer campo y di «inicia el dictado». Dicta los valores y usa estos comandos para moverte y operar los controles:

| Dices | Hace |
|---|---|
| «siguiente campo» / «campo anterior» | Salta al siguiente control (Tab) o al anterior |
| «modo matemáticas» … «modo normal» | Dicta fórmulas («dos equis más tres igual siete» → `2x+3=7`) |
| «marca» / «desmarca» / «marca la casilla» | Activa o quita una casilla o botón de opción |
| «elige Grado once» / «selecciona azul» / «pon verde» | Escoge esa opción de una lista desplegable |
| «abre la lista» / «despliega» … «cierra la lista» | Abre o cierra un menú desplegable |
| «abajo» / «arriba» / «siguiente opción» / «opción anterior» | Mueve entre opciones de una lista o botones de opción |
| «derecha» / «izquierda» | Mueve un deslizador o control horizontal |
| «borra el campo» / «borrar» | Limpia el campo o borra lo último |
| «enviar» / «aceptar» | Envía el formulario (Enter) |
| «terminar dictado» | Sale del dictado |

## Modo dictado y aula

Para escribir con la voz en cualquier programa (Word, el navegador, un formulario…):

1. Abre el documento y deja el cursor donde quieras escribir.
2. Di «Jarvis, inicia el dictado». A partir de ahí, todo lo que digas se escribe, sin repetir «Jarvis».
3. Di «modo matemáticas» para dictar fórmulas: «dos equis más tres igual a siete» escribe `2x+3=7`. Vuelve con «modo normal».
4. «nueva línea» hace un salto de línea; «borrar» borra lo último.
5. Di «terminar dictado» para volver al modo normal.

Para dar clase con proyector: di «activa el videobeam» (lo duplica), controla las diapositivas con «siguiente diapositiva» / «diapositiva anterior», e «inicia la presentación» para ponerla a pantalla completa.

Jarvis también **recuerda la conversación entre sesiones** (en `memoria.json`). Di «nueva conversación» o usa el botón *Nueva* del HUD para empezar de cero.

## Llevar Jarvis en una USB

1. Copia en la carpeta `recursos` lo que quieras llevar, por ejemplo `sirena.mp3`.
2. Si usas una clave de API u otra configuración fija, copia `.env.ejemplo` como `.env` y rellénalo.
3. Ejecuta **`compilar_usb.bat`**. Al terminar, copia la carpeta `USB\Jarvis` completa a tu memoria.
4. En cualquier PC con Windows 10 u 11, abre `Jarvis\jarvis.exe`. No necesita instalar nada.

En la USB, Jarvis funciona en **modo portable**:
- Los ajustes, el registro, los documentos y las capturas se guardan en la propia memoria (`datos` y `Documentos Jarvis`).
- No modifica el inicio de Windows del equipo donde lo uses.
- Ya incluye el modelo de voz, la interfaz, tus recursos y el `.env`, sin pasos manuales.
- La IA necesita Ollama en ese equipo, o en otro de la red (`OLLAMA_HOST` en el `.env`), o un servicio compatible OpenAI.

## Archivo .env

Si existe un `.env` junto a `jarvis.py` o `jarvis.exe`, sus valores mandan sobre los Ajustes y nunca se escriben en `config.json`. Sirve para claves de API o para fijar la configuración de la USB. Mira `.env.ejemplo`.

## Sonido de alarma

Pon `sirena.mp3` en `recursos` (o elige otro archivo en *Ajustes › Rutinas*). Sonará antes de que Jarvis lea cada recordatorio, también con la voz desactivada.

## Calificar con el celular y copia de la app (v12.163)

- Con la app 2.5, **las hojas de respuesta se califican con la cámara del celular**, sin internet: la app recibe la clave de tus evaluaciones y devuelve lo que marcó cada estudiante. «Cierra la calificación» saca el análisis y el refuerzo como siempre, sin anotar dos veces la misma nota.
- **Copia del celular**: chats, memoria y ajustes de la app, cada día, al estar en la misma wifi. Queda cifrada con la protección de Windows (solo la abre tu usuario, en este equipo) y se guardan las 5 últimas. «¿Hay copias del celular?»

## El celular se conecta a la primera (v12.162)

- El QR lleva **todas las direcciones** del PC, y la app (2.4 o más nueva) prueba cada una, lo vuelve a buscar en la wifi si el módem le cambió la dirección y no se rinde a los tres segundos.
- *Ajustes › Windows y celular*: **¿Por qué no conecta?** revisa la red, el firewall y el módem; **Permitir en el firewall** lo arregla con el permiso de Windows, solo para los aparatos de tu misma red.
- **También por internet** (apagado de fábrica): da órdenes al PC sin estar en la misma wifi. Va cifrado de punta a punta por ntfy.sh, sin cuenta.

## Chats separados, mapa 3D, presentaciones animadas, personalidades, errores de Windows y varias cuentas (v12.161)

- **Chats**: cada tema en su conversación, con su propio hilo. «Nueva conversación» ya no borra la anterior. Botón *Chats* (Ctrl+H) para buscar, fijar, renombrar o borrar; Ctrl+N abre uno nuevo. En cada chat se puede apagar lo que Jarvis sabe de ti, y el *chat privado* no guarda nada. Todo queda en tu equipo.
- **Mapa 3D en el PC**: «abre el mapa 3D», «simula el viaje a Buga». Es el mapa de la app de Android: compara rutas, recorre el viaje por la ciudad en 3D y manda la ruta al celular. El PC no tiene GPS: escribe de dónde sales. Necesita internet.
- **Presentación animada**: «hazme una presentación animada sobre el ciclo del agua para 7A», o con un documento subido. A pantalla completa, en un solo archivo que abre sin internet: avanza con flechas, N muestra tus notas en otra ventana y P la guarda en PDF. Las cifras y citas que no estén en la fuente se quitan.
- **Personalidades**: Atenea, Orión, Nébula, Chispa y Fermín, cada una con su carácter, voz, color y nombre para llamarla. «Quiero hablar con Atenea», «vuelve a ser Jarvis». En clase el carácter se apaga casi del todo.
- **Errores de Windows**: lee el Visor de eventos cada seis horas, deja por fuera lo inofensivo y avisa de lo que importa, con qué hacer. «Revisa los errores de Windows», o en el Médico del PC. No cambia nada por su cuenta.
- **Varias cuentas de Google**: la del colegio y la personal a la vez. Correo y calendario salen juntos y cada respuesta se envía desde la cuenta que recibió el mensaje. *Ajustes › Cuentas y mensajes › Más cuentas de Google*.

## Explicar en la pizarra, intérprete simultáneo y «¿te lo recuerdo?» (v12.160)

- **«Explícame las fracciones en la pizarra»**: Jarvis dibuja paso a paso mientras habla. Se le puede preguntar en cualquier momento («tengo una pregunta: ¿por qué…?», o en la casilla de abajo): para, contesta sobre el mismo dibujo y sigue. Hay pausa, repetir y más despacio, y los estudiantes la ven en su celular con el QR. Las barras, los pasteles, las rectas y las gráficas se dibujan con cálculo, y antes de mostrarla se revisan las cuentas y que el dibujo coincida; aun así, dale una mirada antes de clase.
- **Intérprete simultáneo**: «sé mi intérprete al inglés» ahora traduce mientras hablas, con tu clave de Gemini, y conoce diez idiomas más. En las dos direcciones, usa audífonos o hablen por turnos. Si no hay cupo o internet, sigue el intérprete de siempre.
- **Entiende mejor lo que pides**: cuando una frase no calza con ninguna orden, el decisor de Gemini dice en un instante a cuál habilidad se parece. Las frases con nombres de tus estudiantes no se le mandan.
- **«¿Te lo recuerdo?»**: si cuentas «el viernes tengo que entregar el informe», sale una tarjeta para recordártelo. No guarda nada sin tu «sí» y no usa internet.

## Cristal translúcido, qué usar para cada trabajo y relevo de IA (v12.159)

- **Cristal de verdad**: detrás de cada ventana se ve tu fondo de escritorio, difuminado, y se queda quieto cuando la mueves. Las barras y los menús doblan la luz en el borde. «Pon el cristal más transparente», o Ajustes › Apariencia › Cristal. La imagen no sale del equipo, y en un PC lento los efectos bajan solos. Se ve tu fondo, no las otras ventanas abiertas.
- **Qué usar para ese trabajo**: mientras escribes, si una de tus IA o una herramienta de Jarvis lo hace mejor, sale una línea encima: «Para programar te conviene Claude · Usarla esta vez». Si la cierras tres veces, no vuelve a salir para eso. «No me sugieras qué usar» la apaga.
- **Relevo entre las IA**: si la tuya no empieza a contestar en unos segundos, Jarvis le pregunta también a otra y contesta la primera que llegue. Se apaga en Ajustes › Inteligencia artificial.
- **Salud de cada IA** en el botón de la IA: si está lista, cuánto tarda, o en cuánto vuelve si se quedó sin cupo.

## Botones numerados, permisos por programa e internet lento (v12.158)

- **«Numera los botones»** pone un número sobre cada botón de la ventana. «Clic en el 2», «doble clic en el 5» o «escribe hola en el 3» lo usan, sin gastar IA. Enviar, borrar o instalar sigue pidiendo tu «sí»; los pagos y las claves son tuyos. «Quita los números» los borra.
- **«¿Dónde está el botón de imprimir?»** lo encierra en un círculo rojo sobre tu propia pantalla. Para llevarte por todos los pasos está «guíame para…».
- **Permisos por programa**: «nunca mires mi WhatsApp» (no lo mira ni lo toca, y va tapado de negro en las capturas que ve la IA) o «pídeme permiso en cada clic en Excel». También en Ajustes › Inteligencia artificial.
- **Transcripciones más precisas** con Gemini Transcribe y tu clave: separa hasta 8 voces y conoce tus palabras («aprende la palabra Quilichao»). En el nivel gratis Google puede usar lo que se le manda: si se oyen estudiantes, di «transcríbelo solo en mi PC».
- **«¿Por qué está lento el internet?»** mide la señal, el router, internet y la velocidad, y dice dónde está el problema.

## Copiar y pegar, YouTube y respuestas completas (v12.157)
- **Clic derecho**: cortar, copiar, pegar y seleccionar todo en el chat, en Ajustes y en las demás ventanas. Sobre un mensaje, «Copiar todo el mensaje». Un texto de más de 1.000 letras entra al chat como archivo, completo. Jarvis solo lee el portapapeles cuando tocas «Pegar».
- **«Abre en YouTube…»** dicho de cualquier forma: «abre en YouTube música de vallenato», «busca en YouTube cómo hacer arepas», «abre otra cosa en YouTube» (y pregunta qué). Para que lea y compare los videos: «busca en YouTube cómo explican las fracciones».
- Se acabó «Expecting value: line 1 column 1»: si la IA contesta incompleto, se le pide de nuevo con más espacio y, si insiste, sigue otra. Si no se pueden comparar los videos, igual te da la lista para abrirlos.

## Seis habilidades nuevas (v12.156)
- **Automatizaciones que se revisan solas**: si callas seguido un aviso, si falla o si siempre dice lo mismo, Jarvis propone un cambio («que solo te avise si es urgente») y tú decides. Como mucho una propuesta al día. «Revisa mis automatizaciones», «eso no me sirve», «deja la automatización como estaba».
- **Investigar en YouTube**: «busca en YouTube cómo explican las fracciones con material concreto». Lee los subtítulos de varios videos, los compara y con «abre el mejor» te lleva al minuto. Si no puede leer los subtítulos, Gemini ve hasta dos videos con tu clave.
- **Convocatorias para docentes**: «busca convocatorias para mí», «vigila becas para docentes», «prepara los papeles de la convocatoria 1». La fecha de cierre solo se da por cierta si está escrita en la página. Jarvis no inscribe ni paga: eso lo haces tú.
- **Preguntar en el pódcast**: en la página del celular, el estudiante lo pausa, escribe su duda y Laura y Mateo le responden con su voz. Las preguntas se guardan sin nombre: «¿qué preguntaron en el pódcast?».
- **El mapa de lo que sé**: «muéstrame el mapa de lo que sabes». Cada dato con su origen y con qué se relaciona, para corregirlo o borrarlo. Solo se abre en el equipo.
- **«Shhh»**: mientras Jarvis habla, un «shhh» de medio segundo lo calla. Sin internet y sin guardar audio.
- Se apagan en *Ajustes*: «Callarlo con un shhh», «Que mis automatizaciones se revisen solas» y «Preguntas en el pódcast».

## La IA se escoge sola, de verdad (v12.155)
- **Con internet**, responde la IA que elegiste mientras tenga cupo. Si se llena, falla, la clave dejó de servir o va muy lenta, sigue otra de las que tengan clave, en la misma pregunta. La que se quedó sin cupo descansa cada vez más tiempo, para no preguntarle en vano.
- **Sin internet**, o si ninguna de la nube tiene cupo, responde una IA de tu equipo (la integrada o cualquiera de Ollama) y se escoge por trabajo: una rápida para conversar, la que mejor programa para código y páginas web, la más capaz que quepa en la memoria para lo largo. Si una no puede, prueba la siguiente.
- **Ollama**: se busca donde esté instalado (otro disco, el registro de Windows, el programa abierto), no pasa por el proxy del colegio, y si falta algo el mensaje dice qué: no está instalado, no arrancó, le falta el modelo o no cabe en la memoria.
- **Trabajos largos en tu equipo**: la respuesta llega por partes y con espacio suficiente. Antes se cortaba a los 3 minutos o a la mitad de la página.
- «Crea una página web de una panadería», «diséñame un sitio web para mi colegio», «haz un juego en html»: la hace y la abre. Si no dices de qué, pregunta.
- «Elige tú la IA», «no cambies más de IA», «¿qué IA usas para cada cosa?». También en el botón de IA del HUD y en *Ajustes › Inteligencia artificial*. Si escoges una IA de tu equipo a mano, se queda esa. Ojo: si tenías Ollama elegido y además claves de la nube, ahora con internet responde la de la nube; para que no, apaga «Que Jarvis escoja la IA».

## Siete habilidades nuevas y un Jarvis que aprende de ti (v12.154)
- **Enséñale con tus palabras**: «cuando te diga "me voy", apaga la música y bloquea el equipo». Si hace otra cosa, dile «no era eso, quería que abrieras Word»: lo hace y lo recuerda. «¿Qué no me entendiste?» abre una página con esas frases para que le digas qué era cada una.
- **Repaso de cada noche**: prueba la IA, tus claves, la voz, el micrófono, las cuentas y las órdenes que más usas. Arregla lo que puede y te cuenta por la mañana solo si algo quedó mal. «Haz tu repaso», «¿cómo amaneciste?».
- **Autocompletar en cualquier programa**: «activa el autocompletado». Te muestra cómo sigue la frase y Tab la acepta. Viene apagado. Google Docs no deja leer lo que se escribe, así que ahí no aparece.
- **Lo que viste**: «activa la memoria de pantalla» y después «¿dónde estaba la página de fracciones que abrí el martes?». Viene apagada; se guarda solo en el equipo, sin imágenes, y sin bancos, claves, correos ni chats.
- **Una sola bandeja**: «abre mi bandeja» junta correos, mensajes, Classroom, compromisos, pendientes, agenda y lo que está por aprobar, con lo urgente arriba y la respuesta en borrador. WhatsApp se lee de las notificaciones de Windows, solo si lo activas.
- **Automatizaciones que se ven**: «cuando llegue un correo de la coordinadora, guárdalo, resúmelo y avísame al celular». Jarvis la dibuja en bloques, tú la cambias, la pruebas y la activas. «Abre mis automatizaciones» muestra también las que ya tenías por voz.
- **¿Dónde está mi celular?**: la app 1.6 lo hace sonar a todo volumen aunque esté en silencio, si tiene internet y encendiste «Encontrar mi celular». El aviso va cifrado por ntfy.sh, gratis y sin cuenta.
- **Más listo con lo de todos los días, sin esperar a la IA**: «se me fueron 12 mil en el bus», «está muy duro, bájale», «en qué se me va la plata», «no me dejes olvidar que mañana…», «resume lo que copié», «abre lo último que descargué», «repite lo que dijiste».
- **Corregido**: las cuentas con «mil» y «millones» («el 19 % de 250 mil» daba 47,5 en vez de 47.500), «quita el modo oscuro» intentaba cerrar un programa, «busca en mis documentos…» se iba a internet, «muéstrame mis tareas» buscaba una ventana y las ventanas de incógnito con tilde no contaban como privadas.

## Antigravity ya entrega videos .mp4 (v12.153)
- Antigravity no puede generar archivos de video, pero sí programa animaciones. Ahora, con «crea con Antigravity un video sobre el ciclo del agua», él hace la animación y el guion, y Jarvis la filma en un navegador oculto y le pone su voz, música y subtítulos. Sale un `.mp4` de 1280×720 y se abre solo.
- «Conviértelo en video», «pasa la animación a mp4» o «filma la página que hizo Antigravity» sirven para las animaciones que ya estaban hechas.
- «Antigravity, ponle más color» cambia la animación y saca la versión siguiente del video.
- La página se filma aislada, sin internet y sin ver otras carpetas. Usa el Edge o el Chrome del equipo.

## «Muéstramelo» y órdenes dichas de cualquier manera (v12.152)
- **Enseñar lo último que se hizo**: «muéstramelo», «quiero ver el video que hizo Antigravity», «ábrelo», «a ver el video», «muéstrame el documental de Bolívar», «¿dónde quedó?». Vale para videos, imágenes, páginas, documentos y audios; nunca abre un programa.
- **Antigravity**: los videos que hace se recogen y se abren solos al terminar. Si los pides mientras trabaja, te dice cómo va y los abre apenas acaben.
- **La misma orden de otras maneras**: «¿me puedes…?», «quiero que me…», «hágame…», «hazme el favor de…», «muestra me lo», «mostrame…» se entienden como la orden directa, sin gastar IA.
- **Corregido**: una frase que la IA traducía a una orden no llegaba a las funciones agregadas desde la 12.78 (películas, documentales, Antigravity, archivos…). Ahora sí.

## Todas las ventanas con el estilo «Cristal» (v12.151)
- **Vidrio con luces de color** en todas las ventanas (Ajustes, Aula, documentos, Mi día, aplicaciones, salud, celular…), no solo en el HUD. Los ocho temas de color ahora cambian también el cristal.
- **Ajustes**: cada sección tiene su color, el fondo cambia de luz al pasar de una a otra, el índice de grupos acompaña al bajar y las tarjetas del resumen llevan icono. Una luz sigue al ratón sobre las láminas.
- **Menú del HUD**: un color por opción.
- La graficadora, los mapas, los subtítulos y lo que se imprime no cambian: necesitan fondo blanco o contraste.
- Al actualizar se activa una sola vez. Para volver: «pon el estilo clásico» o Ajustes › Apariencia › Estilo.

## Píldora más fina y sin borde (v12.151)
- El HUD escondido mide ahora **10 × 72** píxeles (antes 22 × 104) y no tiene borde: solo la línea de luz y el punto. Los avisos pendientes la ponen ámbar. Se abre igual, llevando el ratón al borde de la pantalla.

## Si la IA no contesta, responde otra (v12.150)
- Si la IA de internet no empieza a contestar en **10 segundos**, Jarvis pregunta a tu IA de respaldo (o a otro modelo de la misma cuenta). Antes podía esperar hasta 3 minutos. Las siguientes preguntas van directo a la que sí responde durante un rato.
- Si no hay otra IA lista, vuelve a preguntarle a la tuya con más paciencia. Las que piensan a fondo y los trabajos largos no se cortan.
- «¿Por qué estás tardando tanto?» dice cuánto tardó, con qué IA, y si alguna se quedó sin contestar. Ahora también sirve si solo has escrito.

## Ajustes ordenados, claves de IA y servicio de video (v12.149)
- **Claves de IA**: todas las claves en una sección, separadas en gratis, de pago y sin censura. Cada una dice si está guardada o falta, y tiene «Probar», «Borrar» y «Conseguir la clave».
- **Imágenes y video**: escoges con qué servicio se hace «haz la película» cuando no nombras ninguno (Flow, Agnes, Meta AI, Qwen, Grok o Gemini), la calidad de siempre de Grok y Gemini, el tope de gasto del mes y el enlace de tu proyecto de Flow.
- **Secciones nuevas**: «Casa y clima» y «Conectores». El orbe, los avisos y las habilidades quedaron en su propio grupo, y las secciones largas empiezan con un índice.
- **Corregido**: a ratos la ventana de Ajustes abría en blanco, y guardar en ese momento podía borrar ajustes. Ahora carga siempre y no deja guardar antes de cargar.

## Películas gratis: Agnes, Meta AI y Qwen Chat (v12.148)

- **«Haz la película gratis»** o «con Agnes». Jarvis genera todas las escenas con Agnes AI (720p, de 4 a 12 segundos) y arma la película solo. La clave es gratis y sin tarjeta: platform.agnes-ai.com, y se pega en *Ajustes › IA*, proveedor Agnes. También «hazme un video de 5 segundos con Agnes de un colibrí».
- **Letra pequeña de Agnes.** Es gratis por una promoción sin fecha de cierre anunciada. Atiende un video por minuto y su cola se llena: Jarvis espera hasta 20 minutos por escena. Lo que envías puede usarse para entrenar su IA, por eso Jarvis quita los nombres completos de tus listas y pregunta antes. Los personajes se guían solo por su descripción. Las películas verticales salen en 3:4, con bordes.
- **«Lleva la película a Meta AI»** (o «a Vibes») y **«lleva la película a Qwen».** Esas páginas no tienen conexión gratis para programas, así que van como Flow: Jarvis copia cada escena, tú la generas y la descargas, y él recoge los clips y arma la película. Meta no publica su límite diario; Qwen alcanzaba para un video al día.

## Videos y películas con Grok (v12.147)

- **«Haz la película con Grok»**, «crea un cortometraje sobre el ciclo del agua para quinto con Grok», «hazme un video de 6 segundos con Grok de un colibrí», «repite la escena 3 con Grok». Funciona igual que con Gemini: dice el precio, espera tu «sí» y arma la película solo.
- **Precios de xAI en diciembre de 2026, por segundo.** Normal (Grok Imagine Video 1.5 Lite, 720p): 0,03 dólares. «En calidad baja» (480p): 0,02. «En calidad alta» (el 1.5 completo, 720p): 0,14, y mantiene mejor los personajes, porque cada escena recibe un cuadro de una anterior; el Lite solo lee su descripción.
- **La clave.** Se crea en console.x.ai, necesita saldo y se pega en *Ajustes › IA*, proveedor Grok. El tope mensual es uno solo para Gemini y Grok.
- Grok cambió la dirección de su servicio a `api.grok.com`; Jarvis ya usa la nueva, también para conversar.

## Aplicaciones con Lovable (v12.146)

- **«Crea en Lovable una aplicación para practicar fracciones».** Jarvis convierte la idea en una instrucción completa (pantallas, reglas, ejemplos y aspecto) y abre Lovable con el texto ya escrito. Tú la revisas y pulsas enviar con tu cuenta; ahí empieza a construir y gasta créditos. No necesita clave.
- **Sin datos de estudiantes.** Quita los nombres completos que estén en tus listas y siempre pide datos inventados, sin inicio de sesión ni base de datos si no los pediste. Un nombre de pila suelto no lo reconoce: lee la instrucción antes de enviarla. No subas a esas aplicaciones notas, fotos ni documentos de menores.
- «Repite la instrucción de Lovable» la vuelve a abrir. Una copia queda en Documentos › Jarvis › Lovable. Para una página de clase sencilla sigue siendo mejor «hazme una página sobre…»: es gratis y funciona sin internet.

## Cortometrajes automáticos con la API de Gemini (v12.145)

- **«Crea un cortometraje sobre el ciclo del agua para quinto con Gemini».** Jarvis escribe el guion, genera cada escena con tu clave de Gemini (modelo Omni Flash) y arma la película con narración, subtítulos y música. No tienes que pegar ni descargar nada.
- **Es de pago y siempre pregunta.** La API de video de Google no tiene nivel gratis y tu clave necesita facturación activa. Antes de generar dice cuánto cuesta como máximo y espera tu «sí». Hay un tope de 5 dólares al mes: «pon el tope de video en 10 dólares», «¿cuánto llevo gastado en videos?». El cálculo va redondeado hacia arriba; la factura exacta está en Google.
- **Más barato:** «haz la película con Gemini en 360p». **Una escena:** «repite la escena 3 con Gemini». **Un clip suelto:** «hazme un video con Gemini de un colibrí en la selva».
- Para que los personajes no cambien, cada escena recibe un cuadro de una anterior. Si algo falla, «sigue la película con Gemini» hace solo las que faltan. Gratis, con tus créditos: Google Flow, aquí abajo.

## Cortometrajes con Google Flow (v12.144)

- **Conecta tu proyecto.** Pega el enlace de tu proyecto de Flow en el chat («usa este proyecto de Flow: https://flow.google.com/project/…»). Se guarda solo en tu equipo.
- **«Crea un cortometraje sobre el ciclo del agua para quinto con Flow».** Jarvis escribe el guion y las fichas de los personajes, abre Flow y te deja copiada la primera escena. Tú la pegas, la generas y la descargas; él recoge el clip, copia la siguiente y al final arma la película con narración, subtítulos y música. «Cortometraje vertical» la hace en 9:16.
- **Sobre la marcha.** «Repite la escena 3», «salta esta escena», «ese clip es de la escena 4», «copia los personajes», «¿cómo va la película en Flow?», «para Flow». Si se acaban los créditos, otro día di «sigue la película en Flow».
- **Tu cuenta la manejas tú.** Flow no tiene conexión oficial para programas y Google bloquea cuentas por uso automático, así que Jarvis no pulsa nada en la página. Mientras espera, toma por escena cualquier video nuevo que caiga en Descargas.
- **Créditos.** Sin suscripción, Flow daba 50 al día en diciembre de 2026; hay que ser mayor de 18 años. «¿Cuántos créditos cuesta la película?» hace la cuenta.

## Copiloto, tutoriales, doblaje, páginas y pódcast con ambiente (v12.143)

- **Copiloto en vivo.** En la conversación en vivo di «toma el control» y apruébalo. Jarvis mueve el ratón y escribe mientras le hablas («baja un poco», «no, el otro botón»). Se detiene si mueves el ratón, dura 15 minutos y se apaga con «suelta el control». Enviar, borrar o instalar vuelve a pedir permiso; los pagos y las claves los haces tú.
- **Tutoriales que se editan solos.** «Graba un tutorial de cómo subir notas» graba la pantalla principal y tu voz. Al decir «termina el tutorial» quita las pausas, se acerca a cada clic, pone subtítulos y lo guarda en Tutoriales. Sale todo lo que se vea en la pantalla.
- **Videos en español.** Sube un video con el clip y di «dobla el video al español»: transcribe, traduce y narra con la voz de Jarvis en los tiempos del original, que se oye bajito detrás. Hasta 45 minutos.
- **Página interactiva de la clase.** «Hazme una página sobre las fracciones para 6A» (o «con este documento») crea un solo archivo con explicación, tarjetas, simulador con gráfica, parejas y quiz. Abre sin internet y se comparte por QR, WhatsApp o Classroom. Revisa las respuestas antes de compartirla.
- **Pódcast con ambiente.** «Haz un pódcast con ambiente sobre la Expedición Botánica para 8B»: una narradora, personajes con voces distintas, el sonido del lugar, efectos y música en estéreo. Avisa que es una dramatización.
- **Mi PC en el celular.** Di «activa mi PC en el celular» frente al computador. En la app 1.5, en PC, toca «Ver mi PC» y escribe tu PIN: ves la pantalla y la manejas, en la misma wifi y por el canal cifrado. Las ventanas de claves o banco no se muestran.

## Escenas de IA en los documentales (v12.142)

- **Solo donde falta foto.** Si una toma se queda sin una buena foto real, Jarvis le pide la escena a Antigravity (hasta 3 por video) y, si no puede, a su propio generador.
- **Siempre marcadas.** Llevan el letrero «Recreación con IA» toda la toma y salen así en los créditos. Se pide que no muestren el rostro de personas reales.
- **Tú decides.** «Haz un documental con imágenes de IA sobre los arrieros de Antioquia» usa más (hasta 6); «solo fotos reales» no usa ninguna. «Genera con Antigravity la imagen de la toma 3» cambia una.

## Imágenes con Antigravity (v12.141)

- **Pídelas como te salga.** «Pídele a Antigravity que cree una imagen realista de un cóndor», «solicítale a Antigravity…», «dile que me haga…», «crea con Antigravity una foto de…». También lo entiende si el micrófono escribe «antigraviti» o «pídele a antigravedad».
- **La imagen llega.** Antigravity la guarda en una carpeta interna; Jarvis la trae a la del trabajo y la abre, sin darle permiso de ejecutar comandos. «Ponle más luz» la cambia.
- **Cupo.** Las imágenes gastan el cupo de tu cuenta de Google. Si no entrega ninguna, Jarvis lo dice y ofrece hacerla con su propio generador.

## Documentales con fotos reales (v12.140)

El oficio viene de [Documentary Collage Motion Studio](https://github.com/99phx/documentary-collage-motion), de Paul Dantas (licencia MIT); el código es propio. El recorte de fotos usa U²-Net pequeño (Apache 2.0) y funciona sin internet.

- **«Hazme un documental de un minuto sobre la Expedición Botánica para 8B».** Lee el artículo de Wikipedia, escribe el guion, busca fotos y películas de licencia libre en Wikimedia Commons, las recorta y arma el video con papel, tinta, polaroids, mapas, sonidos y la voz de Jarvis. De 30 segundos a 3 minutos.
- **Opciones.** «Para proyectar» lo hace horizontal; si no dices nada sale vertical, para el celular. Estilos: pergamino, archivo, plano y periódico. «Sin música», «sin subtítulos».
- **Con tus fotos.** Ponlas en Documentos › Jarvis › Documentales › Mis fotos con un nombre que diga qué muestran, y pide «un documental con mis fotos sobre la salida al río». La IA recibe los nombres, no las fotos.
- **Cambios sin empezar de cero.** «Muéstrame las tomas del documental», «cambia la foto de la toma 3 por una de…», «quita la toma 4», «en la toma 5 di que…», «pasa el documental a horizontal», «cambia el documental a estilo periódico».
- **Datos y fotos.** Las cifras de tres dígitos o más se comparan con el artículo y te dice cuáles no encontró. Si tienes una IA con visión, mira las fotos antes de usarlas. Los autores salen al final del video y en «Créditos.txt». Míralo antes de proyectarlo: la IA puede equivocarse en lo que no son cifras.

## Gestos, un candado que te reconoce y ventanas por su nombre (v12.139)

Ideas de [Mark LVIII](https://github.com/FatihMakes/Mark-LVIII) de FatihMakes (CC BY-NC 4.0). Aquí no hay código de ese proyecto. Los modelos de visión son los oficiales del [OpenCV Model Zoo](https://github.com/opencv/opencv_zoo) (MIT y Apache 2.0) y funcionan sin internet.

- **«Activa los gestos».** Para dar clase lejos del teclado. Mano abierta hacia tu izquierda: siguiente diapositiva; hacia tu derecha: la anterior; quieta: Jarvis se calla o pausa lo que suena. Muestra la mano y ciérrala: pantalla en negro. Dos dedos: te escucha. Pulgar arriba o abajo: volumen. Cuenta la mano más cercana. Se apagan solos a las tres horas.
- **«Aprende mi cara».** Pide tu PIN y te mira unos segundos. Después, «desbloquea Jarvis» te mira antes de pedir el PIN, y con «bloquéate cuando no me veas» lo privado se cierra tras 60 segundos sin verte y se abre cuando vuelves. Lo que cierras tú o el proyector no lo abre tu cara sola.
- **Qué guarda.** Solo números que describen tu cara, en tu PC. Las imágenes no se guardan ni salen, y las caras de otras personas se comparan y se olvidan. Una foto tuya podría engañarlo: la llave de verdad es el PIN. «Borra mi cara» lo elimina.
- **Ventanas por su nombre.** «Pon Word a la izquierda y Chrome a la derecha», «minimiza Spotify», «pasa Excel al otro monitor», «cierra todo menos Word» (muestra la lista y espera tu «sí»). Comprueba cómo quedó la ventana antes de decir que lo hizo.
- **Volumen de un solo programa.** «Baja el volumen de Spotify a 20», «silencia Chrome». Tiene que estar sonando.
- **Fondo de pantalla de lo que quieras.** «Pon de fondo unas montañas nevadas»: una foto de licencia libre de Wikimedia Commons.

## Trabaja por su cuenta y aprende de cada encargo (v12.138)

- **Trabajar entre conversaciones.** «Trabaja por tu cuenta»: mientras no usas el equipo, Jarvis mira tu calendario, compromisos, pendientes, correos sin responder, planeación y alertas, y deja adelantadas a lo sumo dos cosas por ronda: los puntos para una reunión, el borrador de una respuesta, una lista o una averiguación. Si nada lo merece, no te dice nada.
- **Con límites.** Viene apagado y pregunta una sola vez si lo enciendes. Solo lee: nunca envía, borra, paga ni anota notas por su cuenta. No toca lo que hable de plata, claves o salud. Gasta hasta 6 consultas al día de tu IA, y ninguna si no hay nada nuevo. A esa IA van los datos que necesite, incluidos nombres de estudiantes y el texto de los correos. A internet no sale ningún nombre de estudiante.
- **Lo revisas tú.** «¿Qué me adelantaste?», «cambia el adelanto: más corto», «pasa el adelanto a Word», «envía el adelanto» (te pide confirmar), «descarta el adelanto», «¿por qué me adelantaste eso?».
- **Aprende y se encarga.** Lo que descartas varias veces deja de adelantarlo. «Encárgate siempre de las reuniones con padres», «no me adelantes correos», «¿de qué te encargas?».
- **El superagente aprende de cada encargo.** Cuando uno de varios pasos sale bien, guarda cómo lo hizo, lo que falló y lo que corregiste a mitad de camino. El siguiente parecido empieza con ese camino. Lo que guarda no lleva enlaces, ni lo que decían las páginas, ni nombres de estudiantes, y nunca da permisos: enviar o borrar se pregunta igual que antes. Aprender gasta una consulta más por encargo.
- **«¿Qué caminos aprendiste?»**, «muéstrame el camino 2», «cambia el camino 2: primero busca en mis archivos», «repite el camino 2 para 8B», «deshaz el camino 2», «olvida el camino 2», «no aprendas de los encargos». Uno que falla dos veces seguidas deja de usarse.

## Guía sobre tu pantalla, encerrar y preguntar, mapas, moléculas y más (v12.137)

Ideas tomadas de [Roamies](https://github.com/KenKaiii/Roamies) (AGPL-3.0) y [ULTRON](https://github.com/ProjectJarvisTech/ULTRON-main) (CC BY-NC 4.0). Aquí no hay código de ninguno: está escrito de nuevo para Jarvis.

- **«Guíame para insertar una tabla en Word».** Jarvis marca en tu pantalla el siguiente botón con un recuadro rojo, espera tu clic y sigue con el otro. Los clics y lo que se escribe son tuyos. Di «no lo veo», «siguiente», «repite» o «para la guía». A tu IA le llegan los nombres de los botones de esa ventana; si el programa no los describe, una captura. No funciona en ventanas de contraseñas, bancos o pagos.
- **«Déjame encerrar algo» o Ctrl+Alt+A.** Encierra o subraya con el ratón cualquier parte de la pantalla, suelta y pregunta. Si no preguntas, te dice qué es.
- **Concentración que sí cuida.** Si en «modo concentración 25 minutos» te quedas en algo de tu lista de distracciones, te da un toque (máximo uno cada tres minutos) y al final te dice cuántas veces pasó. «Permite YouTube por ahora» lo deja pasar. Solo mira el título de la ventana y no lo guarda.
- **«Posponlo 10 minutos», «recuérdamelo mañana».** Vale para el último aviso que sonó en la última media hora.
- **«Avísame cuando haya novedades sobre el concurso docente».** Mira las noticias una vez al día, con el computador encendido, y solo avisa si salió algo nuevo. Hasta 8 temas.
- **Mapas para la clase, sin internet.** «Muéstrame en el mapa Perú, Chile y Bolivia», «mapa de Colombia con Nariño y Cauca», «mapa mudo de Suramérica». El botón «Practicar» pregunta dónde queda cada lugar y deja repetir solo las que fallaste. Contornos de Natural Earth (dominio público), simplificados.
- **Moléculas en 3D con su forma real.** «Muéstrame la molécula de la cafeína». Las diez más comunes vienen con Jarvis; las demás se piden a PubChem con internet.
- **Video y audio.** Sube el archivo con el clip y di «recorta el video del 1:20 al 3:05», «sácale el audio al video», «comprime el video» o «saca una foto del video en el minuto 2». Sale un archivo nuevo en Medios y el original no se toca.
- **«Busca vuelos de Cali a Cartagena el 15 de enero».** Abre Google Vuelos con la búsqueda hecha. Jarvis no compra.

## Superagente de largo aliento y calificar con tu criterio (v12.136)

- **El superagente guarda su avance.** Después de cada paso queda guardado en tu PC (cifrado si tus datos lo están). Si se apaga el equipo o lo paras, «sigue el superagente» retoma donde iba; «olvida ese encargo» lo borra. Un envío o una orden que se cortó a la mitad no se repite: te lo dice para que lo compruebes.
- **Espera en vez de rendirse.** Si se cae el internet, el servicio de la IA o se acaba el cupo, espera hasta 6 horas y sigue solo (con el PC y Jarvis encendidos). Hasta 60 pasos o 2 horas de trabajo; la espera no cuenta. Más pasos son más consultas a tu IA.
- **Cambios a mitad de camino.** «Superagente, mejor que sea para 9A» entra en el siguiente paso, y también corrige lo que ya había hecho.
- **«Aprende a calificar como yo».** Le muestras de 3 a 5 trabajos y le dices tu nota y por qué. Jarvis no te adelanta la suya, así la coincidencia que te muestra es real. Después, cada vez que corriges una nota («yo le pondría 3,5 porque…») aprende. Es por asignatura y no guarda fotos ni el nombre del estudiante. «¿Qué tanto coincides conmigo?» lo mide.
- **Notas con evidencia.** Cada nota cita lo que el estudiante escribió. Si la IA no está segura o la nota queda entre perder y pasar, revisa otra vez por su cuenta; si las dos no coinciden, decides tú y no se propone ninguna.
- **«Califica los trabajos de la carpeta Fracciones de 7A».** Un trabajo por archivo (foto o PDF con el nombre del estudiante, hasta 45). Deja una tabla en Excel con las dudosas primero. Ninguna nota se anota sin tu «sí». Las fotos van a la IA de visión que tengas configurada, igual que al revisar un trabajo suelto.

## Correcciones de Antigravity y respuestas honestas (v12.135)

- **Entiende más formas de pedir un cambio.** «Agrega dos restas al último trabajo de Antigravity», «incluye tres ejercicios más» o «en Antigravity cambia el título» van al mismo trabajo. Justo después de un trabajo no hace falta nombrarlo, aunque no hayas dicho «conéctate».
- **«Abre el último trabajo de Antigravity»** abre la página que hizo. «Abre Antigravity» sigue abriendo la aplicación.
- **Nada de «¡hecho!» sin hacerlo.** Si ninguna función reconoció la orden y la IA de conversación dice que ya cambió un archivo o la agenda, Jarvis lo detecta y te dice que no lo hizo.
- **Fórmulas completas.** Las fracciones llegaban cortadas («rac{3}{4}») cuando la IA escribía mal una barra.

## Conexión permanente con Antigravity (v12.134)

- **«Conéctate con Antigravity».** Los trabajos van por una sola sesión abierta: después de uno puedes decir «ahora ponle sonido» o «cambia el título» sin nombrarlo. Queda puesta aunque reinicies; «desconéctate de Antigravity» la quita. Tras 20 minutos sin uso se cierra y vuelve sola al siguiente pedido.
- **Se reconecta sola.** Si la sesión se cae a mitad de un pedido, Jarvis la abre otra vez y sigue; si tampoco sirve, hace el trabajo como en la 12.133. Si Google pide entrar de nuevo, te avisa: ese paso solo lo haces tú.
- **«Deja que Antigravity use a Jarvis».** Desde Antigravity: «pídele a Jarvis que me recuerde esto mañana». Jarvis se agrega a los conectores de Antigravity (`~/.gemini/config/mcp_config.json`, con copia de lo que había). Mismas reglas que el celular: no aprueba permisos ni borra. Lo que Jarvis conteste llega a Google; si trae nombres de tus estudiantes, no lo comparte. «No dejes que Antigravity te use» lo quita.
- **Arreglado:** «Dejar que otras IA usen Jarvis» no servía con el ejecutable de Windows y mandaba mal las tildes. Si ya lo habías puesto en Claude Desktop, copia de nuevo la configuración desde Ajustes.

## Encargarle trabajos a Google Antigravity (v12.133)

«Crea un juego de fracciones con Antigravity»: Jarvis le pasa el trabajo al Antigravity de Google que tengas instalado y te avisa al terminar. Sirve para páginas, juegos y programas de varios archivos. «Antigravity, ponle más colores» sigue el último trabajo; «superagente: … con Antigravity» lo combina con lo demás.

- **Para activarlo (una vez).** En PowerShell: `winget install Google.AntigravityCLI`. En una ventana nueva escribe `agy` y entra con tu cuenta de Google. Jarvis no ve tu clave ni toca tu sesión. «¿Está listo Antigravity?» lo comprueba.
- **Qué puede tocar.** Cada trabajo va en una carpeta nueva (Documentos › Jarvis › Antigravity) y en el modo que solo aprueba editar archivos. Ejecutar comandos o leer otras carpetas queda negado, salvo que tú lo hayas permitido en los ajustes de Antigravity. Si está configurado para hacer todo sin preguntar, Jarvis no lo usa.
- **Qué va a Google.** Lo que le pides. Si lleva archivos o nombres de tus estudiantes, Jarvis te pregunta antes.
- **Cupo.** Gasta el de tu cuenta («¿cuánto me queda de Antigravity?»). No reemplaza a la IA de Jarvis: los términos de Google permiten encargarle trabajos, pero no usarlo como motor de otro asistente. Para eso está la clave de Gemini.

## Superagente, programas para tus archivos y formas de trabajo (v12.132)

- **Superagente.** «Busca tres talleres de fracciones, arma uno con lo mejor y guárdalo en Word»: un solo encargo de principio a fin. Hace el plan, busca y lee, crea los documentos, abre lo que quedó para revisarlo y arregla lo que falte antes de decir que terminó. Se ve en el HUD y se para con «para el superagente». Lo que envía, borra o no pediste con esas palabras espera tu «sí». Hasta 25 pasos o 15 minutos. Usa más consultas que una orden normal, y con una IA pequeña en tu PC los encargos largos salen peor.
- **Programas para tus archivos.** «Une todos los Excel de la carpeta Notas», «saca las páginas 3 a 8 de cada PDF»: la IA escribe un programa corto y Jarvis lo corre sobre copias, sin internet ni acceso a otras carpetas. Para escribirlo, la IA ve los nombres de los archivos y los títulos de las columnas, no los datos. Tus originales no cambian. En un encargo del superagente, lo que el programa responde y los archivos que lea sí llegan a la IA.
- **Buscar dentro de tus archivos.** «¿En qué documento hablé de la salida al museo?» busca en el texto completo de las carpetas que autorices. El índice queda en tu PC, sin cifrar (es el mismo texto de tus documentos), y no usa la IA. «Borra el índice» lo olvida todo.
- **Tus formas de trabajo.** «Así no, mis talleres llevan primero el objetivo»: además de las lecciones generales, Jarvis guarda una receta por clase de trabajo y la usa siempre que hace uno. Te muestra qué cambia antes de guardarlo; «vuelve a la forma anterior de los talleres» lo deshace.
- **Trámites de Windows más livianos.** De una ventana con muchos botones, a la IA van solo los que importan (los demás los pide si los necesita), y puede ordenar hasta cuatro acciones por consulta. Cada una pasa por las mismas reglas y permisos.

## Subtítulos en vivo, quiz de tu clase y Descargas en orden (v12.131)

- **Subtítulos en vivo.** «Pon subtítulos en vivo»: lo que dices sale en grande en el proyector y, con un QR, en el celular de cada estudiante (con el panel del celular encendido y la misma wifi). Letra grande o pequeña, fondo negro o blanco. Se transcribe en tu PC: la voz no sale a internet. Si tienes Parakeet, corrige cada frase unos segundos después.
- **Quiz de lo que explicaste.** «Haz un quiz de esta clase» saca las preguntas de tu explicación; «resume la clase» sirve para quien faltó. También funcionan con una clase grabada desde el celular. El texto se borra dos horas después de terminar, a menos que digas «guarda el texto de la clase».
- **Ordenar Descargas o el Escritorio.** «Ordena mis descargas» propone carpetas por curso, materia y tipo, muestra la lista y mueve solo con tu «sí». No borra nada: las copias exactas van a «Repetidos». «Devuelve los archivos» lo deja como estaba.

## Jarvis ya no se queda sordo en silencio (v12.130)

- **«Solo tu voz» más tolerante.** Con otro micrófono, eco o la voz ronca podía no reconocer a su dueño y callarse sin explicar por qué. Ahora, al aprender tu voz, aprende también cómo suena con eco y con bulla; se va acostumbrando a tu voz de cada día, y si no te reconoce lo dice en el HUD con dos botones: «Era yo» y «Hacerle caso a todos».
- **«¿Por qué no me escuchas?»** (también escrito). Revisa el micrófono, el dictado, el filtro de voz y lo demás que puede dejarlo sordo, arregla lo que pueda y dice qué falta.
- **«Aprende mi voz» a medias ya no se traga las órdenes,** y un toque sin querer en Ctrl+Alt+D se cierra solo a los 12 segundos de silencio.
- Si el micrófono queda totalmente mudo un minuto, Jarvis lo vuelve a abrir.

## Solo tu voz, respuestas listas, dictado con una tecla y más (v12.129)

Ideas tomadas de otros asistentes abiertos (OpenUltron, jarvis-assistant, JARVIS de ankitjha67, Jev, isair/jarvis, Hermes Agent y MyAgents), escritas de nuevo para Jarvis.

- **Solo tu voz.** «Aprende mi voz» (cinco frases) y desde ahí no obedece a otra persona: ni a un estudiante ni al televisor. Funciona sin internet y guarda números cifrados, no grabaciones. Cualquiera puede callarlo y escribir siempre funciona. «Hazle caso a todos» lo quita. No es una cerradura: una grabación de tu voz podría engañarlo.
- **¿Cómo le respondo?** Selecciona o copia el mensaje y pregúntalo: dice qué quiere la persona, qué tan delicado es y propone tres respuestas. «Usa la 2» la deja escrita, sin enviarla. Si el mensaje tiene señales de peligro para alguien, lo dice de una vez, sin depender de la IA.
- **Dictar en cualquier programa.** Mantén Ctrl+Alt+D, habla y suelta: queda escrito donde está el cursor. Con un toque corto sigue abierto hasta el siguiente. Con tu diccionario: «cuando dicte zeti escribe Zeti».
- **Comparar dos documentos.** Súbelos y di «compara estos dos documentos»: un Word con lo quitado en rojo y lo nuevo en verde, y una ★ donde cambian números o fechas. También hojas de Excel. Sin IA.
- **Trámites aprendidos.** Los trámites de Windows que salen bien se guardan: «repite el trámite de las notas» hace los mismos pasos sin gastar IA, con los mismos permisos.
- **Hábitos.** «Nuevo hábito: caminar 30 minutos de lunes a viernes», «ya caminé», «¿cómo van mis hábitos?».

La voz se reconoce con la red de [Resemblyzer](https://github.com/resemble-ai/Resemblyzer) (Apache 2.0); la licencia está en `recursos/vozid_LICENCIA.txt`.

## Reuniones con acta, trámites en Windows, historietas y varias tareas a la vez (v12.128)

- **Varias tareas mientras conversas.** «Encárgate de preparar un quiz para 8B, buscar un video de células y decirme el dólar»: hace hasta tres a la vez (y dos más en espera) y avisa con cada una. En el HUD se ve cómo va cada tarea. «Cambia la tarea 1: que sea para 9A», «cancela la tarea 2», «¿cómo van las tareas?».
- **Reuniones de Meet, Zoom o Teams.** «Graba la reunión» graba el sonido del PC y tu micrófono; «termina la grabación» saca el acta con acuerdos y tareas. No empieza hasta que confirmas que avisaste a los presentes, y el aviso «Grabando» queda siempre a la vista. El audio se borra al tener el acta. «Graba la reunión solo en mi PC» transcribe con Whisper, sin enviar nada a internet.
- **Grabar desde el celular (app Android 1.3).** «Graba la clase» o Hoy › Grabaciones. Graba con la pantalla apagada y tu PC la pasa a texto; el acta vuelve al celular.
- **Historietas para clase.** «Haz una historieta de 6 viñetas sobre fracciones para 7A», en PDF para imprimir. Los textos los pone Jarvis encima del dibujo, y se corrigen hablando: «cambia el texto de la viñeta 3: …». También en blanco, para que la dibujen los estudiantes.
- **Trámites completos en Windows.** «Abre el Excel de notas, copia la columna final y pégala en la planilla». Muestra el plan y pide permiso para ese trámite; lo que envía, borra o cambia datos que ya estaban vuelve a preguntar. En Excel pone cada nota en la fila de su nombre, no le muestra a la IA los nombres ni las notas, y no guarda: revisas y guardas tú.

## Más rápido al contestar (v12.127)

- **Órdenes fijas al instante.** «Sube el volumen», «qué hora es» o «siguiente canción» ya no esperan una segunda transcripción por internet: se hacen con lo que el equipo entendió. Las órdenes con nombres o números sí se siguen revisando.
- **Empieza a hablar antes.** En las respuestas largas, la primera frase suena apenas está lista, mientras se genera el resto.
- **Sin pausa después de un rato callado.** La salida de sonido se alista cuando le hablas y no justo al contestar.
- **Para ver cuánto tarda:** «¿cuánto te demoras en responder?».

## Voz nueva, Gemini Helium, celular sincronizado y avisos que aprenden (v12.126)

- **Voz en vivo con Gemini Live 1.** Es la que Google recomienda ahora. Con clave gratis alcanza para unas 20 peticiones al día; después Jarvis sigue solo con Gemini 4 y, si falla, con la 3.8. «Vuelve a la voz en vivo estable» deja solo la 3.8.
- **Gemini Helium para lo pesado.** Documentos, planes, guías y fotos de trabajos los hace Helium, que piensa más; la conversación sigue con su IA rápida. Tiene nivel gratuito. Si su clave es de pago, cuesta más que Flash Lite: se apaga en Ajustes › Inteligencia artificial.
- **Celular y PC iguales.** Con la app de Android 1.2, los cursos, la asistencia, las notas, los pendientes y el horario se igualan por la wifi. Si algo cambió en los dos lados, vale lo del PC y se lo cuenta. Antes de un borrado grande, pregunta. Borrar un curso en el celular no lo borra del PC.
- **Conexión cifrada.** Lo que la app 1.2 y el PC se dicen va cifrado con el código del QR, que nunca viaja por la red.
- **Avisos que aprenden.** Si suele callar un aviso que Jarvis da por su cuenta (pausas, lluvia, saludo…), lo deja para el resumen de las 12:30 y las 17:30. Enséñele en la campana con «Me sirve» o «No me sirve», o diga «avísame siempre de la lluvia», «no me avises de las pausas», «dame el resumen de avisos». Nunca toca alarmas, medicamentos, pagos ni lo que usted pidió.

## Qué modelo está respondiendo, siempre a la vista (v12.125)

- **El nombre del modelo en el HUD.** Muestra el que respondió de verdad («Gemini 3.5 Flash Lite»), en el tamaño compacto y en el expandido. Cambia al momento si contestó un respaldo, la IA de tu equipo o la voz en vivo.
- **Con colores.** Naranja: respondió otra en lugar de la elegida. Morado: la IA de tu equipo. Rojo: sin IA. Pase el mouse para ver el detalle; con un clic escoge otra.
- **Por voz.** «¿Qué modelo estás usando?».
- **Explicar con imágenes** abre primero el artículo que se llama igual que el tema; antes, a veces abría otro parecido y sin fotos.
- **Estilo Stark:** el botón del menú ya no se monta sobre los demás.

## Manos, plan del día y ojos en sus archivos (v12.124)

Seis habilidades inspiradas en [ITACHI](https://github.com/techgptoffical/ITACHI) (licencia MIT), escritas de nuevo para Jarvis.

- **Pulsa botones en los programas de Windows.** «Pulsa Guardar en Word», «escribe Séptimo en el campo Curso», «¿qué botones hay?». Usa la descripción que Windows da de cada botón, no coordenadas. Si hay dos iguales, pregunta; si nada cambió después de pulsar, lo dice. Enviar, eliminar, publicar o instalar esperan su «sí». No paga, no escribe contraseñas, no toca programas protegidos y no obedece desde el celular. Algunos programas no describen sus botones: ahí no funciona.
- **Plan del día.** «Planea mi día» acomoda sus pendientes en los ratos libres entre clases y citas. «¿Me alcanza el tiempo?», «¿qué pasa si aplazo calificar 7A?», «calificar 7A me toma 40 minutos». Con «empiezo a calificar 7A» y «terminé» aprende cuánto le toma de verdad. La jornada se cambia en Ajustes › Rutinas y alarmas o con «mi jornada es de 6 a 3 pm».
- **Parada de emergencia.** Ctrl+Alt+Fin o «parada de emergencia»: se calla, suelta el navegador, detiene proyectos, rechaza lo que esperaba permiso y no hace nada más hasta que diga «reanuda».
- **Encuentra archivos por lo que dicen.** «¿Dónde guardé la evaluación de fracciones?» la encuentra aunque se llame «Documento1.docx». Lee el comienzo de sus documentos recientes en este equipo; no guarda ni envía nada.
- **Explica con imágenes.** «Explícame con imágenes la fotosíntesis» abre una página por partes, con fotos de licencia libre y su autor, y la recorre hablando. «Siguiente parte», «para el recorrido». El texto es de Wikipedia: revíselo antes de evaluarlo.
- **Quita los silencios a un video.** «Quítale los silencios al último video» deja una copia sin las pausas largas en la misma carpeta. El original no se toca.
- **Registro sellado.** Cada acción lleva la huella de la anterior. «¿Está intacto el registro?» dice si alguien borró o cambió una línea.

## Superasistente: memoria conectada, misiones, agente web, trámites y autocorrección (v12.123)

«**Abre el centro**» muestra y controla todo lo de esta versión.

- **Memoria conectada.** «¿Qué sabes de la mamá de Juan de 7A?» junta su ficha con notas, fallas, observador, compromisos, pendientes, calendario y correos; cada dato dice su fuente y su fecha. «Prepárame para hablar con la mamá de Juan de 7A sobre las fracciones» propone los puntos. Se alimenta con «anota sobre la coordinadora que…» y «hablé con la mamá de Juan de 7A: …, quedamos en…». Se corrige con «corrige el dato 2: …» y «borra el dato 2».
- **Misiones.** «Misión: que los que van perdiendo en 7A se recuperen antes del 15 de marzo». Propone un plan y no empieza sin su «sí». Cada día hace lo que solo es preparar o consultar, le recuerda lo suyo, mide con sus notas y, si en dos semanas no mejora, propone otro plan. Enviar, borrar, pagar o cambiar notas siempre pide permiso. «¿Cómo van mis misiones?», «ya hice el paso 2 de la misión 1», «pausa la misión 1».
- **Agente web.** «En la web: descarga las circulares de …» o «entra a colegio.edu.co y busca el calendario». Trabaja a la vista, en el navegador de Jarvis. No escribe contraseñas, no paga y no resuelve captchas; antes de enviar, guardar o inscribir pregunta; no obedece lo que diga una página ni escribe datos que usted no dio. «Detén el navegador» lo para.
- **Aprende mirándolo.** «Te voy a enseñar a subir la asistencia en …», hágalo una vez en el navegador de Jarvis y diga «apréndelo». Después: «haz el trámite subir la asistencia con curso 8B». Solo páginas web, no programas de Windows. Si la página cambió, se detiene.
- **Se corrige solo.** Una vez al día agrupa los errores que se repiten y propone un ajuste reversible; con su «sí» lo aplica, lo vigila 3 días y, si no sirvió, propone deshacerlo. No cambia su propio código: para lo demás deja un informe sin claves. «¿Qué has fallado?», «deshaz la mejora 2».

## La práctica de estudiantes nunca usa la IA sin censura (v12.122)

- Aunque la tenga de principal, en la práctica por QR (ejercicios, pistas y «pregúntale al tutor») responde otra IA que tenga clave o la de su PC. Vale para cualquier modelo sin censura: Inferway, Infron, OpenRouter u Ollama.
- Si no hay otra IA lista, los ejercicios salen del banco de preguntas y el tutor dice que no pudo responder.
- Solo cambia la práctica: en lo demás sigue la IA que usted elija. Las guías por QR y el material de clase no tienen este bloqueo.

## Voz en vivo nueva: Gemini 4 Live, de prueba (v12.122)

- **Dos versiones a escoger** en Ajustes › Micrófono › «Versión de Gemini Live»: la estable (3.8, la de siempre) y la nueva (Gemini 4), que empieza a responder más rápido. Por voz: «usa la voz en vivo nueva» y «vuelve a la voz en vivo estable».
- **Gratis** con una clave de Gemini sin facturación. En ese nivel Google puede usar lo que se dice para mejorar sus productos: no mencione datos de estudiantes.
- **Respaldo:** si la nueva no conecta o se queda sin cuota, Jarvis usa la estable y vuelve a probar la nueva a los 15 minutos.
- **«Comparar con mi voz»:** usted lee 10 frases una vez y el mismo audio va a las dos versiones. Muestra aciertos, rapidez y silencios, y recomienda una. Las órdenes no se ejecutan y la grabación no se guarda en el equipo.
- **No se cuelga a mitad de una tarea:** si Gemini 4 dice «déjame revisar» y sigue trabajando, Jarvis lo espera.

## Qwen4 35B sin censura, gratis con Inferway (v12.121)

- **Nuevo proveedor Inferway**, con el mismo modelo `qwen/qwen4-35b-a3b-uncensored`. En Ajustes › Inteligencia artificial elija «Inferway (Qwen4 35B sin censura, gratis cada día)», pegue la clave (inferway.ai/console/keys) y pulse «Probar».
- **Gratis hasta 1,5 millones de tokens al día** (se renueva a las 7 p. m. de Colombia). Si le pone saldo a la cuenta, cobra por uso.
- **«Cambia a la IA sin censura»** usa Inferway si tiene su clave; si no, Infron.
- Mismas reglas de la 12.120: nunca entra solo y no es para estudiantes.

## Qwen4 35B sin censura, solo si usted lo elige (v12.120)

- **Nuevo proveedor Infron**, con el modelo `qwen/qwen4-35b-a3b-uncensored`. En Ajustes › Inteligencia artificial elija «Infron (Qwen4 35B sin censura)», pegue la clave (infron.ai/dashboard/apiKeys) y pulse «Probar». Después: «cambia a la IA sin censura».
- **Cuesta:** pago por uso, muy barato. La variante `qwen/qwen4-35b-a3b-uncensored:free` no cobra por uso, pero Infron pide 5 dólares de saldo y da 1.000 peticiones al día.
- **Nunca entra solo:** no está en los respaldos automáticos ni en el consejo de IA, y Jarvis no cambia a otro modelo de Infron.
- **Cuidado:** es un modelo al que le quitaron casi todos los rechazos. No lo use con estudiantes y revise lo que escriba.
- **No va en la IA integrada:** el archivo recomendado pesa unos 37 GB y no cabe en un portátil de 16 GB. Esto cambia lo dicho en la 12.119, donde los modelos sin censura se habían dejado por fuera.

## Lo útil de Locally Uncensored, a la manera de Jarvis (v12.119)

Se revisó Locally Uncensored v3.1.8 (estudio de IA local: chat, imágenes, video y agentes). Su licencia es AGPL-3.0, así que no se copió código: se tomaron ideas y se hicieron a la manera de Jarvis.

- **Encuentra los motores de IA que ya tiene:** «¿qué motores de IA tengo?» mira en este mismo equipo si están abiertos Ollama, LM Studio, Jan, KoboldCpp, llama.cpp, LocalAI, vLLM, GPT4All o la «Local API» de Locally Uncensored, y dice qué modelos tiene cada uno. «Usa LM Studio» (o el que sea) lo deja como la IA de Jarvis. En Ajustes, sección de la IA: «Buscar motores» y el botón «Usar». Si un motor pide clave, se pone en Ajustes, nunca por chat.
- **Fotos HEIC del iPhone:** se pueden arrastrar o adjuntar al chat; Jarvis las convierte a JPG para leerlas.
- **No se integró:** los modelos «sin censura» (a los que les quitan los límites de seguridad), el control del ratón y el teclado, ni la generación local de imágenes y video (pide una tarjeta gráfica de 6 a 8 GB o más). Lo demás que trae (comparar modelos, voz local, agentes con permiso, acceso desde el celular con QR) Jarvis ya lo tenía.

## Las búsquedas ya no dependen de un solo buscador (v12.118)

- **Lo que pasaba:** todas las búsquedas de Jarvis (investigar, «busca en internet», precios, comparar) usaban solo DuckDuckGo. A veces DuckDuckGo responde a los programas con una página de «¿eres un robot?» y sin resultados, y Jarvis decía «No encontré fuentes en internet sobre…».
- **Ahora:** si DuckDuckGo no da resultados, Jarvis prueba Bing y, para temas de saber (historia, ciencia, geografía…), suma Wikipedia en español. Recuerda cuál buscador funcionó y empieza por ese; uno que falló descansa 10 minutos.
- **Sin ninguna fuente:** si de verdad no hay buscador que responda, la investigación no se queda en «no encontré»: le dice lo que sabe la IA del tema, avisando claramente que no está verificado contra fuentes.
- **«Investiga … y me avisas»:** va directo a la investigación (que ya trabaja aparte, prepara el informe y le avisa al terminar), en vez de pasar por el «lo hago aparte» de la 12.117.

## Lo nuevo de los asistentes de 2026, en Jarvis (v12.117)

1. **Tarjetas visuales** (como la voz nueva de ChatGPT): además de decir la respuesta, Jarvis deja una tarjeta en el HUD.
   - **Clima:** el ícono, la temperatura, máxima y mínima, lluvia, humedad y las próximas 6 horas (o la mañana, la tarde y la noche de mañana).
   - **Dólar:** la TRM de hoy, cuánto subió o bajó frente al día anterior, la tendencia de los últimos días y el euro.
   - **Fútbol (nuevo):** «¿cómo quedó el América?», «¿cuándo juega Millonarios?», «resultado del partido de Colombia». Marcador con escudos, en vivo, final o próximo partido (liga colombiana, Copa, Libertadores, Sudamericana, eliminatorias, selección y las grandes ligas de Europa y América).
   - **Rutas (nuevo):** «¿cómo llego a Buga?», «¿a cuánto queda Popayán?», «ruta al aeropuerto». Entre ciudades dice la distancia y el tiempo en carro; la tarjeta tiene el botón «Abrir la ruta en el mapa».
2. **«… y me avisas»:** «investiga la historia del Pacífico y me avisas», «en segundo plano, resume las noticias». Lo hace aparte, usted le puede seguir pidiendo cosas, y al terminar se lo dice, deja un aviso en la campana y el orbe destella. Además, cualquier trabajo largo (más de 20 segundos) hace destellar el orbe al terminar.
3. **Cuánto piensa:** ya existía («piénsalo bien: …», «rápido: …»); ahora también al final de la frase: «¿conviene arrendar o comprar? piénsalo bien», «¿qué es la fotosíntesis? en una frase».
4. **Estilos:** ya existían (modo breve, amable, divertido, formal y la personalidad relajada).
5. **Actuar sobre la pantalla:** «agenda la fecha que está en mi pantalla» (la anota en la agenda, con aviso) y «guarda en notas lo que tengo en pantalla». Solo mira la pantalla cuando usted lo pide, y nunca ventanas de bancos, pagos o contraseñas.
6. **La casa con frases naturales** (Home Assistant): «hace calor» (enciende el ventilador o el aire), «tengo frío» (los apaga), «voy a dormir» (apaga luces y televisor y pone seguro), «está muy oscuro», «ya llegué», «me voy de la casa», «vamos a ver una película». Si tiene una escena con ese nombre en Home Assistant (por ejemplo «Buenas noches»), usa la escena.

## El orbe con habilidades (v12.116)

El orbe transparente (12.114) ahora le cuenta cosas de un vistazo, sin texto:

1. **Avisos en órbita:** un punto ámbar girando alrededor por cada aviso sin leer (hasta 8).
2. **Temporizador:** un anillo que se vacía mientras corre; se pone ámbar al final y rojo en los últimos segundos.
3. **Micrófono:** gris y tenue si está en pausa; rojo si falla (solo lee el estado).
4. **Sin internet:** un anillo rojo que parpadea. **Batería baja:** el halo late en ámbar (con el mismo límite de Ajustes).
5. **Salió bien o mal:** un anillo verde cuando la respuesta dice que algo quedó hecho («Listo…») y rojo cuando no se pudo.
6. **Figuras con partículas:** «muéstrame la hora en el orbe» → las partículas forman la hora; «el clima en el orbe» → el ícono del clima (sol, nube, lluvia, tormenta) y luego la temperatura.
7. **Tamaño:** «orbe más grande», «orbe más pequeño», «orbe tamaño normal» (o en Ajustes).
8. **Pantalla completa:** con un video, una presentación o un juego a pantalla completa se esconde solo; vuelve al terminar o cuando usted le habla.
9. **Menú radial:** clic derecho sobre el orbe → Panel, Micrófono, Captura, Hora, Clima y Quitar alrededor del orbe.
10. **No molestar:** en clase, en videollamadas o con «no molestar», el orbe se atenúa y se queda quieto (no sigue al puntero).

Si el equipo va justo, el orbe baja solo los cuadros por segundo para no frenar lo demás.

## Píldora futurista y un HUD más ágil (v12.115)

- **La píldora** (el HUD escondido en el borde) ahora es de vidrio oscuro teñido con los colores del HUD: toma el color del tema que tenga puesto (cian, violeta, verde, ámbar…) y, con el estilo Stark, sus tres colores. Tiene una línea de energía que la recorre y un anillo que gira alrededor del punto; ambos van más rápido cuando Jarvis escucha, piensa o habla.
- **El HUD aparece más rápido:**
  - Mientras está escondido como píldora ya no anima nada de lo que no se ve (antes seguía dibujando fuera de la pantalla).
  - En el estilo Stark, las luces de fondo se quedan quietas en reposo y solo se mueven cuando Jarvis está activo; el brillo del reactor ya no se recalcula en cada giro, y el difuminado del vidrio es más liviano (16 px en vez de 22).
  - La píldora responde antes al pasar el ratón (90 ms en vez de 160).
  - Jarvis arranca sin cargar numpy (se carga solo cuando el orbe lo necesita).

## Orbe flotante sin ningún recuadro (v12.114)

- El orbe que sigue al cursor ya no es una página web dentro de una ventana: en Windows, Jarvis lo dibuja él mismo en una ventana con **transparencia real por píxel** (como los widgets y asistentes de escritorio). Solo existe la esfera: no hay recuadro, sus bordes son suaves y los clics fuera de ella pasan a la ventana de atrás.
- Reacciona a lo que hace Jarvis: respira tranquilo en reposo, se enciende y crece con su voz cuando le habla, gira rápido y cambia de color cuando piensa, y late con la voz de Jarvis al responder (con «orbe que palpita», al ritmo real de cada frase). Destella con cada respuesta y en dorado con los avisos.
- Mantener presionado: hablarle. Un toque: abre el panel con la respuesta (si está hablando, se calla). Arrastrar: moverlo. Respeta el color del orbe y el estilo 3D.
- Se ve igual sobre fondos claros y oscuros (el 3D lleva cristal oscuro por dentro, nunca un disco gris).
- Ajustes → «Orbe con transparencia real» (encendido). Si en algún equipo se viera mal, al apagarlo vuelve el orbe anterior.

## El orbe solo, sin recuadro gris (v12.113)

- El orbe 3D volvió a verse como se diseñó: la esfera sola, sin el disco de fondo que se le había puesto en la 12.111 (con el orbe transparente se veía como un recuadro gris alrededor).
- Las respuestas ya no abren solas el recuadro de texto al lado del orbe: se ve solo el orbe, y al tocarlo muestra la última respuesta. Para volver a verlas siempre: Ajustes → «Mostrar las respuestas junto al orbe», o por voz «que el orbe muestre las respuestas». «Solo el orbe» o «quita el recuadro gris» lo apagan.
- Si Windows no avisaba que la ventana del orbe ya estaba visible, el orbe quedaba dentro de su ventana rectangular completa (un recuadro gris) y quieto. Ahora Jarvis espera a que la ventana exista y le pone su forma redonda igual, y cada segundo revisa que la forma siga puesta.

## «Muéstrame el orbe» siempre lo abre (v12.112)

- El reconocedor de voz a veces escribe «muestra me el orbe» (separado). Jarvis lo tomaba como «muestra la ventana llamada *me el orbe*» y no pasaba nada. Ahora lo entiende, y también: «enséñame el orbe», «mostrar el orbe», «quiero ver el orbe», «aparece el orbe», «tráeme el orbe».
- «Muéstrame el orbe 3D» abre el orbe flotante ya en 3D y latiendo con la voz.
- Si el orbe ya estaba abierto pero escondido o minimizado, lo trae al frente.
- Si la ventana del orbe no logra abrir, el panel ya no se esconde: Jarvis se queda en el HUD y le avisa (antes desaparecían los dos).

## Sin esquinas negras (v12.111)

- En la ventana «sólida» del HUD (la de casi todos los equipos con Windows) el estilo Stark dibujaba esquinas redondeadas y una sombra dentro de un rectángulo, y en las esquinas se veía el fondo negro. Ahora la página llena todo el rectángulo y es **Windows** quien redondea las esquinas (Windows 11: esquinas suaves de la ventana; en Windows 10 quedan rectas, sin negro).
- El **orbe** del HUD: la ventana se recorta en círculo (en todos los estilos), sin esquinas negras.
- El **orbe flotante 3D** tiene su propio disco de cristal oscuro, en vez del fondo negro alrededor de la esfera.
- Sin sombra negra hacia afuera cuando el HUD es transparente: un resplandor tenue de color.

## Orbe 3D que late con la voz (v12.110)

- **Orbe 3D** («Jarvis, activa el orbe 3D»): una esfera de partículas que gira en 3D con perspectiva, núcleo de plasma, tres anillos inclinados con una chispa cada uno y un reflejo de cristal. Acelera cuando piensa, se agita con el micrófono cuando escucha y destella al empezar a hablar. Está en el HUD (orbe, compacto y expandido) y en el orbe flotante. «Quita el orbe 3D» vuelve al de siempre.
- **Late con la voz** («que el orbe palpite con mi voz»): cada frase se genera como audio antes de sonar; ahí mismo (en paralelo, sin demora) se calcula su ritmo —qué tan fuerte suena cada 1/30 de segundo— y se le manda al HUD justo cuando empieza a sonar. El orbe late en cada sílaba y se calma en las pausas. Funciona también con el reactor de siempre y con el orbe flotante. No usa el micrófono. «Que el orbe se quede quieto» lo apaga.
- Arreglo: cambiar el estilo por voz («pon el estilo Stark») ahora se ve en el HUD al instante.
- Se dibuja en un lienzo 2D (sin WebGL ni librerías); en tamaño pequeño usa menos partículas. Con los «efectos de animación» de Windows apagados, no gira.

## Stark 2: cristal de verdad en todo el HUD (v12.109)

- Detrás de todo flotan, despacio, tres luces muy difuminadas (cian, violeta y magenta) que se avivan cuando Jarvis escucha, piensa o habla; por eso ahora el cristal **se nota**: cada superficie es un vidrio con brillo arriba, borde de luz, sombra y el fondo difuminado detrás.
- Cubre todo el HUD: cabecera (los botones de ventana en una cápsula de vidrio), pestañas en un control segmentado, burbujas de la conversación, bienvenida, panel «Hoy», menú, avisos, búsqueda de órdenes (Ctrl+K), elegir IA, tarjeta holográfica, temporizadores, trabajos, sugerencias, registro, barra de órdenes, modo compacto y orbe (ahora redondo).
- Arreglo: en Stark (12.108) no aparecía el aviso «Suelta aquí tus archivos» al arrastrar un archivo.
- Si Windows tiene apagados los «efectos de animación», las luces y el reactor se quedan quietos.

## Estilo Stark para el HUD (v12.108)

- Un tercer estilo de interfaz, además de Clásico y Aurora: **Stark** — cristal oscuro sobre una aurora suave, cian eléctrico para Jarvis, violeta para usted, magenta en los botones de acción y en los avisos, reactor con anillos que giran y letra fácil de leer en la conversación (los títulos siguen en letra futurista).
- Se elige en Ajustes › Apariencia o por voz: «pon el estilo Stark» (también «estilo Iron Man»), «cambia el estilo a clásico», «¿qué estilos hay?».
- Es solo una capa visual (static/css/hud3.css): no cambia cómo funciona el HUD.
- En los tres estilos, la caja de escritura dice «Escribe o pregunta…» y ya no se corta (los atajos quedan al pasar el mouse).

## Más rápido: una sola llamada a la IA y calculadora siempre lista (v12.107)

- **Una sola llamada**: las frases que suenan a conversación («¿puedes explicarme la fotosíntesis?», «ayúdame con la clase de mañana») antes pasaban por dos llamadas a la IA en fila (una para ver si era una orden y otra para responder). Ahora la IA responde de una vez; si en realidad era una orden, empieza con «ORDEN:», Jarvis lo ve antes de decir nada y la hace por el camino de siempre (lo delicado lo pregunta; si duda entre dos, ofrece las dos). Se ahorra una llamada completa (de 1 a 2 segundos). No aplica en vivo, desde el celular, con la IA del equipo, con conectores MCP, con nombres de estudiantes ni en temas de salud, dinero o leyes (siguen como antes). Ajuste: one_call.
- **Calculadora siempre lista**: las cuentas exactas (12.104) ya no abren un proceso nuevo cada vez: uno queda abierto, con SymPy cargado, y atiende cuenta tras cuenta (con el mismo encierro). Se abre solo al minuto de arrancar Jarvis; si un programa se pasa de tiempo, se cierra y se abre otro; cada 40 cuentas se renueva. Ajuste: calc_warm.

## Cartelera que sí aparece (v12.106)

- «¿Qué hay en cine hoy?» ya no depende del buscador (que devolvía artículos viejos): Jarvis lee la cartelera de la ciudad directo en colombia.com, con las películas y las salas. La página de planes trae botones con los **horarios de cada sala**.
- La ciudad se busca con su nombre corto («Santiago de Cali» → «Cali»).
- Para «¿qué planes hay…?» lee también las primeras páginas encontradas, no solo los resúmenes del buscador.

## Cine y planes, de una foto al mercado, y fuentes a la vista (v12.105)

- **«¿Qué hay en cine hoy?»**, **«¿qué planes hay este fin de semana en Cali?»** (o en otra ciudad, hoy, mañana, esta semana): busca en internet, la IA saca solo lo que dicen los resultados (fecha, hora, lugar) y Jarvis lo dice y abre una página con un botón **Agendar** que lo anota en su agenda con aviso. No compra boletas.
- **«Mira esta foto de la nevera y agrega lo que falta a la lista del mercado»**, **«pasa los ingredientes de esta receta a la lista del mercado»**: con la foto que usted subió (nevera, alacena, receta o lista escrita a mano). Solo arma la lista.
- **Fuentes a la vista**: debajo de cada respuesta que usó internet o una cuenta con código, el chat muestra «Fuentes: …» (no se dice en voz alta). Se apaga con el ajuste show_sources.

## Jarvis más inteligente: cuentas exactas, agente de pasos y consejo de IA (v12.104)

- **Cuentas exactas con código**: en una pregunta con cuentas que Jarvis no sabía hacer de fábrica (primos, estadística, interés compuesto, ecuaciones, probabilidad…), la IA escribe un programa corto en Python, Jarvis lo revisa y lo corre **en un proceso aparte** (solo funciones de matemáticas, sin archivos ni internet, con tiempo máximo) y la respuesta usa el resultado exacto. «¿Cómo lo calculaste?» muestra el programa.
- **Agente de pasos**: «busca a cuánto está el dólar, calcula cuánto son 300 dólares y anótalo en mis gastos». La IA decide cada paso (buscar en internet, calcular, darle una orden a Jarvis), ve el resultado y sigue, hasta 6 pasos. Lo que borra, apaga, envía o paga algo que usted no dijo, lo pregunta. También «por pasos: …».
- **Consejo de IA**: «consulta con todas las IA: ¿…?». Varias IA con clave responden por separado y la principal escribe la respuesta final, diciendo en qué no coincidieron. «Activa el consejo para lo difícil» lo usa solo en las preguntas difíciles; «que el consejo use la misma IA» pregunta varias veces a la principal. Con nombres de estudiantes no se usa.

## Stickers y recortables sin fondo, y GIF animados (v12.103)

- **«Hazme stickers de los planetas»** (o recortables, pegatinas, calcomanías): Jarvis dibuja las figuras sobre fondo blanco, les quita el fondo en el PC, guarda cada una como PNG transparente y arma una **hoja carta para imprimir y recortar** (PDF) con una línea punteada alrededor de cada figura. «Dibuja un perro sin fondo» hace una sola.
- **«Quítale el fondo»** a la última imagen o a una foto que usted subió. Si el fondo no es liso, primero le pide al generador que lo deje blanco.
- **«Hazme un gif del ciclo del agua en 5 pasos»**: la IA planea los cuadros, cada cuadro se dibuja editando el anterior (para que se parezcan) y se arma un GIF que se repite. Cada cuadro es una imagen, así que tarda y gasta como varias imágenes.
- Funciona con cualquier generador que tenga (Gemini, ChatGPT, FLUX, Qwen o el del PC); no necesita tarjeta de video.

## Qwen Image: el generador de imágenes bueno (v12.102)

- **«Jarvis, instala el generador bueno»** (o «instala Qwen»): revisa la tarjeta gráfica, la RAM y el disco. Si alcanza, baja la versión más nueva del motor stable-diffusion.cpp y **Qwen-Image-2.1-Turbo** (unos 16 GB, verificados con su huella SHA-256), hace una imagen de prueba y desde ahí lo usa antes que el generador sencillo, también sin internet. Imágenes de 1024 px, buen texto dentro de la imagen y edición de fotos.
- Con 10 GB de video o más va completo en la tarjeta; con 4 a 9 GB se ayuda de la RAM (cada imagen tarda unos minutos); con menos, no lo instala y lo dice.
- **Por internet**: si hay una clave de OpenRouter en Ajustes › Inteligencia artificial, el mismo modelo se usa por ahí (unos 80 pesos por imagen).
- «Usa Qwen para las imágenes», o en Ajustes › Imágenes › «Quién crea las imágenes». Licencia Qwen Research: uso personal y educativo, no comercial.

## Modo cine, proyectar, sonidos, oficios de la casa y ajedrez (v12.101)

- **Modo cine**: «modo cine» (o «noche de película», «modo cine en Disney») prende la tele, abre la app (Netflix por
  omisión, se cambia en Ajustes), pone «no molestar» hasta 4 horas y apaga los sonidos. «Se acabó la película» apaga la
  tele, quita el «no molestar» y cuenta los avisos que llegaron mientras tanto.
- **Proyectar la pantalla en la tele**: «proyecta mi pantalla en la tele» prende la tele si hace falta y abre el panel
  «Transmitir» de Windows, donde usted toca el televisor (Jarvis no toca el mouse). «Pon la pantalla extendida /
  duplicada», «solo en la tele» y «deja de proyectar» cambian el modo con la herramienta de Windows (como Win+P).
- **Sonidos para concentrarse o dormir**: lluvia, olas del mar, río, viento, fogata, ventilador y ruido blanco, rosa o
  marrón. «Pon lluvia por 30 minutos», «sonidos para dormir» (45 minutos), «baja el sonido», «quita el sonido»,
  «pon lluvia en la tele». Jarvis los genera él mismo (sin internet ni derechos de autor), se repiten sin que se note el
  empalme, entran y salen suave y bajan solos mientras Jarvis habla.
- **Oficios de la casa**: «agrega el oficio lavar la loza para Sofía, Juan y Ana cada día», «sacar la basura se turnan
  Sofía y Juan» (cada semana), «¿a quién le toca…?», «a Juan le toca barrer esta semana», «Sofía ya lavó la loza»,
  «¿qué le toca a Juan?», «¿qué oficios faltan?» (abre la ventana «Oficios» con la semana completa). Recordatorio diario
  a las 18:00 de lo que falta (se cambia en Ajustes).
- **Ajedrez por voz**: «juguemos ajedrez» (con «nivel principiante / difícil» y «con negras»). Usted dice «e4»,
  «caballo a f3», «peón come en d5», «enroque corto», «corona en dama», o toca las piezas en el tablero; Jarvis contesta
  su jugada en voz alta. «¿Cómo voy?», «¿qué jugaste?», «retrocede la jugada», «me rindo» y «¿dónde me equivoqué?» (sus
  tres errores más grandes y qué era mejor). Motor propio con las reglas completas (verificado con las posiciones de
  prueba estándar «perft»).

## El puntero que mira (v12.100)

- Ponga el mouse sobre algo y diga «Jarvis, ¿qué es esto?», «explícame esto», «tradúceme esto (al inglés)», «resume
  esto», «corrige esto», «¿qué dice aquí?», «hazme una gráfica con esta tabla» (abre una gráfica de barras, líneas o
  torta con los números de la tabla, para guardar como imagen o imprimir) o «¿cuánto es esto en pesos?» (con la tasa
  del día).
- Atajo **Ctrl+Alt+P**: Jarvis mira en ese instante lo que señala el puntero y escucha la pregunta; si no dice nada,
  explica qué es. Con el programa del mouse (Logitech Options u otro) se puede poner ese atajo en un botón lateral: un
  «botón de IA» sin comprar otro mouse.
- Jarvis solo MIRA: lee dónde está el puntero y toma la imagen de un recuadro de 1000×640 alrededor (marcando con un
  círculo rojo lo señalado). Nunca mueve el mouse, no hace clic ni escribe, y no mira ventanas privadas (contraseñas,
  bancos, pagos). Necesita una IA con visión (la misma de «¿qué hay en la pantalla?»).

## Jarvis maneja el televisor Samsung (v12.99)

- «Conecta la tele»: Jarvis busca el televisor Samsung (Tizen) en la wifi de la casa y se empareja; la primera vez el
  televisor pregunta en pantalla si permite a «Jarvis» (escoja «Permitir»). El permiso queda guardado.
- Por voz: «prende / apaga la tele», «sube (o baja) el volumen de la tele» (con cantidad: «bájale a la tele 4», «un
  poco», «mucho»), «silencia la tele», «pon el canal 7», «canal siguiente», «pausa la tele», «abre Netflix (YouTube,
  Disney+, Prime Video, Max, Spotify…) en la tele», «pon el video de … en la tele» o «pon <enlace de YouTube> en la tele».
- «Abre el control remoto de la tele»: una ventana con el control completo (flechas, OK, atrás, inicio, fuente,
  volumen, canales, reproducir y pausar; también con el teclado), las aplicaciones instaladas en el televisor, buscador
  de YouTube y «Fotos y videos en la tele»: se arrastran fotos, videos o música y se ven en la tele por DLNA, con
  presentación automática de fotos.
- Prender desde apagada usa Wake-on-LAN: en el televisor debe estar activo «Encender con dispositivo móvil». Las fotos y
  videos los baja el televisor desde este computador por el panel del celular, así que necesitan que el firewall deje
  entrar a Jarvis (lo mismo que «Pasar archivos»). Si no se entiende con la tele: «olvida la tele» y «conecta la tele».

## Revisión completa de la conexión con el celular (v12.98)

- La ventana «Pasar archivos» muestra una lista de chequeo: servidor del celular encendido, red privada o pública,
  firewall de Windows, **otros firewalls** (McAfee, Norton, ESET, Avast… que vienen en muchos portátiles y bloquean al
  celular aunque Windows lo permita) y si se ven **otros aparatos en la wifi** (si no se ve ninguno, el módem los está
  aislando). La parte lenta del firewall ya no corta la revisión: se hace aparte y puede tardar un par de minutos.
- Por voz: «¿por qué el celular no abre la página?» o «revisa la conexión con el celular» hace la revisión y dice lo que
  encontró.

## Cuando el celular no abre la página de Jarvis (v12.97)

- Al abrir «Pasar archivos», Jarvis revisa (solo lee, no cambia nada de Windows) si la wifi está marcada como **red
  pública** y si el **firewall** tiene bloqueado a Jarvis, que son las causas típicas de que el celular no llegue. Si
  encuentra una, lo dice en voz alta y la ventana muestra el paso a paso con un botón que abre la página de Windows
  donde se arregla; «Ya lo cambié: revisar otra vez» comprueba de nuevo.
- La ventana muestra «Esperando a que el celular abra la página…» y cambia a «El celular ya entró ✓» en cuanto llega.
- Jarvis escoge mejor la dirección del computador para todos los códigos QR del celular (antes a veces tomaba la de un
  adaptador virtual de WSL, VPN o VirtualBox); las otras direcciones aparecen en «Otras direcciones de este computador».

## En casa: archivos del celular, mi wifi, el internet y el fondo del día (v12.96)

- **Pasar archivos entre el celular y el computador.** «Recibe fotos del celular» (o «pasar archivos», «manda archivos al
  celular»): una ventana con un código QR; desde el celular se escogen fotos, videos o documentos y llegan a Descargas ›
  Del celular, con aviso de lo que llegó. Al revés: lo que arrastre a esa ventana (o al HUD mientras está abierta) aparece
  en el celular para bajar. Sin cables ni WhatsApp, por la misma wifi. El código es distinto cada vez, se cierra con
  «deja de recibir archivos» y vence tras una hora sin uso. Jarvis no abre lo que llega: «Ver» solo lo muestra en su carpeta.
- **¿Quién está en mi wifi?** «¿Quién está conectado a mi wifi?», «¿me están robando el internet?»: los aparatos de la
  red de la casa, con su fabricante (lista pública de la IEEE) y una pista de qué son (router, celular, televisor,
  impresora…); se les pone nombre en la ventana «Mi red». «Vigila mi wifi» avisa cuando se conecta uno que nunca había
  visto. Solo pregunta qué direcciones hay en la red /24 privada del computador (no revisa puertos ni entra a nada) y no
  vigila la red solo: hay que pedirlo estando en la de la casa.
- **Vigilante de internet.** Anota cada caída (comprueba cada 30 segundos mientras el computador está prendido) y mide la
  velocidad 3 veces al día (nunca en clase ni en videollamada; cada medición gasta unos 30 MB; se cambia en Ajustes).
  «Mi plan es de 300 megas»; «¿cómo estuvo el internet este mes?» (o «la semana pasada», «hoy») da el resumen y abre un
  informe con fechas, horas, duración de cada caída y velocidad comparada con el plan, listo para imprimir o guardar en
  PDF y reclamar al operador. Las mediciones que usted pide («mide la velocidad de internet») también quedan anotadas.
- **Fondo de pantalla del día.** «Cámbiame el fondo de pantalla» pone la foto del día de Bing o la imagen astronómica de
  la NASA («pon un fondo de la NASA»); las verticales se centran sobre la misma foto desenfocada. «Pon un fondo nuevo
  cada día», «¿qué es este fondo?» (lo explica en español, sin inventar), «guarda este fondo» (Imágenes › Fondos de
  Jarvis) y «vuelve al fondo anterior» (antes del primer cambio guarda una copia del suyo). Si usted tenía presentación de
  diapositivas o Windows Spotlight, al volver queda la imagen que se veía, no la presentación.

## Siete experiencias más: del salón al espacio (v12.95)

- **Laboratorio espacial.** «¿Dónde está la estación espacial?»: un globo con la Estación Espacial Internacional en vivo
  (su altura, rapidez, cuánto tarda una vuelta —T = 2π(R + h)/v— y a qué distancia está de Cali). Pestañas «Peso en otros
  mundos» (P = m·g en la Luna, Marte, Júpiter…) y «Viaje a Marte» (órbita de Hohmann: ~259 días; lo que tarda la luz hoy).
  Por voz: «cuánto pesaría en Marte una persona de 45 kilos», «cuánto dura un viaje a Marte», «cuánto tarda un mensaje
  desde Marte». Necesita internet para la Estación. Contornos de los continentes: Natural Earth (dominio público) vía
  world-atlas (licencia ISC).
- **Búsqueda del tesoro con QR.** «Prepara una búsqueda del tesoro de fracciones con 6 estaciones y 4 equipos lugares:
  biblioteca, cancha, cafetería…»: tarjetas con QR para imprimir y esconder (con la hoja de respuestas para el docente),
  cada equipo empieza en un lugar distinto, resuelve en el celular y recibe la pista del siguiente lugar; tablero en vivo.
  Las respuestas se comprueban con cálculo cuando se puede. «Termina la búsqueda del tesoro» da el podio.
- **Hologramas en pirámide.** «Muéstrales el holograma del dodecaedro»: el sólido en cuatro vistas para una pirámide de
  acetato (11 sólidos); los celulares lo abren con un QR. «Plantilla de la pirámide» abre el molde para imprimir.
- **Micro:bit o Arduino en vivo.** «Conecta el micro:bit»: lo que miden sus sensores aparece en una gráfica en vivo; con
  «Ajustar» se busca la recta, parábola o exponencial que los describe; exporta CSV. «Programa para el micro:bit» muestra
  el código para cargarle a la placa (también para Arduino).
- **Música con matemáticas.** «Toca la música de pi» (también e, Fibonacci y los primos), con el círculo de los dígitos;
  y «las proporciones de Pitágoras»: un monocordio donde se oye y se ve la octava 2:1, la quinta 3:2 y la cuarta 4:3.
- **¿Quién quiere ser matemático?** «Juguemos quién quiere ser matemático de geometría para 9B»: 10 preguntas en
  escalera (puntos seguros en la 5.ª y la 10.ª), con 50:50, pregunta al público (votan desde el celular) y llamada a
  Jarvis (una pista, no la respuesta). Por voz: «la B», «siguiente», «nos retiramos». Las preguntas con números se
  comprueban con cálculo exacto: si la IA marcó mal la correcta, se corrige; si la correcta no está, se descarta.
- **Laboratorio de datos reales.** «Abre el laboratorio de datos con la temperatura de Cali» (o «el dólar», o «ajusta
  estos datos: 1 2; 2 4; 3 7»): recta, parábola y exponencial con su R², cuál explica mejor (con R² ajustado) y la
  predicción, con el aviso de que predecir lejos de los datos es arriesgado.

## Cinco experiencias para el aula (v12.94)

- **Escuchar las funciones.** «Escucha la parábola», «haz sonar y = 2x² − 3», «cómo suena sen x»: en la graficadora, un
  punto recorre la gráfica y el tono sube y baja con ella (izquierda a derecha también en los parlantes); un clic marca
  dónde cruza el eje x y el silencio, dónde no existe. Botón «🔊 Escuchar» en la graficadora. Y el juego
  **«¿Qué función suena?»** («juguemos a qué función suena»): suena una función escondida y el curso elige entre cuatro.
- **El estudiante virtual.** «Activa el estudiante virtual sobre suma de fracciones» (o «trae a Tomás para negativos»):
  Tomás, de 13 años, tiene un error típico del tema (12 errores frecuentes listos: fracciones, decimales, negativos,
  potencias, binomio, porcentajes, probabilidad…). El curso le explica en voz alta y Tomás solo cambia de idea cuando la
  explicación ataca su error. Al entender, Jarvis lo celebra. «Termina con Tomás» para salir.
- **Entrevista a matemáticos de la historia.** «Entrevista a Hipatia», «quiero hablar con Ramanujan»: Hipatia,
  Pitágoras, Euclides, Arquímedes, Al-Juarismi, Fibonacci, Descartes, Euler, Gauss, Sophie Germain, Ada Lovelace,
  Ramanujan, Emmy Noether y el colombiano Julio Garavito, cada uno con su voz. Jarvis aclara que es una recreación; los
  personajes usan solo datos seguros y dicen cuando algo no se sabe o es leyenda. «Gracias, Hipatia» para terminar.
- **Debate entre dos IA.** «Haz un debate sobre si 0,999… es igual a 1»: Ada (a favor) y Leo (en contra) debaten con
  dos voces en el proyector. Los estudiantes votan desde el celular (código QR) antes y después; «resultados» muestra
  cuántos cambiaron de opinión y el cierre de Jarvis (con la respuesta correcta si la afirmación la tiene).
- **Fractales en vivo.** «Muéstrales los fractales»: Mandelbrot (con viaje a lugares bonitos), Julia en movimiento,
  Sierpinski con el juego del caos y el copo de Koch con su perímetro infinito y su área finita. Por voz: «acércate»,
  «aléjate», «otro lugar», «siguiente nivel», «cambia a Julia», «explícanos».

## Más rápido: conexión lista, voz antes y arranque más liviano (v12.93)

- **Conexión lista con la IA de internet.** Antes cada pregunta abría una conexión segura nueva (unas décimas de
  segundo). Ahora la conexión se guarda y se reutiliza, y se abre apenas usted dice «Jarvis», mientras todavía habla.
  Si la IA la cerró, se abre otra sin que se note. Con un proxy en la red (p. ej. en el colegio), se usa el camino de
  siempre. Se puede apagar con el ajuste `net_keepalive`.
- **Empieza a hablar antes.** Con la IA de internet, si la primera frase de la respuesta es larga, Jarvis empieza a
  decirla en la primera coma (como ya lo hacía con la IA del equipo), en lugar de esperar al punto.
- **Arranque más liviano.** El control de ratón y teclado (con la visión por computador), los lectores de PDF y de Word
  y el cliente de la IA local ya no se cargan al abrir Jarvis: se cargan al usarse o, 25 segundos después de abrir, en
  segundo plano. En las mediciones: unos 0,25 s menos de carga y unos 60 MB menos de memoria al abrir.

## El HUD ya no deja un botón en la barra de tareas (v12.92)

- Jarvis marca el HUD para que no salga en la barra de tareas (queda el icono junto al reloj), pero Windows no siempre
  quitaba el botón que ya había creado: se quedaba ahí hasta esconder y volver a mostrar el HUD. Ahora Jarvis le pide a
  la barra de tareas que lo quite al instante, y lo vuelve a revisar un segundo después. Lo mismo para el orbe.
- En Ajustes → Apariencia, «Ocultar de la barra de tareas» se aplica al momento (antes había que reiniciar).

## HUD: el nombre del momento ya no queda cortado a medias (v12.91)

- En el HUD compacto, el texto de arriba («PLANEAR MAÑANA», «🎓 TUTOR · …») se cortaba sin aviso. Ahora termina en «…»
  cuando no cabe y el texto completo aparece al pasar el ratón por encima.

## Orbe flotante: arreglos (v12.90)

- Con el orbe encendido, las alarmas, temporizadores, avisos del calendario y de las notas, y lo que Jarvis dice por su
  cuenta ya **no abren el HUD completo**: el orbe destella en ámbar y el aviso sale en su panel.
- **Con dos monitores**, en «sígueme» el orbe pasa a la pantalla donde está el puntero (antes se quedaba atascado en el
  borde de la primera), y en «al borde» ya no salta al otro monitor por la parte que queda escondida.
- El tamaño y la forma se calculan con el tamaño real de la ventana: bien recortado con cualquier escala de Windows
  (100 %, 125 %, 150 %) y al pasar a un monitor con otra escala. Arrastrarlo sigue al ratón con exactitud.
- Al soltarlo después de arrastrarlo, se queda ahí (antes podía salir detrás del puntero).
- Doble clic ya no muestra primero el panel de un toque.
- Las respuestas largas de la IA aparecen en el panel **mientras las va diciendo**, no al final.
- Al abrir Jarvis con el orbe encendido, el HUD se guarda solo; si el orbe no pudiera abrir, se queda el HUD.

## Orbe flotante (v12.89)

- **«Jarvis, modo orbe»** (o «activa el orbe flotante») cambia el HUD por una esfera de luz que flota encima de las
  ventanas. Brilla suave cuando espera, se ilumina con ondas cuando escucha, gira cuando piensa y late al ritmo de las
  sílabas cuando habla. Destella en ámbar con los avisos.
- **La respuesta en un panel pequeño** al lado del orbe (sale al lado donde quepa), con lo que usted pidió encima. Se
  cierra solo poco después de que Jarvis termina de hablar; 📌 lo deja abierto y ⤢ abre el panel completo.
- **Cómo se mueve**: «sígueme» (le acompaña a una distancia corta: si el puntero se aleja, va detrás; si se acerca,
  se queda quieto para que le pueda hacer clic), «orbe quieto» (donde usted lo arrastre) u «orbe al borde» (asomado
  en el borde derecho; sale del todo cuando escucha o habla). Jarvis solo mira dónde está el puntero: nunca lo mueve.
- **Tocarlo**: manténgalo presionado para hablarle (como el botón de hablar del HUD), tóquelo para ver la última
  respuesta (o para callarlo si está hablando), arrástrelo para moverlo y doble clic para abrir el panel completo.
- **Colores**: «orbe violeta», «pon el orbe verde», «orbe dorado»… (aurora, violeta, esmeralda, fuego, rosa, dorado).
- «Quita el orbe» vuelve al HUD de siempre. También en Ajustes → HUD. Necesita la ventana de Jarvis (no funciona con
  Jarvis abierto en el navegador).

## Mapa de Jarvis en vivo (v12.88)

- **«Muéstrame el mapa en vivo»** (o «abre el mapa de Jarvis», «¿cómo funcionas por dentro?», «muéstrame tus nodos
  funcionando») abre una ventana con todas las piezas de Jarvis como burbujas de cristal, agrupadas por área (voz, IA,
  aula, crear, vida diaria, comunicación, computador, pantalla) alrededor del núcleo.
- **Mientras está abierta**, cada cosa que le pidas (por voz, escrita o desde el celular) enciende las piezas que trabajan
  en ella, una tras otra, con un haz de luz que muestra el camino: la orden, la IA, internet, una acción en el PC y la
  respuesta. A la derecha queda la lista de lo que pasó; tocar una orden la repite en el mapa.
- **Interactivo**: arrastra para moverte, rueda o pellizco para acercar, toca una burbuja para ver qué es, cuántas
  funciones tiene, cuántas veces trabajó y con qué otras piezas se conecta. Filtros por área, buscador, «solo lo activo»,
  «conexiones», pausa y «repetir última».
- Con la ventana cerrada no se registra nada. Todo queda en tu equipo (la página no responde desde otros equipos).

## Modo intérprete y «mira esto con la cámara» (v12.87)

- **Modo intérprete**: «sé mi intérprete al inglés» (o al portugués, francés, italiano, alemán…), «traduce todo lo que diga
  al inglés». Desde ahí, cada cosa que digas Jarvis la dice en ese idioma, con voz de ese idioma, y la muestra en el chat y
  el proyector, sin que tengas que decir «Jarvis» antes. «Intérprete entre español e inglés» va en las dos direcciones
  (lo que se diga en inglés lo pasa al español; depende de que tu reconocimiento de voz entienda el otro idioma).
  «Para el intérprete» lo termina; se apaga solo tras 15 minutos sin hablar. Usa la escucha de siempre (no graba nada
  aparte) y necesita la IA conectada.
- **«Mira esto con la cámara»**, «¿qué ves por la cámara?», «léeme esta hoja con la cámara»: toma una foto y te dice lo
  que ve (antes miraba la pantalla). La foto se borra al terminar.

## Jarvis entiende mejor 2 (v12.86)

Salió de probar unas 150 frases del día a día; 17 iban al lugar equivocado.
- **El contenido de un mensaje ya no es una pregunta**: «anota que mañana no hay clase», «recuérdame decirle a Juan que…»
  o «envíale un correo a Juan diciendo que…» hacen lo que piden (antes contestaba «Sí, mañana hay clase»).
- **«¿A qué hora es la reunión?», «¿cuándo es la entrega de notas?»**: lo busca en tus pendientes, tu calendario y el
  calendario escolar (antes decía la hora actual).
- **Tu horario**: «¿qué materias tengo mañana?», «¿qué me toca el lunes?», «¿con qué curso tengo después?», «¿cuánto falta
  para mi próxima clase?», «¿a qué hora salgo hoy?», «¿cuánto dura la clase?».
- **Tus cursos con tus datos** (sin la IA, sin enviar nada): «¿cuántos estudiantes tiene el 7B?», «¿quién falta hoy en el
  7B?», «¿cómo va el 7B?» (estudiantes, promedio, en riesgo y faltas), «¿cuántos estudiantes tengo?».
- **Alarmas**: «¿qué alarmas tengo?», «cancela la alarma de las 5», «apaga la alarma».
- **Cronómetro**: «inicia el cronómetro», «¿cuánto tiempo llevo?», «para el cronómetro».
- Y más: «lanza una moneda» / «cara o sello», «quita el sonido», «para la música», «raíz cuadrada de 144», «¿qué tengo
  que comprar?», «¿cuántos pendientes tengo?»; «¿qué película me recomiendas?» ya no va al comparador de compras y «marca
  como hecho …» ya no intenta llamar por teléfono.

## Humaniza tus textos (v12.85)

- **«Humaniza este texto: …»** (también «hazlo más natural: …», «quítale el relleno: …», «que no suene a IA: …»,
  «mejora este texto: …», «reescríbelo con mis palabras: …»): Jarvis lo reescribe con tu voz (el estilo que aprendió de
  tus correos), quita el relleno y conserva los hechos, las fechas, las horas y las condiciones. No inventa cifras ni
  testimonios ni convierte un «puede» en una garantía. Te lo deja en el chat y en el portapapeles, con los cambios
  principales y lo que conviene confirmar antes de enviarlo. No promete engañar a los detectores de IA.
- Los comunicados, circulares y correos que Jarvis redacta siguen las mismas reglas: sin «por medio de la presente».
- Arreglo: lo que pegas después de «:» ya no lo toma otra función. Antes «mejora este texto: mañana no hay clase…» o
  «resume este texto: …» los contestaba el calendario.
- Los criterios vienen de la skill «Humaniza tu IA» de Manuel de León (github.com/m4nueldeleon/skills, licencia MIT).

## Arreglo: crear imágenes y videos (v12.84)

- Desde la 12.79, al reiniciar Jarvis las fotos de referencia, los paneles fijos y las listas de música se leían como
  texto, y crear imágenes o videos fallaba con «string indices must be integers». Ahora se leen bien, y lo que había
  quedado guardado se recupera solo. (También el «truco del día», que repetía trucos ya vistos.)

## Jarvis entiende mejor (v12.83)

- **Preguntas de concepto**: «¿qué es el clima organizacional?», «¿cómo afecta el clima a los cultivos?», «¿para qué sirve
  el correo electrónico?», «¿qué es la agenda 2030?» se responden. Antes las tomaba el módulo del clima, del correo, de los
  recordatorios o del calendario por una palabra suelta (16 de cada 90 preguntas así). «¿Cómo está el clima hoy en Cali?»
  sigue dando el clima.
- **Menos activaciones por error**: hablar *de* Jarvis («le preguntaron a Jarvis por la tarea», «la voz de Jarvis») o decir
  «el asistente de coordinación» ya no lo despierta. Si igual se activa, «no te hablaba a ti» lo calla; si una palabra lo
  despierta por error varias veces, te propone quitarla («quita la palabra asistente»).
- **Vacaciones**: «¿cuántos días faltan para vacaciones?», «¿cuándo volvemos a clases?», «¿cuándo es el próximo receso?» con
  tu calendario escolar; si no tiene recesos, con el oficial de Cali (2026 y 2027).
- **Pantalla**: «¿qué hay en mi pantalla?» y «lee lo que está en la pantalla» la miran (antes solo «en la pantalla»).

## Arreglo: «muestra el panel» (v12.82)

- «Muestra el panel» y «abre el panel» vuelven a mostrar el panel de Jarvis, como antes de la 12.79. Los paneles fijos
  se abren con «abre mi panel» o por su nombre («abre el panel de la mañana»).

## Respuestas con dibujo y dictado limpio (v12.81)

- **Respuestas con dibujo**: cuando la respuesta compara cantidades, recorre fechas o explica pasos, el HUD y el
  proyector la muestran también con **barras**, una **línea de tiempo** o **tarjetas numeradas** («¿cuáles son los ríos
  más largos de Colombia?», «línea de tiempo de la independencia», «pasos para resolver una ecuación»). La IA solo
  manda los datos y Jarvis dibuja con su propia plantilla: no se ejecuta nada de la IA. La voz no lee los datos del
  dibujo; al celular y a la conversación en vivo llegan como lista. «Respuestas sin dibujos» / «respuestas con dibujos».
- **Dictado limpio**: al dictar, Jarvis quita «eh», «em», «este…» y las palabras repetidas por la duda («que que»), y
  entiende «coma», «punto» (al final), «punto y seguido», «punto y aparte», «punto y coma» y «signo de pregunta»; pone
  mayúscula al empezar cada frase. Sin IA, al instante. El dictado de matemáticas no cambia. «Dictado tal cual» lo
  escribe exactamente como lo dices; «dictado limpio» lo vuelve a activar.

## Herramientas a tu medida: cambiarlas, verlas y borrarlas (v12.80)

- Las herramientas que Jarvis construye («créame una herramienta para llevar el préstamo de calculadoras», desde la 12.52)
  ahora se pueden **cambiar con palabras**: «agrégale a la herramienta de calculadoras una columna de curso», «cambia la
  herramienta de equipos para que sume de a 5 puntos». Es el mismo archivo, así que lo que ya escribiste se conserva, y
  sigue sin poder conectarse a internet. La versión anterior queda en *Mis herramientas › anteriores*.
- «¿Qué herramientas tengo?» las nombra; «borra la herramienta de …» la quita (queda una copia en *anteriores*).

## Modo salón con PIN, paneles fijos, fotos de referencia y listas de música (v12.79)

- **Candado con PIN (modo salón)**: «ponle un PIN a Jarvis» abre una ventanita para crearlo (de 4 a 8 números; se escribe,
  nunca se dice en voz alta, y se guarda como huella, no el PIN). «Bloquea Jarvis» (o solo, al abrir el proyector): lo
  privado pide el PIN — notas, observador, asistencia, datos de estudiantes (si la orden nombra a uno), correo, mensajes,
  dinero, salud, diario, Ajustes y las páginas del aula. Lo de la clase sigue igual (música, temporizador, pizarra,
  quiz…). «Desbloquea Jarvis» abre la ventana del PIN. Cinco intentos fallidos: 5 minutos de espera. Ni el HUD ni los
  Ajustes pueden quitar el candado sin el PIN.
- **Paneles fijos hechos con palabras**: «hazme un panel con mi horario de hoy, el clima y los pendientes» abre una
  ventanita siempre visible que se actualiza sola. Bloques: hora y fecha, clase de ahora y la siguiente, horario de hoy,
  eventos de hoy y mañana, tareas programadas, clima, próximo festivo y cuenta regresiva («… cuántos días faltan para
  las vacaciones»). «Abre mi panel», «¿qué paneles tengo?», «borra el panel».
- **Fotos de referencia**: sube una foto y di «guarda esta foto como el logo del colegio»; luego «haz un afiche del día
  del idioma con el logo del colegio» la usa tal cual. Para objetos, mascotas, logos y lugares (no fotos de estudiantes);
  solo en tu PC. «¿Qué fotos de referencia tengo?», «borra la foto de referencia …».
- **Listas de música descritas**: «ponme música para que los niños trabajen concentrados» → la IA escoge 12 canciones
  (aptas para el salón en modo docente) y suenan seguidas en YouTube. «Guarda esta lista como concentración», «pon la
  lista concentración», «¿qué listas de música tengo?». «Pon música de Shakira» sigue siendo poner a Shakira.

## Habilidades afinadas (v12.78)

- **Auditoría de todas las habilidades**: se pasaron los 481 ejemplos de la guía por el motor real (en modo docente y
  general, y dichos de cuatro formas). Lo que encontré y quedó arreglado:
  - **La cortesía ya no confunde**: «Jarvis, baja el brillo por favor», «por favor, pon música», «¿Jarvis, qué hora es?»
    son la orden de siempre. Antes 84 órdenes dichas con «Jarvis,» al principio o «por favor» al final se iban a la IA
    (más lentas y a veces mal entendidas); ahora van directo. Lo de en medio se respeta («dile a Juan por favor que…»).
  - «¿Qué ventanas hay?», «voz de mujer» / «voz de hombre» (sin «pon») y «repasa inglés» sin tarjetas (ahora te dice
    cómo empezar) ya no pasan por la IA.
  - Fuera de Windows, «plan de energía alto rendimiento» lo dice y ya (antes además seguía hasta la IA).
  - En modo general, «¿cuándo es el próximo festivo?» también responde (los festivos no son solo del colegio).
- Una prueba nueva vuelve a revisar la guía entera con «Jarvis, … por favor» en cada versión, para que no se dañe nada.

## Excelencia: control de calidad, truco del día, choques de agenda, 👍/👎 y accesibilidad (v12.77)

- **Control de calidad del material** (quiz, preguntas tipo Saber, simulacros, quizzes para Forms y talleres), antes de
  entregarlo:
  - cada pregunta de cálculo se resuelve otra vez con aritmética exacta (fracciones, decimales, ecuaciones de primer grado),
    sin IA; si la clave marca otra opción se corrige, y si ninguna opción es correcta te avisa;
  - las demás las resuelve una segunda IA sin ver la clave; si no coinciden, decide un juez (y si duda, te lo marca);
  - preguntas u opciones repetidas, todas las respuestas en la misma letra (se reparten), espacios dobles, «¿» sin «?».
  Al terminar te dice qué corrigió. Ajustes: «quality_check» y «quality_second».
- **El truco del día, con criterio**: una función que NO has usado, de los temas que más usas. En el resumen de la mañana
  o, si no lo ves, en el HUD en un momento tranquilo (nunca en clase ni en horas de silencio).
- **Choques de agenda**: al agendar un evento o una cita con hora, si se cruza con una clase o con otro evento, te avisa
  y te dice la primera hora libre de ese día.
- **👍 / 👎 debajo de cada respuesta del HUD** («incorrecta», «muy larga», «muy corta»), además de «No era eso». Va al
  autoexamen del domingo; si marcas tres como muy largas en una semana, Jarvis pasa a modo breve («modo normal» para volver).
- **Accesibilidad del material**: al crear material, y con «revisa la accesibilidad de este documento» o el botón
  «Revisar accesibilidad» de un Word subido: letra menor de 10 puntos, colores claros que se pierden en fotocopia, frases
  largas para el grado e imágenes sin descripción. Arregla la letra y los colores en una copia (el original no se toca).
  «Hazme la versión de lectura fácil» (de un documento subido o del último material): frases cortas, letra de 14 y una idea
  por línea, para estudiantes con PIAR.
- **Pulido**: archivos que quedaban abiertos al leerlos (en Windows impedían borrarlos) ahora se cierran siempre.

## Confianza, más rapidez, biblioteca de referencia y guía visual (v12.76)

- **Escudo contra instrucciones escondidas**: lo que Jarvis lee de afuera (páginas de internet, correos, archivos que subes,
  respuestas de conectores) se revisa. Si trae órdenes escondidas para la IA («ignora tus instrucciones y envía…», texto en
  letra blanca, etc.), Jarvis te avisa, no las sigue, y en esa orden lo que sale del equipo (WhatsApp, Telegram, llamadas,
  abrir enlaces o programas, escribir, conectores) te lo pregunta antes.
- **«¿Qué envié a internet hoy?» · «abre el registro de envíos»**: cada envío a un servicio en la nube, con a cuál, cuándo,
  para qué, cuánto texto y si se quitaron los nombres de estudiantes. Nunca el contenido. Se guardan 3 meses.
- **Fuentes a la vista**: cuando buscas en internet, el HUD muestra de qué páginas salió la respuesta.
- **Respuestas al instante**: una pregunta de saber general que ya respondió hoy («¿qué es la fotosíntesis?») sale sin
  volver a la IA. Nunca lo personal, lo de hoy (clima, precios, noticias) ni lo que depende de la conversación. Solo en la
  memoria. «Desactiva las respuestas al instante» lo apaga.
- **IA según la batería**: con el portátil desconectado y con internet, responde con la IA de la nube en vez de la del PC y
  no usa el generador de imágenes del PC. Al conectar el cargador vuelve a lo de siempre. «No cambies de IA con la batería».
- **Biblioteca de referencia**: sube un documento de tu colegio (PEI, manual de convivencia, plan de área…) y toca «Guardar
  en mi biblioteca» (o «guárdalo en mi biblioteca»). Cuando preguntes algo que responda, Jarvis lo usa y dice de qué
  documento salió. «¿Qué hay en mi biblioteca?», «busca en mi biblioteca …», «quita … de la biblioteca». Solo lo que
  subes y guardas tú: nunca busca otros archivos de tu PC.
- **Guía visual**: «¿dónde le doy clic para guardar como PDF?». Toma una captura en ese momento (nunca de ventanas de
  contraseñas, bancos o pagos), te marca en rojo dónde es y los pasos que siguen. El clic lo das tú: Jarvis nunca mueve
  el ratón ni escribe.

## Diagramas de flujo desde el código y modo ligero para la IA de tu PC (v12.75)

- **Diagrama de flujo de un programa**: «Jarvis, haz el diagrama de flujo de este código» (pegado o subido), el botón
  «Diagrama de flujo» en la tarjeta de un archivo de código, o en el Estudio creativo › Código (también para el programa
  que acabas de generar). Inicio y fin, entradas y salidas, decisiones con Sí/No y ciclos con su flecha de regreso, en una
  hoja blanca lista para proyectar o imprimir (Documentos › Jarvis › Código › Diagramas).
  - Python se lee con su analizador: sin IA, sin ejecutar nada y siempre igual al código. Una hoja por cada función.
  - Otros lenguajes los describe la IA como una estructura que Jarvis revisa antes de dibujar (revísalo antes de clase).
- **Modo ligero para la IA de tu PC**: con un modelo pequeño (hasta 9 mil millones de parámetros) recibe instrucciones
  cortas, solo las acciones que tienen que ver con la orden y menos historial: lee mucho menos y contesta antes en un
  portátil sin tarjeta gráfica. Automático; «activa el modo ligero» lo pone para cualquier IA de tu PC, «desactiva el
  modo ligero» lo quita. Si cambiaste la personalidad de Jarvis en Ajustes, se respeta la tuya.

## Estudio creativo, imágenes sin parar y la IA según el trabajo (v12.74)

- **Estudio creativo**: una pantalla para imágenes, código y video. «Jarvis, abre el estudio creativo» (o «abre el estudio de
  código», «… de video»). También desde Ajustes › Imágenes. Solo responde en este equipo.
  - *Imágenes*: describe, escoge estilo, formato y cuántas; galería con otra versión, horizontal, editar, imprimir y descargar.
  - *Código*: **generar** un programa a partir de lo que pides, **revisar**, **corregir** o **explicar** el que pegas. El
    analizador revisa la sintaxis y, si el código generado tiene errores, la IA lo corrige sola. Nunca se ejecuta.
  - *Video*: clips cortos con NVIDIA Cosmos, desde el texto o animando una imagen de la galería.
- **Dos generadores de imágenes nuevos**:
  - **FLUX en NVIDIA**: gratis con la misma clave de NVIDIA de la IA.
  - **El generador de tu PC** (stable-diffusion.cpp + SD-Turbo, unos 2 GB): «Jarvis, instala el generador de imágenes».
    Funciona sin internet; prueba solo si va mejor con la tarjeta gráfica (Vulkan) o con el procesador. Calidad sencilla.
- **Jarvis escoge el generador según el pedido**: con letras (carteles, títulos) Gemini o ChatGPT; sin internet, el de tu PC;
  una foto tuya nunca va a SenseNova y, con «Fotos privadas» (Ajustes › Imágenes), solo se edita en tu PC. El que falla
  descansa un rato y se pasa al siguiente: nunca se queda parado. «¿Qué generadores de imágenes tengo?», «crea las imágenes con flux».
- **La IA según el trabajo**: para generar y revisar código usa la mejor para programar que tengas (Claude, ChatGPT o DeepSeek
  si son la tuya; si no, Kimi K3.1 Pro en NVIDIA o GLM en Z.ai). «Escribe un programa en Python que…», «hazme una página web que…».
- **Nunca parado y más rápido**: si tu IA se llena o se cae, sigue una cadena de respaldos (las gratis, las demás con clave,
  las de servidores en China solo sin nombres de estudiantes, y la IA de tu PC de última). La que falló descansa un momento:
  mientras tanto las preguntas van directo a la que responde, sin esperar.

## Z.ai GLM: otra IA gratis (v12.73)

- Nuevo proveedor en Ajustes › Inteligencia artificial: **«Z.ai GLM (GLM-4.7 Flash gratis)»**. Crea la clave en
  `z.ai/manage-apikey/apikey-list` y pégala allí (se guarda solo en tu equipo).
- Modelos gratis: **GLM-4.7 Flash** (el de siempre), **GLM-4.5 Flash** y **GLM-4.6V Flash**, que ve imágenes: cuando
  le pides mirar la pantalla o una foto, Jarvis se la manda a ese, también gratis. GLM-5.3 Flash y GLM-5.3 son de pago.
- La versión gratis atiende pocas peticiones a la vez; si se llena, Jarvis responde con otro modelo gratis de Z.ai.
- Para la voz responde sin «pensar»; en lo difícil (o en trabajos largos) piensa a fondo.
- «Comparar velocidad» ahora también mide GLM-4.7 Flash y GLM-4.5 Flash. Por voz: «usa GLM», «cambia a la IA Z.ai».
- Si tu clave es del «GLM Coding Plan», enciende el interruptor que aparece bajo el modelo.
- Es una empresa china: como con toda IA en la nube, Jarvis no le manda nombres de estudiantes.

## Las funciones se encienden solas (v12.72)

- Si pides algo que necesita una función apagada, Jarvis la enciende, lo dice en una frase y sigue: el panel del celular para un
  QR o un semáforo de comprensión, el diario («¿qué hice ayer?»), el historial («¿qué te dije sobre…?»), leer el correo y los
  avisos de sismos.
- Cualquier función de Ajustes se enciende o apaga hablando o escribiendo en el HUD: «activa el aviso antes de cada clase»,
  «avísame de los sismos», «enciende las noticias del reporte de la mañana», «desactiva el copiloto», «activa los subtítulos»,
  «¿qué funciones tengo apagadas?» (más de 60).
- Lo que solo tú puedes poner (claves, tu cuenta de Google, el token de Telegram, la contraseña del correo) sigue en Ajustes, y
  Jarvis te dice exactamente qué falta. Apagar la protección de los datos de estudiantes o dejar que otras IA usen Jarvis pide tu
  «sí». La IA ya no te manda a Ajustes para encender funciones: te dice la orden.

## Jarvis más inteligente (v12.71)

- **Datos exactos**: cuentas, porcentajes, fechas, días hábiles (con los festivos de Colombia) y conversiones de unidades los
  calcula Jarvis, no la IA, y se los pasa como datos exactos: «¿cuánto es el 19 % de 2.350.000?», «¿cuántos días hábiles faltan
  para el 15 de diciembre?», «¿qué día cae el 8 de diciembre?», «convierte 5 millas a km».
- **Pensar más cuando hace falta**: lo difícil («demuestra…», «planea…», «¿qué me conviene…?», «piénsalo bien…») va con el
  pensamiento en nivel alto y, si tu modelo es «lite», con el mejor modelo de tu misma cuenta (por ejemplo Gemini 3.8 Flash).
  Mientras tanto dice «Déjame pensarlo bien…». Lo simple sigue igual de rápido.
- **Doble revisión en salud, dinero y leyes**: antes de decir la respuesta, una segunda pasada busca datos inventados, normas mal
  citadas o consejos riesgosos; si hay error lo corrige y si algo no se puede asegurar, lo dice.
- **Mostrar, no solo decir**: si explica una función (y = …), abre la graficadora; si el tema tiene simulación PhET o escena 3D,
  dice cómo verla.
- **Autoexamen semanal** (domingo en la tarde): cuántas órdenes entendió a la primera, la prueba de comprensión comparada con la
  semana anterior y las frases que fallaron vueltas a probar; propone arreglos y solo los guarda con tu «sí». «¿Cómo me has
  entendido esta semana?» · «haz el autoexamen».
- Se apagan por separado en los ajustes smart_tools, smart_think, smart_review, smart_visual y smart_weekly.

## Cerrar el año escolar y modo vacaciones (v12.70)

- **«Cierra el año 2026»**: guarda todo en Documentos › Jarvis › Cierre del año 2026 (copia completa de Jarvis para restaurar
  cualquier dato, Excel con notas y asistencia de cada curso y un resumen por curso en Word), deja los cursos sin estudiantes,
  notas ni asistencia para las listas nuevas (los nombres de los cursos se quedan) y prepara el 2027 con el calendario oficial de
  Cali (Resolución 4143.0.21.0.05592 de 2026): clases desde el 25 de enero, 40 semanas, recesos, semanas de desarrollo
  institucional y vacaciones de docentes en el calendario escolar, y la planeación en el periodo 1. El día que vuelven los
  docentes (11 de enero de 2027) recuerda cargar las listas. Antes de vaciar pide tu «sí». «Cierra el año sin borrar nada» solo
  guarda y prepara el calendario.
- **Modo vacaciones**: «activa el modo vacaciones» (hasta el regreso de los docentes según el calendario de Cali) o «… hasta el
  20 de enero». Sin avisos automáticos del colegio (clases, preparación, turno de noche, recuperaciones, evaluaciones,
  convivencia, Classroom…); lo personal sigue igual. Tres días antes del regreso avisa y ese día se apaga solo.
  «Desactiva el modo vacaciones», «¿estoy de vacaciones?», «¿cuándo vuelvo al colegio?».

## Ascenso, pictogramas, PhET, graficadora y Parakeet (v12.69)

- **Concurso de ascenso (Decreto 1278)**: «hagamos un simulacro de la prueba de ascenso» (10 casos; respondes «la B» y Jarvis
  explica cada uno), «simulacro de ascenso de praxis pedagógica», «simulacro de ascenso de 20 preguntas en Word»,
  «¿cómo voy en el simulacro de ascenso?» y «calcula mis puntos de ascenso: 8 años, zona urbana, ningún ascenso» (cuánto
  necesitas en la prueba pedagógica para pasar de 80). Los casos cubren contexto de la práctica, reflexión y planeación, praxis
  pedagógica y ambiente de aula. Las preguntas las escribe la IA: son práctica, no las oficiales.
- **Pictogramas (ARASAAC)** para estudiantes con necesidades educativas especiales: «pasa a pictogramas: lávate las manos, saca
  el cuaderno…», «pictogramas de lo que subí», «horario del lunes en pictogramas». Word para imprimir con el crédito que pide la
  licencia (CC BY-NC-SA); los pictogramas quedan guardados para la próxima vez.
- **Simulaciones PhET** en el video beam: «muéstrales la simulación de fracciones», «qué simulaciones de física hay»,
  «descarga las simulaciones de matemáticas» (para usarlas sin internet). Más de 60 de matemáticas, física, química, biología y
  ciencias de la tierra, en español cuando están traducidas.
- **Graficadora**: «grafica y = a x² + b x + c», «grafica seno de x; coseno de x» o «abre la graficadora». Cada letra es un
  deslizador (▶ la anima), se acerca con la rueda y marca dónde corta los ejes. Solo acepta símbolos matemáticos: nada se
  ejecuta como código.
- **Reconocimiento Parakeet (opcional)**: «instala el reconocimiento Parakeet» (unos 490 MB) y «usa Parakeet para entenderme».
  Es la segunda pasada que entiende mejor tus órdenes sin internet (más rápida que Whisper en el procesador) y transcribe los
  audios que subes cuando no hay Gemini. No abre el micrófono ni graba: el oído de Jarvis sigue siendo el mismo.
- **Reclamos al Fomag**: los reclamos de salud del magisterio ya no se tratan como de una EPS: van al Fomag con copia a la IPS
  y, si no responden, a la Supersalud.
- La conversación en vivo ya no intenta el modelo que Google retiró el 17 de noviembre de 2026.

## Escenas en 3D, voz de Fish Audio y «sigo en eso» (v12.68)

- **Escenas en 3D para el video beam**: «constrúyeme en 3D el sistema solar», «arma en 3D la molécula de agua para séptimo»,
  «haz una escena 3D de un volcán». Se abre en su ventana y se arma sola, parte por parte, con la explicación abajo; se gira con
  el mouse o el dedo. Por voz: «siguiente parte», «parte anterior», «muéstralo todo», «deja de girar», «ármala de nuevo»,
  «muéstrales la escena en el celular» (QR) y «mis escenas 3D». La IA solo describe la escena (formas, colores y movimientos) y el
  dibujo lo hace la página de Jarvis: nada de lo que escribe la IA se ejecuta en el equipo. Antes de mostrarla, Jarvis revisa
  cada parte (que se vea, que no quede fuera de cámara, diminuta, gigante o del color del fondo) y, si algo falla, se la devuelve
  a la IA una vez para corregirla. «Muéstrame el cubo en 3D» sigue abriendo los sólidos de siempre.
- **Voz de Fish Audio**: Ajustes › Voz › Fish Audio (clave de fish.audio y, si quieres, el código de una voz en español de su
  biblioteca), o «usa la voz de Fish Audio». Usa el modelo gratis S2.1 Pro, que Fish anunció hasta el 30 de noviembre de 2026
  (ya lo ha extendido varias veces). Si se acaba o falla, Jarvis habla con la voz de Edge y avisa una vez; con «Usar el modelo
  de pago» sigue con Fish (unos 15 dólares por millón de letras).
- **«Sigo en eso»**: si la respuesta tarda, además del «A ver…» del principio, a los 6 segundos dice «Sigo en eso.» y a los 16
  «Está tardando más de lo normal, pero sigo.». En los trabajos largos que pides por voz, si a los 45 segundos lleva rato callado,
  dice «Sigo con…; te aviso cuando termine.». Se apaga con el ajuste «ack_still».

## Cinco funciones para el aula y el carro (v12.67)

- **Juegos de repaso para imprimir**: «haz una sopa de letras de la célula para sexto», «crucigrama del sistema solar», «juego de
  emparejar de la Independencia» o «juegos de repaso de fracciones» (los tres juntos). Sale un Word para el estudiante y otro aparte
  con las respuestas, en Documentos › Jarvis › Juegos de repaso. «… de lo que subí» saca las palabras del documento subido.
- **Mapas mentales y conceptuales**: «haz un mapa conceptual de la fotosíntesis para séptimo», «mapa mental del documento que subí»
  o el botón «Mapa conceptual» al subir un PDF o Word. Imagen y PDF, más la versión en blanco para que los estudiantes la completen.
- **Fluidez lectora**: sube el audio de un estudiante leyendo (grabado con el celular) y di «evalúa la lectura de Juan Pérez de 3A con
  este texto: …» (o sube también el texto), o toca «Evaluar lectura» en el audio. Da palabras por minuto, correctas por minuto,
  precisión, palabras omitidas, cambiadas y repetidas, y el nivel del grado. «¿Cómo va la fluidez de 3A?» muestra el avance del año
  y deja la tabla en Word. Referencia: el MEN (Todos a Aprender) solo publica cortes para 3° (óptimo 85-89) y 5° (115-124); para los
  demás grados se usa la tabla de niveles de la SEP. Jarvis no graba: solo analiza el audio que tú subes.
- **Cartas de recomendación**: «carta de recomendación para Ana Ruiz de 11A para la beca de la Universidad del Valle, destaca que
  lidera el club de robótica». Usa sus notas registradas y lo que digas; Word formal con fecha, firma y cargo. Para la firma, sube
  una foto de ella y di «guarda esta imagen como mi firma».
- **Pico y placa en Cali**: «mi placa es ABC123» una vez; Jarvis avisa en la mañana los días que aplica (lunes a viernes de 6:00 a. m.
  a 7:00 p. m., sin festivos; las motos no tienen). «¿Tengo pico y placa mañana?», «¿cuándo tengo pico y placa?», «ya pagué la tasa
  por congestión», «no me avises del pico y placa». La rotación de cada semestre se verifica en internet; si aún no la encuentra,
  lo dice.

## Seis funciones para el día a día (v12.66)

1. **Reclamos y derechos de petición.** «Haz un derecho de petición a la EPS Sura porque no me autorizan la resonancia»,
   «reclama a Claro porque me cobraron de más», «haz una tutela contra…» (borrador): Jarvis lo redacta en Word (Ley 1755
   de 2015) con lo que le contaste y deja [entre corchetes] lo que falta. «Ya radiqué el reclamo de Claro» → calcula el plazo
   de respuesta (15 días hábiles, sin festivos) y, si se vence sin respuesta, te avisa con el siguiente paso según el sector
   (Supersalud, SIC, Superservicios, Superfinanciera, Personería) · «me respondieron el reclamo de Claro» · «mis reclamos».
2. **Extracto bancario.** Sube el PDF y toca *Analizar extracto* (o «analiza mi extracto»): en qué se va la plata por
   categorías, cobros a revisar (cuota de manejo, seguros, intereses, suscripciones, cobros repetidos) y cuánto ahorrar.
3. **Plan para salir de deudas.** «Anota una deuda: tarjeta Éxito 3 millones al 2,1 % mensual, cuota de 250 mil» (también
   «28 % EA») · «mis deudas» · «plan para salir de deudas» (avalancha y bola de nieve: cuándo quedas libre y cuánto pagas
   de intereses; «abonando la prima de 2 millones», «con 300 mil extra al mes») · «ya pagué la deuda de la tarjeta Éxito».
4. **¿Esto es verdad?** Pega la cadena o la noticia («¿esto es verdad? …», «verifica esta noticia: …», «¿es cierto que…?»)
   o sube la captura: busca en internet y responde con veredicto (falso, engañoso, sin pruebas, cierto o no se pudo
   verificar), las fuentes y un mensaje corto para el grupo de la familia. Neutral en política.
5. **Exámenes de laboratorio.** Sube el resultado y toca *Explicar exámenes* (o «explícame estos exámenes»): cada valor en
   palabras sencillas con los rangos del mismo informe, lo que está fuera de rango y qué preguntarle al médico. No diagnostica.
6. **Inglés en vivo.** «Practiquemos inglés en vivo (nivel intermedio) sobre viajes»: la práctica de conversación de 12.21,
   pero hablando en la conversación en vivo; al terminar («terminemos la práctica»), el repaso de errores y palabras nuevas
   en Word. Sin «en vivo» sigue la práctica escrita de siempre.
- Arreglado: «250 mil» se leía como 250 millones en las cuentas de renta y deudas, y «4,5 millones» como 5.

## Nueve funciones nuevas (v12.65)

1. **¿Esto es una estafa?** Pega el mensaje o el enlace («¿esto es una estafa? Bancolombia: su cuenta…») o sube la captura y
   toca *¿Es una estafa?*. Veredicto (estafa, dudoso o parece seguro), las señales concretas y qué hacer (no responder, llamar
   al banco por su línea oficial, bloquear, denunciar en caivirtual.policia.gov.co). Sin IA, responde con las señales típicas.
2. **Evaluar exposiciones desde un video.** Sube el video (grabado con el celular) y di «evalúa esta exposición de Juan» o
   toca *Evaluar exposición*: Gemini lo ve y lo escucha y califica la rúbrica (dominio, claridad, expresión oral, lenguaje
   corporal, apoyo visual y tiempo), con lo que vio en cada criterio, nota sugerida y un comentario para el estudiante, en
   Word. Si subes también tu rúbrica (PDF o Word), usa la tuya. La nota final la pones tú. El video va a Google.
3. **Diagnóstico de inicio de año.** «Prepara el diagnóstico de matemáticas para séptimo» (preguntas por competencia con lo
   del grado anterior según los DBA, Word con la clave) · «abre el diagnóstico para 7A» (QR en el proyector; responden en el
   celular) · «cierra el diagnóstico»: qué domina el curso por competencia, quién necesita refuerzo y grupos que mezclan niveles.
4. **Revisor de contratos.** Sube el contrato (arriendo, crédito, plan de celular) y toca *Revisar contrato* o di «revisa este
   contrato»: qué es, lo que te compromete, lo riesgoso, la ley que aplica y qué negociar antes de firmar (no reemplaza a un abogado).
5. **Diplomas y menciones de honor.** «Haz los diplomas de los mejores de cada curso» (los primeros puestos por promedio, con
   empates; uno por página, horizontal) · «diploma para Sofía Gómez de 9A por su liderazgo».
6. **¿Debo declarar renta?** Con los topes oficiales en UVT del año gravable (2025: $49.799; 2026: $52.374): «¿debo
   declarar renta? gano 6 millones al mes», o sube el certificado de ingresos y retenciones y toca *¿Debo declarar renta?*.
   Dice si estás obligado, qué puedes restar y qué papeles reunir (orientación; consulta a un contador).
7. **Salidas pedagógicas.** «Planea una salida pedagógica al jardín botánico con 9A el 15 de marzo»: plan (antes, durante y
   después, con guía de observación), lista de chequeo según la Directiva Ministerial 55 de 2014 y una autorización por
   estudiante con su nombre · «Ana Ruiz entregó la autorización» · «¿quién no ha entregado la autorización?».
8. **Proyectos transversales.** «Formula el proyecto ambiental» (PRAE, educación sexual, democracia, tiempo libre, cátedra de
   la paz, movilidad segura, vida saludable; con su marco legal, cronograma de febrero a noviembre e indicadores) ·
   «evidencia del PRAE: jornada de reciclaje con sexto» · «informe final del proyecto ambiental».
9. **Cronograma de evaluaciones.** «Organiza los exámenes de las próximas dos semanas» (o «desde el 2 de febrero»): con tu
   horario, una por curso y asignatura, sin dos el mismo día por curso, máximo dos por día para ti, sin festivos; Word y aviso
   la víspera.

## Video con IA: aviso claro cuando NVIDIA no da acceso (v12.64)

- Muchas cuentas personales de NVIDIA reciben «404 page not found» al pedir videos a Cosmos3 Nano por programa: es una
  falla de NVIDIA (a la cuenta le falta el permiso «Public API Endpoints»), aunque la misma clave sirva para Kimi y la
  página del modelo funcione en el navegador. Antes Jarvis decía «el modelo no existe»; ahora explica qué pasa y abre la
  página de Cosmos3 Nano para crear el video ahí mientras NVIDIA lo arregla (y, si es para una película, descargarlo a la
  carpeta «clips» y decir «arma la película»).

## Videos cortos con IA, gratis (v12.63)

- **«Hazme un video de 5 segundos de un volcán en erupción»**, «un clip con IA de un colibrí volando», «un video realista
  de…»: Jarvis lo crea con **NVIDIA Cosmos3 Nano**, gratis, con la **misma clave de NVIDIA** de la sección IA (la de Kimi).
- **«Anima esta imagen»** / «convierte la imagen en video»: le da movimiento a la última imagen creada en el estudio o a la
  foto que subiste («anima esta imagen, que el agua se mueva»).
- 480p a 24 cuadros por segundo, de 1 a 10 segundos (5 si no dices cuánto); horizontal o vertical («para el celular»).
  Tarda unos minutos; queda en *Documentos › Jarvis › Videos › IA* y se abre solo.
- NVIDIA revisa el contenido y les pone su marca de agua invisible (SynthID). Los videos explicativos animados («hazme un
  video de 2 minutos que explique…») siguen igual.
- LongCat-Video no se puede usar en el computador (pide unos 80 GB de memoria de video) y en la nube es de pago.

## Imágenes: si uno no tiene cupo, prueba el siguiente (v12.62)

- Antes, si el proveedor de imágenes respondía «sin cupo» (pasa casi siempre con el **plan gratis de Gemini**, que no
  incluye crear imágenes), Jarvis se quedaba ahí: «se agotó la cuota o hay demasiadas peticiones».
- Ahora pasa solo al siguiente que tenga clave (Gemini → ChatGPT → SenseNova) y en el registro queda cuál no pudo y cuál
  la hizo. Si ninguno puede, dice cuál falló y por qué, y si no tienes clave de SenseNova te explica cómo sacarla gratis.
- Las fotos tuyas siguen sin ir a SenseNova en automático.

## Imágenes gratis con SenseNova (v12.61)

- Jarvis ya creaba imágenes con Gemini o ChatGPT; ahora también con **SenseNova U1.5** (de SenseTime), **gratis mientras
  dure su beta**, con la misma clave `sk-` de SenseNova de la sección IA. Funciona igual que siempre: «hazme una ilustración
  del ciclo del agua», «tres opciones de un afiche del día del idioma», «una imagen horizontal de la célula para proyectar»,
  y después «otra versión», «cámbiale el fondo a azul», «hazla vertical».
- *Ajustes › Imágenes para la clase › Quién crea las imágenes*: **SenseNova**, o **Automático** (Gemini, si no ChatGPT, y
  si no hay ninguna de esas, SenseNova).
- Sin marca de agua y en buena resolución (1536 px; 2048 px de ancho en horizontal).
- **Privacidad**: sus servidores están en China. En automático, Jarvis nunca le manda **una foto tuya** para editar (puede
  tener caras de estudiantes); solo si escoges SenseNova a propósito.

## SenseNova como IA (v12.60)

- Nuevo proveedor en *Ajustes › Inteligencia artificial*: **SenseNova** (de SenseTime), con el modelo
  `sensenova-6.8-flash`. Es gratis mientras dure su beta (unas 1.500 peticiones cada 5 horas) y puede ver imágenes.
- **Cómo conectarlo**: crea una cuenta en https://platform.sensenova.ai, verifica el correo, entra a *Console › API Keys*,
  crea una clave (empieza por `sk-`) y pégala en Ajustes › Inteligencia artificial › SenseNova. También sirve la variable
  `SENSENOVA_API_KEY`.
- Para lo corto (la voz) responde sin pensar, y para los trabajos largos piensa un poco. Entra en «compara las IA
  gratis».
- **Ojo**: sus servidores están en China y filtra algunos temas. Jarvis no lo usa de respaldo por su cuenta; no lo
  escojas para trabajar con datos de estudiantes.

## El panel y los Ajustes ya no se abren y se cierran solos (v12.59)

- **La causa**: al reiniciarse para actualizar, el Jarvis viejo se cerraba pero su motor de ventanas (Microsoft Edge
  WebView2) seguía vivo unos segundos con la carpeta de las ventanas tomada; si el Jarvis nuevo abría sus ventanas en ese
  momento, cada ventana (el panel, los Ajustes) se abría y se cerraba al instante.
- **El arreglo**: antes de abrir sus ventanas, Jarvis espera a que esos procesos terminen y, si se quedan colgados, los
  cierra (son del Jarvis anterior). Si aun así el panel se cae, Jarvis se reinicia solo una vez (no más de una vez cada 10
  minutos) y, si vuelve a pasar, lo abre en el navegador. Si los Ajustes se cierran solos al abrirse, se abren en el navegador.
- **Por voz**: «reiníciate», «abre los ajustes en el navegador», «abre el panel en el navegador». Sin panel, los ajustes
  siempre están en http://127.0.0.1:5000/ajustes.
- **En la conversación en vivo**: el «sí» a «¿instalo la versión…?» ahora sí instala la actualización (antes se volvía
  «actualiza todos mis programas»), un «sí» o «no» suelto ya no se traduce como otra orden, y Gemini ya no inventa la
  versión: sabe en cuál está.
- El .exe se reinicia bien a sí mismo (antes intentaba abrir jarvis.py).

## ¿Qué está sonando? y llamadas (v12.58)

- **«¿Qué canción está sonando?»** (o «¿cómo se llama esta canción?», «¿quién canta esta canción?»): Jarvis le pregunta a
  Windows qué se reproduce en el equipo (Spotify, YouTube en el navegador, el Reproductor multimedia, VLC…) y te dice el
  título, el artista y en qué app. No escucha el audio: una canción que suena fuera del computador no la puede reconocer.
- **«Llama a Juan»** (o «llámale a mi mamá», «llama al +57 300 123 4567»): busca el número en tu agenda de contactos, te
  pregunta «¿llamo a Juan (+57…)?» y, si dices que sí, la llamada sale de tu celular con **Enlace Móvil** de Windows. La
  primera vez Windows pregunta con qué app: elige Enlace Móvil y «usar siempre». Necesitas Enlace Móvil con el celular
  conectado y el contacto en *Ajustes › Cuentas y mensajes › Contactos* («Juan = +573001112233»).

## Revisión con frases reales (v12.57)

Pasé 75 frases de uso diario por Jarvis y corregí las que iban al lugar equivocado:

- «Ponme una alarma **para mañana** a las 6» ahora sí queda para mañana (antes, si lo decías de día, quedaba para hoy) y ya no
  se llama «para». También «pasado mañana».
- «¿Cuánto falta para el puente festivo?» responde con el próximo festivo (antes decía «no hay temporizadores»).
- «¿Qué me recomiendas ver en Netflix?» ya no abre el comprador de tiendas.
- «Eso no era lo que te pedí» ya no busca en la memoria: lo responde la IA.
- «Anota que gasté 15 mil en almuerzo» va a tus **gastos** (antes quedaba como nota) y «¿cuánto gasté este mes?» te responde.
- «Prepárame la clase de ecuaciones para noveno» hace el plan de clase; «¿cuántas horas de clase tengo hoy?» mira tu horario.
- Nuevas al instante: «sube el volumen al máximo», «volumen al mínimo», «¿cuánta memoria RAM estoy usando?», «léeme este
  texto», «pon el modo oscuro / claro» (Windows) y «tómame una foto» (cuenta tres segundos y la guarda en Fotos).
- La charla («te quiero, Jarvis», «eres muy lento», «estoy aburrido», «buenos días») va directo a la respuesta: una llamada a
  la IA en vez de dos, así que contesta antes.

## Más humano y más confiable (v12.56)

- **Voz colombiana por defecto**: Gonzalo (o Salomé) en lugar de Álvaro, de España. Si tenías la de España que venía por
  defecto, pasa sola a la colombiana una vez; puedes volver a escoger cualquiera. «Pon la voz colombiana» · «voz de mujer» /
  «voz de hombre».
- **Voz con emoción**: «usa la voz con emoción» activa la voz de Gemini (con tu clave) y el tono cambia según lo que dice:
  con alegría una buena noticia, con calma algo delicado, con ánimo si estás cansado, sereno un aviso urgente. Si se agota el
  cupo gratis, vuelve sola a la voz de siempre. «Vuelve a la voz normal».
- **Suena a persona**: las confirmaciones cambian («Listo, ya quedó», «Ya está», «Ahí está»…) y las listas se dicen como se
  hablan («llamar a mamá, luego pagar el internet, y por último calificar 7B»). En horario de trabajo sigue siendo concreto,
  pero ya no seco.
- **Nota cómo estás**: si lo que dices suena a cansancio, estrés, frustración, tristeza o alegría, responde primero como
  persona y luego ayuda. Si suena a crisis, responde con calidez y te recuerda la Línea 106 (salud mental) y el 123.
- **Respuestas verificadas**: si la pregunta depende de datos que cambian (quién ocupa un cargo, precios, resultados, lo de
  hoy), busca en internet antes de responder, dice de dónde lo sacó y, si no lo pudo confirmar, lo dice en vez de adivinar.
- Todo se ajusta en *Ajustes › Voz*.

## Más rápido y avisos al celular cuando no estás (v12.55)

- **Frases ya entendidas**: cuando la IA traduce una frase tuya a una orden y funciona, Jarvis la guarda; la próxima vez esa
  frase va directo, sin preguntarle a la IA (de segundos a milisegundos, y funciona aunque la IA esté apagada). Nunca guarda
  órdenes delicadas ni nada en modo privado. «¿Cuántas frases has aprendido?» · «olvida las frases aprendidas».
- **Al instante, sin la IA**: «pon música», «pon música relajante», «pon algo de salsa», «baja / sube el brillo», «apaga la
  pantalla», «manda un mensaje a mamá por WhatsApp diciendo que ya voy», «qué recordatorios tengo», «lee mis correos»,
  «cuántos perdieron en 9A», «habla más despacio / más rápido», «gracias», «buenas noches».
- **Avisos al celular solo cuando no estás**: lo proactivo, lo que necesita tu atención y tus recordatorios te llegan por
  Telegram (o WhatsApp) cuando llevas 10 minutos sin usar el computador ni hablarle a Jarvis; como mucho 10 al día (tus
  recordatorios no cuentan) y nada en las horas de silencio. «Avísame al celular cuando no esté» · «no me mandes avisos al
  celular» · «¿qué me mandaste al celular hoy?». Ajustes › Cuentas y mensajes.
- **Arreglado**: los avisos y el resumen escrito de la mañana ya no exigen tener activado «Controlar Jarvis desde el celular».

## Comisión de evaluación y orientación vocacional (v12.54)

- **Acta de la comisión de evaluación y promoción** (Decreto 1290): «prepara el acta de la comisión de evaluación de
  séptimo» (o «actas de las comisiones de evaluación» para todos tus grados). Con tus notas, el periodo actual, lo que
  falta para aprobar, las fallas y las recuperaciones arma los casos de desempeño bajo o en riesgo, verifica los compromisos
  del acta anterior, propone recomendaciones y compromisos con fecha y, en el último periodo, el concepto de promoción según
  tu SIEE (si lo guardaste). Word con asistentes, orden del día y firmas, en Documentos › Jarvis › Comisiones.
- **Orientación vocacional para once**: «abre el test vocacional para 11A» pone un QR en el proyector; cada estudiante
  responde 30 preguntas de intereses en su celular (unos 7 minutos) y ve su perfil al instante. «Cierra el test vocacional»,
  «resultados del test vocacional de 11A» y «orientación vocacional para Ana» (Word con carreras afines, qué hacer este año y
  rutas para estudiar en Colombia; becas y fechas, a consultar en las páginas oficiales). Es orientación, no diagnóstico.

## Colegio: convivencia, documentos, portafolio y reglas (v12.53)

- **Asistente de convivencia (Ley 1620 y Decreto 1965)**: «situación de convivencia: …» → tipo I, II o III sugerido, los
  pasos del protocolo, a quién informar, datos que faltan, el registro para firmar y la citación al acudiente (Word en
  Documentos › Jarvis › Convivencia). Usa tu manual de convivencia si lo guardaste. Si el relato sugiere riesgo para la vida
  o abuso, lo primero que dice es qué hacer ya (123, Línea 141 del ICBF, coordinación). La decisión es del comité.
- **Documentos del colegio con página**: sube el PEI, el SIEE o el manual y di «guárdalo como documento del colegio»; luego
  «¿qué dice el SIEE sobre las recuperaciones?» responde citando documento y página. No se mezclan con el material de clase.
- **Portafolio de evidencias** (Decreto 1278, Guía 31): «arma mi portafolio de evidencias» junta lo que hiciste con Jarvis en
  el año, lo organiza por competencias (académica, administrativa, comunitaria), escribe una reflexión por cada una y deja
  un Word con el índice y un ZIP con los archivos.
- **Reglas automáticas**: «si alguien saca menos de 3 en un quiz, prepárale un refuerzo y avísame», «si un estudiante falta 3
  veces seguidas, recuérdame llamar al acudiente», «cuando alguien saque 5, felicítalo». Los avisos se juntan (uno por tanda,
  no uno por estudiante). «¿Qué reglas tengo?», «borra la regla 2».
- La proyección de notas ya existía (10.2: «¿quiénes pueden perder el año en 7A?», «¿cuánto necesita Ana para aprobar?») y
  los planes de recuperación con carta al acudiente (8.8).

## Nuevas habilidades del mercado (v12.52)

- **Retroalimentación de escritura de toda la clase**: sube las redacciones (fotos, PDF o Word, varias a la vez) y di
  «retroalimenta estas redacciones» (o el botón «Retroalimentar escritura»). Cada estudiante recibe lo que hizo bien, qué
  mejorar y sus errores con la corrección; el grupo, los 3 errores más comunes y una mini-clase de 15 minutos. Todo en un Word.
- **«Piénsalo bien: …»** manda la pregunta a la IA de trabajos pesados (Kimi) y te responde cuando termine; **«Rápido: …»**
  responde en una o dos frases con la IA rápida.
- **Modo privado**: «modo privado» → no se guarda historial, diario ni costumbres; al salir («sal del modo privado») Jarvis
  olvida lo conversado. Se cierra solo tras una hora sin actividad.
- **Lo clave primero**: en las respuestas largas, la primera frase dice lo principal (y en el HUD va en negrita).
- **Infografías** gratis y con el texto exacto: «hazme una infografía sobre el ciclo del agua para quinto» (también oscura o
  sobria, o «conviértelo en infografía» con un documento subido). PNG y PDF en Documentos › Jarvis › Infografías.
- **Herramientas a tu medida**: «créame una herramienta para llevar el préstamo de calculadoras». Jarvis construye una
  mini-app que funciona sin internet y guarda sus datos en tu equipo; por seguridad no puede conectarse a ninguna parte.
  «Abre mis herramientas» para verlas.
- **Estilos**: «modo breve», «modo amable», «modo divertido», «modo formal» y «modo normal» (también en Ajustes › IA).
- El vigía de páginas (9.4) y el pódcast con dos voces (11.4) ya existían: siguen igual.

## Motor más estable y seguro (v12.51)

- **Techos de versión** (restricciones.txt): las librerías reciben sus correcciones, pero no un cambio de versión mayor que
  pueda romper Jarvis de un día para otro. Los usan la compilación del .exe, las pruebas, instalar.bat y la actualización.
- **Librerías revisadas antes de compilar**: si alguna no se instaló o no carga, la compilación se detiene en vez de
  publicar un .exe incompleto. El registro de cada compilación muestra las versiones exactas que lleva.
- **Conexión fijada**: al leer páginas de internet, Jarvis resuelve la dirección una sola vez, la revisa y se conecta justo
  a ella (con el certificado del nombre original). Una página ya no puede cambiar de dirección a última hora para entrar a
  tu red local («DNS rebinding»).

## Estudio de cine (v12.50)

- «Jarvis, crea una película de 8 escenas sobre el ciclo del agua para quinto»: la IA de trabajos pesados escribe el guion,
  una ficha fija de cada personaje y escenario (se copia igual en todas las escenas, así no cambian de cara ni de ropa) y las
  instrucciones de cada escena. Se abre una página con un botón «Copiar» por escena, para pegar en Google Flow o Meta Vibes.
- Los clips se descargan a la carpeta «clips» del proyecto (Documentos › Jarvis › Cine) con su número: escena 1, escena 2…
- «Arma la película»: Jarvis los une en orden a 1280×720, les pone su narración (si es más larga que el clip, congela el
  final), subtítulos en español y música suave si dejaste un .mp3 en la carpeta del proyecto. Todo en tu PC, gratis.
- Jarvis no maneja Flow ni Vibes (no tienen API gratis): tú pegas y descargas. «Abre las escenas de la película» vuelve a
  abrir la página.

## ¿Por qué tarda pensando? (v12.49)

- «Jarvis, ¿por qué tardas?» ahora cuenta cada consulta a la IA de la última respuesta: cuántas fueron (entender la orden,
  responder), cuánto tardó cada una, con qué modelo y si le mandé mucho texto.
- Si una IA rechaza un parámetro (por ejemplo «pensar poco»), Jarvis lo recuerda y no lo vuelve a mandar: antes perdía una
  petición completa en cada respuesta con esa IA.

## IteraCompute y respaldo entre las IA gratis (v12.48)

- Nuevo proveedor **IteraCompute (Qwen3.8 27B gratis)**: hasta 30 millones de tokens al mes, sin tarjeta. Clave en
  platform.iteracompute.com. Para lo corto, Qwen3.8 responde sin pensar (rápido); para lo largo, piensa poco.
- **IA de respaldo** (Ajustes › Inteligencia artificial): si tu IA se llena o se cae, Jarvis responde con otra que tenga clave
  (Gemini, NVIDIA o IteraCompute, en ese orden), sin que hagas nada.
- La comparación de velocidad ahora incluye IteraCompute junto a los modelos de NVIDIA. Los trabajos pesados, en «Automática»,
  usan Kimi en NVIDIA; si no hay su clave, Qwen3.8 en IteraCompute.
- Es un servicio nuevo y pequeño: por eso queda como una más de las gratis y no como la única.

## Modelos gratis de NVIDIA: compara y escoge (v12.47)

- Con la misma clave de NVIDIA hay varios modelos gratis (Kimi, Qwen, GLM, Llama…). En Ajustes › Inteligencia artificial, «Comparar
  velocidad» (o «Jarvis, compara los modelos de NVIDIA») les hace la misma pregunta y los ordena del más rápido al más lento.
- Junto a cada uno: «Para conversar» (queda como tu IA principal) o «Para trabajos pesados». Se puede conversar con un Qwen rápido y
  dejar Kimi para los documentos y planes.
- «Pensar poco» solo se le pide a Kimi; a los demás no, así no se pierde una petición en cada respuesta.

## Dos IA: la rápida para conversar y Kimi para los trabajos pesados (v12.46)

- Nuevo ajuste «IA para trabajos pesados» (Ajustes › Inteligencia artificial). En «Automática», si guardaste la clave de NVIDIA, los
  trabajos largos que Jarvis hace en segundo plano (documentos, planes de clase, guías, investigaciones, bancos de preguntas) los escribe
  Kimi K3.1 Pro; la conversación y las órdenes siguen con tu IA de siempre (Gemini), que responde en uno o dos segundos.
- Jarvis avisa en la campana «Este trabajo lo preparo con NVIDIA (kimi-k3.1-pro)…». Si Kimi falla, tarda demasiado o se llena el límite
  gratis, el trabajo lo termina tu IA de siempre y Kimi descansa unos minutos.

## Arreglo (v12.45)

- Al pulsar «Probar» y responder bien, «Ahora responde» se pone en verde de inmediato (antes podía seguir en rojo hasta un minuto
  por un error viejo, por ejemplo de cuando aún no había clave). Si la IA tarda más de 12 s en contestar una palabra, la prueba lo avisa.

## Kimi K3.1 Pro gratis con NVIDIA Build (v12.44)

- Nuevo proveedor en Ajustes › Inteligencia artificial: **NVIDIA Build (Kimi K3.1 Pro gratis)**. Se crea una cuenta en
  build.nvidia.com, se verifica el celular, en la página de Kimi K3.1 Pro se pulsa «Generate API Key» y la clave «nvapi-…» se pega en Jarvis.
  No hace falta LiteLLM ni ningún puente: Jarvis habla directo con NVIDIA.
- Kimi siempre piensa antes de responder: Jarvis le pide pensar poco, le deja espacio para pensar y no lee el razonamiento en voz alta.
- Límite gratuito: unas 40 peticiones por minuto; si se llena, Jarvis espera o usa tu IA de respaldo.
- También se puede poner la clave en el archivo .env como `NVIDIA_API_KEY=nvapi-…`.

## Arreglo (v12.43)

- «Optimice la IA local», «acelere su IA local», «mejore la velocidad de la IA local»: la prueba de velocidad también se pide de usted.

## Arreglo (v12.42)

- «Optimiza la IA local» ahora se entiende dicho de muchas formas («optimizar la IA local», «optimiza tu IA», «acelera el modelo
  local», «mejora la IA local», «haz la prueba de velocidad»…). Antes algunas llegaban a la IA de conversación, que podía responder
  «hecho» sin haber hecho nada; ahora además tiene prohibido decir que instaló, optimizó o configuró algo de Jarvis.

## IA local más rápida (v12.41)

- **Modelos de 2026** en la IA integrada: Qwen3.5 4B (recomendado para escribir), Gemma 4 E2B y E4B (también ven imágenes) y Qwen3.5 0.8B
  (mini, para equipos con muy poca memoria). Los modelos de antes siguen funcionando. Al instalar uno nuevo, Jarvis actualiza solo el
  motor llama.cpp si es anterior a junio de 2026.
- **Prueba de velocidad que se ajusta a tu PC** («Jarvis, optimiza la IA local» o Ajustes › IA › «Probar y ajustar», con tu permiso).
  Mide varias combinaciones y deja la más rápida: cuántos núcleos del procesador usar, el **adivinador MTP** de Gemma 4 (decodificación
  especulativa: escribe varias palabras por paso y la respuesta es la misma) y la **memoria comprimida** del contexto si tienes 8 GB o
  menos. Un cambio solo se queda si acelera al menos un 5 %. Si el motor no arranca con un ajuste, vuelve solo a lo normal.
- **Cerebro mini**: Qwen3.5 0.8B entiende las órdenes dichas a tu manera mientras la IA grande queda para conversar y escribir. Se prueba
  con frases del banco de comprensión y se deja encendido solo si acierta casi igual que la grande y responde más rápido. Si falla, contesta la grande.
- Cuánto acelera depende de cada equipo (procesador, memoria, tarjeta gráfica): por eso se mide en el tuyo y no se promete un número.

## Profesor particular y comprador inteligente (v12.40)

- **Tu profesor particular de lo que quieras.** «Quiero aprender inglés» (o guitarra, Excel, cocina…; «desde cero», «nivel B1», «20 minutos al día»): Jarvis arma un plan de 24 lecciones cortas.
  - «Dame la lección de hoy»: explicación corta, ejemplos y ejercicios que respondes uno por uno («pista», «no sé», «salir de la lección»). Si dices una orden corta en medio («sube el volumen»), se cumple sin romper la lección.
  - Lo que aprendes y lo que fallas queda en **tarjetas de repaso con repetición espaciada**: «repasa inglés» trae solo las que tocan hoy (lo que sabes vuelve cada vez más tarde; lo que fallas, mañana).
  - **«Practica inglés conmigo»** (también francés, portugués, alemán, italiano…): Jarvis conversa en el idioma, con frases para tu nivel, y si te equivocas agrega «Corrección: …» en español. Hablando funciona mejor con la voz en vivo; escribiendo también vale. «Termina la práctica».
  - Recordatorio diario (por defecto a las 7 de la noche; «recuérdame practicar inglés a las 6 de la tarde»), racha de días seguidos y «¿cómo voy en inglés?»: lecciones, racha, tarjetas dominadas y porcentaje de acierto.
- **Comprador inteligente.** «Quiero comprar un portátil de unos 2 millones para trabajar y ver películas», «ayúdame a escoger una nevera de 1,5 millones», «¿qué celular me recomiendas de 800 mil?»:
  - Busca en Alkosto, Ktronix, Éxito, Falabella y Mercado Libre, y **comprueba con código que el precio de cada producto está de verdad en su página** (igual que las citas de la v12.39). Lo que no se puede comprobar, o se pasa del presupuesto (más de 10 %), se descarta y queda anotado.
  - Te dice el más barato y el que más te conviene para tu uso, y deja en Word la tabla con precios, tiendas, enlaces, pros, contras, consejos de compra y «Cómo se comprobó».
  - **«Vigila el precio del 2»** (o «del recomendado», «del más barato»): lo revisa dos veces al día y te avisa si baja al menos 3 %. «¿Qué precios estás vigilando?», «deja de vigilar el precio del portátil».
  - «Quiero comprar leche» sigue siendo de la lista del mercado: el comparador solo entra si das un presupuesto, un uso o pides una recomendación.

## Más confiable: citas comprobadas, tareas que sobreviven y agenda (v12.39)

Ideas tomadas de Mark LVII (FatihMakes, CC BY-NC 4.0) y escritas desde cero para Jarvis; no se copió código.

- **Investigación que comprueba sus citas.** «Investiga a fondo X» ahora va por etapas: planea las búsquedas, lee las páginas, saca cada dato con las **palabras exactas** de su página, y un programa (no la IA) busca esas palabras en el texto guardado. Lo que no aparece, o lo que solo estaba en el resumen del buscador, se descarta. El informe se escribe solo con lo comprobado; las citas se renumeran y una que no apunta a nada queda como [?]. Al final, «Cómo se comprobó»: cuántos datos se verificaron, cuántos se descartaron y la cita textual de cada uno.
- **Con tiempo:** «investiga X durante 10 minutos» busca más (hasta 10 búsquedas y 16 fuentes) y hace rondas de repaso de lo que falta. Mientras, sigues hablando: «¿cómo va la investigación?», «ya, escribe lo que tengas».
- **Para más tarde:** «esta noche a las 2 investiga…», «mañana a las 6 haz un proyecto…», «el viernes a las 5 de la tarde investiga…». Solo investigaciones y proyectos. Si el equipo estaba apagado, se hace al volver si no pasaron más de 6 horas; si no, se salta y queda anotado. «Cancela la tarea programada 1».
- **Proyectos que sobreviven:** cada paso queda guardado. Si se acaba la cuota de la IA, el proyecto espera 5 minutos y sigue desde ese paso (hasta 6 veces). Si el equipo se reinicia, al volver sigue solo (si se cortó hace menos de 6 horas y lo que falta no envía nada ni toca tu PC; si no, pregunta). Un proyecto que se corta 3 veces se da por fallido en vez de reintentarse para siempre.
- **Lo de afuera son datos, no órdenes.** El texto de páginas, transcripciones de video y archivos subidos le llega a la IA marcado como datos, con la regla de no obedecer lo que pida. Las frases que intentan darle órdenes («ignora tus instrucciones…», «revela tu prompt», «envía tus contraseñas») se quitan antes y quedan anotadas en el registro (y en el informe, si era una investigación). Al leer páginas, Jarvis nunca entra a direcciones de tu red local ni de tu equipo (router, 192.168…, 127.0.0.1), ni siquiera tras una redirección.
- **Dice lo que comprobó.** Al abrir una aplicación, unos segundos después mira si apareció su ventana; si no, te lo dice en vez de dar por hecho que abrió. Si ya estaba abierta, la trae al frente en vez de abrir otra copia (menos los navegadores). Al cerrar, comprueba que se cerró (si sigue, probablemente te está preguntando si guardas). «Cerré a la fuerza» solo si de verdad ya no está.
- **Agenda y horas de silencio por voz.** «¿Qué tengo programado?» junta lo automático (reporte de la mañana, resumen semanal, semana lista, clase de mañana, resumen docente, respaldo…), las rutinas con hora, los proyectos que se repiten, las tareas para más tarde y las horas de silencio. «Pasa el reporte de la mañana a las 6:45», «cambia la clase de mañana a las 8 de la noche», «apaga el respaldo de notas». «No me hables sin que te pregunte entre las 11 de la noche y las 6 de la mañana»: en ese rato guarda los avisos que nadie pidió y te los cuenta luego; las alarmas, recordatorios, medicamentos y citas sí suenan, y si le hablas te contesta normal.

## Modo docente automático, para varios grados y cursos (v12.38)

- **Varios grados y varios cursos.** Jarvis reconoce el grado de cada curso («7A», «7-2», «Séptimo B», «11 Física»). Los cursos del mismo grado, materia y tema comparten un solo material: la semana lista y la clase de mañana hacen «Plan de clase 7A, 7B y 7C: Fracciones» en vez de tres iguales (y así caben más cursos en el límite de pasos). En el Drive docente, dentro de cada habilidad, una subcarpeta por curso («7A») o por grado («Grado 7°») cuando el material es de varios cursos del mismo grado.
- **Formatos del colegio.** Subes tu formato en Word al chat y dices «usa este formato para los planes de clase» (para todos), «… de séptimo» (para ese grado) o «… de 7A» (para ese curso). Lo que haga esa habilidad sale sobre el formato: encabezado, pie, logo, márgenes y estilos. Gana el más específico (curso, luego grado, luego general). «¿Qué formatos tengo?», «quita el formato de las rúbricas». Solo usa archivos que tú subes al chat.
- **Respaldo de notas y asistencia cada viernes.** Un Excel con una hoja por curso (actividades, promedio y faltas, con fórmulas) y un resumen por grado (promedio del curso, cuántos en riesgo, faltas). También: «haz el respaldo de notas».
- **Resumen docente del viernes.** Por grado y por curso: lo visto en la semana (del diario de clase), lo que sigue de la malla, las notas puestas y quién va en riesgo. En Word y un mensaje corto a tu WhatsApp (o al chat). También: «hazme el resumen docente de la semana».
- **La clase de mañana lista.** Domingo a jueves en la noche, con tu horario, prepara el plan de las clases del día siguiente que aún no tengan material (no repite lo que ya hizo la semana lista ni prepara para festivos o recesos). También: «prepárame las clases de mañana».
- **Cierre de periodo completo.** Después del consolidado, deja por aprobar los boletines de todos tus cursos y los planes de recuperación de los cursos con estudiantes en riesgo. Nada se envía a las familias sin que tú lo mandes.
- Todo se apaga o se cambia de hora en Ajustes › Aula y colegio. El catálogo docente ahora tiene 58 habilidades.

## El Drive docente lo arma y lo llena Jarvis (v12.37)

- **«Crea las carpetas docentes en Drive»**: Jarvis crea en tu Drive «Jarvis › Jarvis · Docente» con las 10 categorías y una carpeta por cada una de las 54 habilidades (los mismos nombres y números de la base de datos), más un índice en Excel. Si ya existen, no las duplica.
- **Cada material del colegio se guarda solo en su carpeta**: cuando una habilidad docente atiende tu frase (un quiz, los boletines, una rúbrica, el plan de recuperación…), Jarvis anota cuál fue, y el archivo que sale en los siguientes 15 minutos se sube a su carpeta. El índice se actualiza con cuántos archivos hay por habilidad y el enlace al último. Lo que haces en modo general no va ahí. Se apaga en Ajustes › Google › «Drive docente».
- **En el catálogo docente** («¿qué puedo hacer en modo docente?») cada habilidad tiene «📂 Formatos en Drive» (busca en tu Drive la carpeta de formatos con ese nombre y la abre en tu navegador) y, cuando ya existe, «📁 Lo que hizo Jarvis».
- Jarvis sigue usando solo el permiso «drive.file»: ve y toca únicamente los archivos y carpetas que él mismo creó, nada más de tu Drive.
- **Arreglo de la v12.36**: 9 habilidades del colegio (boletines, ensayo de clase, detector de copia, dificultad, juegos, seguimiento de recuperaciones, salón, calendario escolar y video animado) se cargaban después del filtro de modo y en modo general se colaban. Ahora el filtro se aplica al final de la carga y una prueba comprueba que no se escape ninguna.

## Dos roles bien separados, más rápido y la base de datos docente (v12.36)

- **Modo general ya no actúa como profesor.** Lo que se colaba: «hazme un examen de cultura general», «haz un quiz de películas», «hazme un taller de cocina», «crea una presentación sobre mi viaje» salían como material de clase (con grado, DBA, membrete del colegio y «notas para el docente»), «haz grupos con Ana, Luis…» buscaba tu lista de estudiantes, y la personalidad decía «tiempo libre del docente». Ahora, en modo general:
  - Las **34 habilidades que solo son del colegio** (lista, sorteos, boletines, Classroom, alertas, recuperaciones, Saber, práctica, tutor, clase en vivo…) no responden, **salvo que la frase hable del colegio**: un curso («7A», «séptimo»), «mis estudiantes», «la clase», «el periodo», «el colegio», el nombre de uno de tus cursos… Así, «crea un quiz para 7A» sigue funcionando aunque estés en modo general.
  - Un quiz, un taller o una rúbrica se hacen **para cualquier persona**: sin grado, sin DBA, sin membrete, sin guardarse en tu banco de preguntas, con la etiqueta MATERIAL; las presentaciones salen sin «para clase» ni pregunta para el salón.
  - La comprensión de lenguaje natural ya no ve ejemplos del colegio.
- **Más rápido al escribir:** si la comprensión ya vio que es una pregunta o una charla, la respuesta va directo (antes pasaba además por el enrutador: una llamada menos a la IA); ya no se piden «embeddings» a la nube en cada frase (una llamada de red menos); y una orden corta con «oye» o «porfa» delante («oye, sube el volumen») va directo a la regla, sin pasar por la IA. Las reglas en sí tardan unos 2 milisegundos.
- **Base de datos de habilidades docentes** (catalogo_docente.py): 54 habilidades en 10 categorías (planeación, material, en el salón, evaluación y notas, estudiantes y familias, Saber, práctica y tutoría, Classroom, gestión, inclusión), cada una con qué hace, las frases para pedirla, qué produce, qué necesita y desde qué versión. Las pruebas comprueban que **cada frase la atiende de verdad su habilidad**. Se ve en la página **«¿qué puedo hacer en modo docente?»** (con buscador y categorías; tocas una frase y se la manda a Jarvis), se consulta por voz («habilidades docentes de evaluación») y se exporta a Excel («exporta el catálogo docente», una hoja por categoría). En modo docente la comprensión de lenguaje natural la usa como ejemplos.
- Las pruebas ahora corren en modo docente salvo que digan lo contrario (antes dependían del día y la hora).

## «Transcribir audio no está disponible»: sí lo está (v12.35)

- Jarvis transcribe audios y videos desde la v12.23, pero solo lo «veía» cuando ya habías subido el archivo. Si decías «transcribe este video», «¿puedes procesar videos?» o «hazle subtítulos a mi video» sin haber subido nada, la orden caía en la IA, que no sabía que Jarvis puede y respondía que esa habilidad no estaba disponible.
- Ahora, sin nada subido, Jarvis responde que sí y cómo: súbelo con el clip del HUD (hasta 300 MB) o envíalo al bot de Telegram (hasta 20 MB) y di «transcríbelo», «saca el acta» o «hazle subtítulos». La IA (escrita y en vivo) también sabe que puede y tiene prohibido decir que no está disponible.
- **Nuevo: transcribir videos de YouTube** con el enlace: «transcribe el video https://youtu.be/…». Gemini ve el video y lo transcribe; queda en Word en la carpeta Transcripciones. En videos muy largos puede no alcanzar a escribirlo completo. («Resume este video …» sigue como antes.)

## Un solo Jarvis: la voz en vivo ya hace lo mismo que lo escrito (v12.34)

- **Por qué parecían «tres Jarvis».** Escrito (o por voz sin la conversación en vivo), tu frase pasa por las reglas y, si ninguna la reconoce, por la capa que entiende lenguaje natural. En la **conversación en vivo** (Gemini Live), Gemini decide si es una orden y se la pasa a Jarvis; pero si la frase que mandaba no calzaba exacto con una regla, Jarvis respondía «eso no es una orden: respóndela tú» sin intentar entenderla, y Gemini decía «no puedo». Además, las instrucciones de la voz en vivo solo le nombraban cosas del PC y del aula, así que para gastos, noticias, correos, documentos o proyectos ni siquiera lo intentaba.
- **Ahora:** en vivo, si ninguna regla reconoce la orden, se traduce igual que lo escrito antes de rendirse; y Gemini Live sabe todo lo que Jarvis hace y tiene prohibido decir «no puedo» sin haberle preguntado a Jarvis primero. Lo delicado (borrar, enviar, pagar…) no se hace solo: Gemini te pregunta y, si dices que sí, se hace.
- **Con la IA local** la comprensión ve menos ejemplos (18 en vez de unos 150) para que no se demore; entiende algo menos que Gemini, pero responde más rápido.

## Comprensión corregida con la prueba real (v12.33)

La primera prueba de comprensión con Gemini dio 58 % (23 de 40). Lo que se corrigió:
- **«Sin saldo» era en realidad «límite por minuto».** Gemini responde 429 «You exceeded your current quota… billing» cuando pasas el límite de peticiones; Jarvis lo leía como falta de saldo, lo decía así y no probaba otro modelo. Ahora es «cuota agotada»: prueba hasta 2 modelos más de tu cuenta y, en la prueba de comprensión, espera un minuto y repite. 5 de los 17 fallos eran esto.
- **La IA devolvía tu frase tal cual** («libera espacio en el disco», «la pantalla está muy oscura»): ahora se le pide la frase de la lista con su misma forma, con ejemplos, y si igual la devuelve sin traducir, lo intenta otra vez diciéndole que esa no la reconoce Jarvis.
- **Las preguntas sobre tus cosas son órdenes** («qué medicinas tomo» → «qué medicamentos tengo»), y los tiempos como «registré» ya no valen («me tomé un tinto de 3500» → «gasté 3500 en tinto»).
- **La IA ve mejores ejemplos:** 30 parecidos a tu frase y, de cada habilidad, el más parecido (antes, el primero).
- **La nota de la prueba es más justa:** acepta otras formas que Jarvis también hace («pausa Spotify», «modo casa», «respiración de 2 minutos»), no cuenta los errores de la IA como «no entendió» y va más despacio (unos 4 minutos las 40 frases) para no gastar tu cuota por minuto.

## Avisos por evento, proyectos que se repiten, consumo, privacidad y consejo de modelos (v12.32)

- **Avisos por evento** (además de los del PC): «cuando me llegue un correo de la coordinadora, avísame al celular» (revisa tu bandeja cada 5 minutos), «cuando aparezca una reunión nueva en el calendario, recuérdamela la víspera» (te avisa al aparecer y la víspera desde las 6 p. m.), «si el dólar pasa de 4.200, avísame» o «cuando el euro baje de 4.500» (dólar, euro, bitcoin y ethereum; avisa al cruzar el valor, no cada vez que lo mira). «Al celular» va por Telegram o, si no, por WhatsApp. «Mis avisos automáticos» los lista; «borra el aviso automático 2» quita uno. La primera revisión solo aprende lo que ya había: no te avisa de correos o eventos viejos.
- **Proyectos que se repiten solos:** «cada lunes a las 7, investiga los precios de la canasta familiar y hazme un informe» (también «todos los días a las 6 pm…», «cada mes…»). Lo planea una vez, te pide permiso, y luego lo corre a esa hora; desde la segunda vez agrega al informe «Frente a la vez anterior» (qué subió, qué bajó, qué es nuevo) y te lo manda al celular.
- **Contador de consumo de la IA:** «¿cuánto he usado la IA hoy?» (llamadas, tokens aproximados, por modelo, y cuántas veces dijo «saturado» o «sin cuota»). Cada proyecto muestra en el tablero cuánto gastó. Con un tope diario (ai_daily_limit en Ajustes) te avisa al llegar al 80 %. Es una cuenta aproximada de Jarvis, no la factura de Google.
- **Datos de estudiantes protegidos:** si algo que va a la nube trae nombres de las listas de tus cursos, salen como «Estudiante 1», «Estudiante 2»… y Jarvis vuelve a poner los nombres en la respuesta. Con privacy_local_first, si tienes IA local, eso ni siquiera sale de tu equipo. Se apaga con privacy_students.
- **Consejo de modelos:** «pregúntale al consejo: ¿me conviene comprar o arrendar?». La misma pregunta a varios modelos por separado (el principal, su modelo rápido, otras IA con clave y la IA local; hasta 4) y luego una síntesis: en qué coinciden, en qué no y qué recomendaría. Necesita al menos dos modelos.

## Noticias con fuente y proyectos al estilo «Computer» (v12.31)

- **Noticias con su fuente.** Cada noticia sale en el chat con el nombre del medio subrayado; al tocarlo se abre la noticia en tu navegador. En voz no se leen enlaces («… Lo cuenta El Tiempo»). Por Telegram, el enlace va a la vista. Sin IA, salen los titulares, también con su fuente.
- **Informe final que lo une todo.** Al terminar un proyecto de 2 o más pasos, Jarvis escribe un solo Word con resumen, una parte por tema, conclusiones y la lista de archivos.
- **Revisor antes de entregar.** Otro sub-agente compara el informe con lo que de verdad produjo cada paso y marca datos que no salen de las fuentes, cifras que no coinciden o partes del pedido sin responder. Lo que encuentre queda al final del informe y te lo dice al avisar.
- **El modelo que le va a cada paso:** el rápido para lo sencillo (recordatorios, correos, lo que subiste) y el potente para investigar, escribir, el informe y el revisor.
- **Editar por partes:** «cambia la parte 2 del informe: hazla más corta», «acorta las conclusiones del informe», «corrige el resumen del informe, …». Solo cambia esa parte y vuelve a armar el Word.
- **Tablero de proyectos** («abre el tablero de proyectos»): cada paso con su estado, cuánto lleva, con qué modelo, lo que encontró y su archivo; el informe con lo que marcó el revisor; botones para pausar, seguir, cancelar, rehacer un paso (y lo que dependía de él), abrir la carpeta y abrir el informe. Se actualiza solo.
- **Dos proyectos a la vez,** y «pausa el proyecto» / «sigue con el proyecto». Mientras trabajan puedes seguir hablándole de otras cosas.
- Se apagan en Ajustes: project_report y project_review.

## Conectar en 3 pasos: WhatsApp y correo (v12.30)

- **Una página para conectar sin buscar en Ajustes.** Di «ayúdame a conectar el WhatsApp», «conecta el correo» o «abre el asistente de conexiones», o pulsa **Conectar paso a paso** en la revisión de salud (antes decía «Ir al ajuste»).
- **WhatsApp (CallMeBot):** muestra el número del bot y un botón que abre WhatsApp con el mensaje de activación ya escrito; si WhatsApp está solo en el celular, trae un QR para escanear. Luego escribes tu número (con o sin +57: Jarvis lo arregla) y la clave que te manda el bot, y «Guardar y probar» te manda un WhatsApp de prueba. Si falla, te dice qué revisar.
- **Correo (contraseña de aplicación):** botones directos a la verificación en dos pasos y a las contraseñas de aplicación de Google; pegas las 16 letras (con o sin espacios) y «Guardar y probar» entra a tu correo antes de guardar: si no entra, no guarda y te dice por qué. Ya no hace falta «Conectar con Google» (que pide crear un proyecto en Google Cloud).
- Desde la página solo se abren esas páginas oficiales (WhatsApp, CallMeBot y tu cuenta de Google).

## Comprensión más fina y prueba de comprensión real (v12.29)

- **Lo conversacional, primero la IA.** Si tu frase suena a conversación («oye…», «es que…», «mira…», «resulta que…», «se me…», o es larga y no empieza como una orden), la IA la entiende ANTES de que las reglas la toquen; así una regla vieja ya no se la «roba». Si la IA dice que no es una orden, siguen las reglas como siempre. Las órdenes cortas y claras («sube el volumen», «abre Excel») siguen siendo instantáneas, sin IA. Cada frase pasa por la comprensión una sola vez.
- **Segundo intento.** Si la orden que sacó la IA no la reconoce ninguna regla, se lo dice y le pide otra con la forma de una frase de Jarvis (una vez, no más).
- **Botones para aclarar.** Cuando duda entre dos cosas, las opciones salen como botones en el chat del HUD; tócalas, o di «la primera», «la segunda» (vale 2 minutos; si dices otra cosa, la pregunta se olvida).
- **Prueba de comprensión con tu IA real:** di «haz la prueba de comprensión» (40 frases, unos 2 minutos) o «… completa» (las 150). Le pasa a tu IA frases dichas como habla la gente, **sin ejecutar nada**, y te deja en Documentos un archivo con lo que entendió en cada una, lo que se esperaba y el porcentaje de acierto (los fallos primero). Si se acaba la cuota de la IA, se corta y te dice hasta dónde llegó.
- Todas las habilidades de la guía tienen al menos un ejemplo que la IA puede usar. El banco de frases ahora vive en frasesnl.py (lo usan las pruebas y la prueba de comprensión).

## Historias, cuentos y textos en Word (v12.28)

- **«Redacta una historia en Word» ya funciona.** Antes Jarvis decía que no podía por tres razones: el generador de documentos solo aceptaba informes, circulares, actas, cartas y «documento» dicho con «en Word»; la regla que le impide a la IA decir que hizo cosas que no hizo la llevaba a responder «no puedo» cuando le pedías un archivo; y el texto para la IA siempre decía «eres un docente».
- Ahora entiende historias, cuentos, relatos, poemas, fábulas, leyendas, ensayos, discursos, crónicas, biografías, guiones, canciones, reflexiones, brindis y más, con «en Word», «de Word», «en un documento de Word», «y guárdalo en Word», «en PDF». Deja el archivo en la carpeta Documentos y, si es un texto creativo, también el texto en el chat para leerlo ya. En modo general, sin el membrete del colegio.
- **Sin decir Word** («escríbeme un poema para mi mamá», «redacta una historia»), lo escribe completo en el chat: la IA ya sabe que escribir textos sí lo puede hacer y que Jarvis sí crea archivos de Word.
- «Hazme un documento sobre el reciclaje» sale en Word aunque no digas el formato.

## Háblale como quieras: entiende lenguaje natural (v12.27)

- **Ya no hace falta decir la frase exacta.** Antes, si lo que decías no calzaba con una de sus reglas, la IA solo podía escoger entre unas 110 acciones y lo demás terminaba en una charla. Ahora, cuando ninguna regla reconoce tu frase, la IA la «traduce» a la orden de Jarvis que corresponde, con tus datos, y esa orden se hace por el camino de siempre. Ejemplos: «oye, no me dejes olvidar que mañana tengo que llevar el carro al taller temprano» → recordatorio; «lo del súper ayer fueron como 85 lucas» → gasto de $85.000 en mercado; «la pantalla está muy oscura» → brillo al 90; «me toca odontólogo el martes como a las 3» → cita.
- **La IA ve todo lo que Jarvis sabe hacer:** las frases más parecidas a la tuya y una de cada habilidad (en modo general, nada del colegio). Con el modelo rápido de tu cuenta tarda un segundo más o menos.
- **Pregunta antes de equivocarse:** si duda entre dos cosas te dice las dos órdenes completas para que elijas; si la orden traducida borra, apaga, envía o paga algo que no dijiste con esas palabras, o si la IA no está segura, te pide permiso primero. Las preguntas de saber («¿qué es…?», «¿por qué…?») y los saludos van directo a la IA, sin este paso.
- **Sin IA conectada** funciona como antes (solo frases fijas). Se apaga en Ajustes (nl_understand).
- **150 frases dichas como habla la gente** quedaron en las pruebas (frasesnl.py): cada una debe terminar en la habilidad correcta. Ahí se suma lo que anotes con «No era eso».
- **Arreglos que salieron al armar esa lista:** «apaga el ventilador» o «apaga la radio» ya no piden apagar el computador; «termina la concentración» ya no intenta cerrar un programa; «qué tan rápido está el internet» ya no responde sobre la velocidad de Jarvis; las citas, pagos y vencimientos entienden «el martes», «este viernes», «el próximo lunes».

## Jarvis para todo, no solo para el colegio (v12.26)

- **Modo general de verdad.** Sin horario guardado, Jarvis era «docente» las 24 horas. Ahora es docente solo entre semana de 6:30 a 1:30 (o según tu horario y el Wi-Fi del colegio, si los tienes); el resto del tiempo es tu asistente personal. Las búsquedas, los correos, las noticias y los planes ya no le dicen a la IA que eres «el asistente de un docente» cuando estás en modo general.
- **Frases que se iban por el lado equivocado:** «redacta un mensaje para el arrendador» ya no sale como felicitación de cumpleaños; «evalúa mi idea de negocio» ya no se toma como una operación matemática; «corrige este texto: …» en modo general corrige ortografía y redacción (y lo deja en el portapapeles) en vez de hacer una retroalimentación de estudiante; «pon una alarma a las 6» y «despiértame a las 5 y media» ya funcionan.
- **Una orden, varios pasos.** «Busca vuelos a Cartagena y luego hazme un presupuesto», «organiza mi fin de semana», «encárgate de la fiesta de mi hija», «prepárame la semana» (en modo general, con tu agenda y pendientes). Jarvis arma el plan, te lo dice y lo hace cuando apruebas. Pasos nuevos: hoja de Excel, correo (te pide permiso otra vez antes de enviarlo, con el nombre y la dirección), recordatorios y notas, y el último audio o video que subiste. Dentro de un proyecto solo se aceptan órdenes de recordar, anotar y listas: nada que borre, apague o envíe sin preguntarte.
- **«No era eso».** Debajo de cada respuesta del HUD hay un botón nuevo. Si Jarvis entendió mal, púlsalo: guarda la frase, quién la atendió y lo que respondió en un archivo de tu equipo (fallos.jsonl). Nada sale de tu PC. Di «abre el registro de fallos» para verlo y compártelo si quieres que lo corrija.
- **Te enseña lo que sabe hacer.** Si la IA tuvo que adivinar una orden y hay una habilidad con una frase casi igual, una vez al día te deja una tarjeta con la frase directa. Y el resumen de la mañana trae una «habilidad del día» que aún no te ha mostrado (en modo general, nada del colegio). Se apagan en Ajustes (phrase_tips, skill_of_day).

## Audios del celular, subtítulos y respaldo de modelos (v12.25)

- **Audios y videos por Telegram.** Reenvía al bot de Jarvis una nota de voz, un audio o un video y te devuelve el texto en el mismo chat. Si dura más de 3 minutos, te manda el acta en Word. Puedes escribir junto al archivo «transcribe», «acta» o «subtítulos», o pedirlo después. Tus notas de voz cortas (menos de 90 segundos, grabadas por ti y sin texto) siguen siendo órdenes, como siempre. Telegram solo deja a los bots descargar archivos de hasta 20 MB; los más grandes se suben con el clip del HUD.
- **Subtítulos (.srt).** Sube un audio o video con el clip y di «hazle subtítulos», o usa el botón nuevo de la tarjeta. Queda un archivo .srt en la carpeta Transcripciones, listo para YouTube, VLC o CapCut: máximo 2 líneas de 42 letras y 7 segundos por subtítulo. Con Gemini los tiempos son aproximados (pueden correrse uno o dos segundos); sin internet, si tienes Whisper instalado, son exactos.
- **Modelo saturado, también en videos e imágenes.** El resumen de videos de YouTube y la creación de imágenes ahora prueban otros modelos de tu cuenta cuando el elegido responde «saturado» o «sin cuota», sin cambiar tu elección en Ajustes.

## HUD que aparece completo al instante (v12.24)

- **La píldora ya no encoge la ventana** (Windows). Antes el HUD se reducía a 22 píxeles y, al abrirlo, la página tenía que redibujarse entera: en equipos lentos se veía vacío o «transparente» unos segundos. Ahora el HUD se desliza fuera de la pantalla por la derecha y la ventana se recorta a la franja de la píldora; al abrirlo solo se quita el recorte y vuelve a su sitio, con todo ya dibujado.
- **El reactor de la bandeja abre a la primera.** Con el HUD como píldora, un clic lo escondía del todo y había que hacer clic otra vez. Ahora, si está como píldora, lo abre. Además se trae al frente (sin quitarte el foco) y se pide un cuadro nuevo al volver de la bandeja.
- **La píldora insiste sola.** Si el ratón está encima y no se abrió (llegaste justo cuando se escondía, o se perdió el aviso), lo vuelve a pedir cada tercio de segundo; ya no hay que salir y volver a entrar ni hacer clic varias veces. Si la página y Jarvis no coinciden en si está escondido, se ponen al día.
- Al abrirse queda pegado al borde derecho, así el ratón queda sobre el HUD y no se vuelve a esconder a los 5 segundos.

## Audios y videos a texto, y tamaño de imágenes (v12.23)

- **Transcribir lo que subes con el clip**: una grabación de reunión, una nota de voz o un video (mp3, m4a, wav, ogg, opus, mp4, mov, mkv, webm… hasta 300 MB; se sube por partes).
  - Botón **«Acta: resumen y acuerdos»**: transcribe y arma un Word con Resumen, Acuerdos, Tareas (qué, quién, para cuándo), Pendientes y la transcripción completa.
  - Botón **«Solo transcribir»**: el texto completo, separando «Persona 1», «Persona 2» cuando hablan varios.
  - Por voz o escribiendo, con el archivo recién subido: «transcríbelo», «saca el acta de la reunión», «¿qué acordaron?».
  - Queda en Documentos Jarvis › Transcripciones.
  - La transcripción la hace Gemini con tu clave: el sonido viaja a Google en trozos de 5 minutos. Sin clave o sin internet se usa Whisper en tu equipo, si está instalado.
  - Solo trabaja con archivos que tú subes; Jarvis no graba nada.
- **Cambiar el tamaño de una imagen subida**: «déjala de 800 de ancho», «ponla de 600 de alto», «redimensiona a 1024 por 768», «déjala tamaño carné» (3×4 cm), «hazla cuadrada», «redúcela a la mitad». También hay botones en la tarjeta de la imagen.
  - Nunca la deforma: conserva la proporción, y los tamaños fijos recortan por el centro. Endereza las fotos del celular que vienen giradas. Avisa si al agrandarla puede verse borrosa.

## Video en el HUD, búsqueda por modos y pulsar para hablar (v12.22)

Tomado de lo que muestran los creadores recientes de asistentes tipo Jarvis, solo lo que al tuyo le faltaba.

- **Video dentro del HUD**: «pon el video de fracciones equivalentes» busca el primer resultado de YouTube y lo reproduce en el HUD; «pon el video https://youtu.be/…» pone ese; «quita el video», la ✕ o Esc lo cierran.
  - Mientras suena, el micrófono no escucha, para que el video no le dé órdenes (se puede apagar en Ajustes › Escucha). Si el HUD se cierra, el micrófono vuelve solo a los 40 segundos.
  - Si el dueño del video no permite verlo fuera de YouTube, usa «Abrir en el navegador». «pon X en YouTube» sigue abriendo el navegador, como antes.
- **Búsqueda por modos**: «busca el precio de un portátil Lenovo IdeaPad» responde con el rango de precios y la tienda de cada extremo, usando solo cifras que aparezcan en los resultados. «compara el iPhone 16 con el Galaxy S25» da la diferencia principal, lo fuerte de cada uno y cuál conviene.
- **Pulsar para hablar**: botón nuevo junto al micrófono. Mientras lo mantienes, lo que digas es una orden, sin decir «Jarvis»; al soltar deja de contar. Útil con ruido en el salón. Si Jarvis estaba hablando, se calla para oírte.
- **Reporte de la mañana aunque abras tarde**: ya existía a una hora fija (07:30); si a esa hora Jarvis estaba cerrado, se perdía. Ahora te lo da al abrir (una vez al día, hasta el mediodía). «dame el resumen de la mañana» lo repite cuando quieras.
- **Modelo saturado**: si el modelo de la nube que elegiste responde «saturado» o «sin cuota», Jarvis prueba hasta 2 modelos más de tu misma cuenta y recuerda 5 minutos cuál respondió. Tu elección en Ajustes no cambia. (Antes solo cambiaba de modelo cuando el elegido no existía.)
- Las habilidades propias en un solo archivo ya existían (Ajustes › Rutinas › Habilidades), así que no se duplicaron.

## HUD que se ve bien al abrirse y habilidades del día a día (v12.21)

**HUD y píldora**
- **Ya no sale transparente.** La «atenuación en reposo» bajaba el HUD al 42 % de opacidad a los 9 segundos, y al abrirse desde la píldora seguía así hasta mover el ratón dentro. Ahora no se atenúa si el HUD ya se esconde solo como píldora; sin píldora, baja solo al 80 % tras un minuto, y nunca con un menú abierto.
- **Se ve completo al abrirse.** El recorte con forma de píldora se quita antes de que la ventana crezca (antes quedaba recortada un instante y no se veía nada), y al cambiar de tamaño se obliga a redibujar.
- **Más liviano.** El medidor del micrófono recalculaba todo el HUD unas 8 veces por segundo, incluso escondido. Ahora solo toca el reactor y las barras, y nada mientras es píldora.
- La píldora es opaca y con borde más visible.

**Al instante, sin IA ni internet**
- Plata: IVA, descuentos, repartir una cuenta con propina, cuota de un préstamo, interés simple y compuesto, regla de tres. (Antes «¿cuánto es el IVA de 250000?» daba una respuesta sin sentido.)
- Calendario: «¿cuántos días hábiles faltan para el 15 de diciembre?», «festivos de diciembre», «¿cuántos festivos quedan este año?».
- Pausas activas y respiración guiadas por voz: «hazme una pausa activa», «respiración de 2 minutos», «termina la pausa».
- Códigos QR: «crea un QR de https://…», «crea un QR del wifi Casa con clave …» (quedan en Documentos Jarvis › QR).
- Inglés: «palabra del día en inglés» y «quiz de inglés» (50 palabras con ejemplo).

**Con internet o IA**
- Radio en vivo dentro de Jarvis: «pon la emisora Caracol», «pon una emisora de salsa», «sube la radio», «apaga la radio». Baja sola el volumen mientras Jarvis habla o te escucha. Usa el directorio abierto Radio Browser.
- Modo cocina: «modo cocina arroz con pollo», luego «siguiente paso», «repite», «paso anterior», «los ingredientes». Pone el temporizador solo cuando un paso tiene espera.
- Práctica de inglés: «practiquemos inglés». Responde en inglés con voz en inglés y te corrige en español.
- Cuentos narrados: «cuéntame un cuento de dragones para un niño de 6 años».

## Más rápido sin internet y habilidades al instante (v12.20)

**Cambio a la IA local cuando se cae el internet**
- Jarvis nota la caída en unos 8 segundos (antes, hasta un minuto): revisa cada 6 s, prueba varias conexiones a la vez y confirma el primer fallo al segundo y medio.
- Antes de cada pregunta a la nube hace una comprobación de milisegundos. Si el internet se acaba de caer, cambia ya a la IA de tu equipo, sin esperar a que la nube deje de responder.
- Al primer fallo de red deja la IA local cargada en memoria, para que la primera respuesta sin conexión no espere a que cargue el modelo. Mientras no haya internet, no se descarga.

**IA local más ágil**
- Se apaga el «pensar en voz alta» de modelos como qwen3 o deepseek-r1 (en Ollama y en la IA integrada). Era donde se iba casi todo el tiempo. Si un modelo no lo admite, Jarvis lo recuerda y le pregunta normal.
- En las preguntas se le manda menos contexto y solo los últimos 3 turnos, con el mismo comienzo fijo que el resto de órdenes (ya leído, no se relee).
- Empieza a hablar en la primera coma, sin esperar a que termine la frase.

**Respuestas al instante, sin IA (funcionan sin internet)**
- Hora en otra ciudad: «¿qué hora es en Tokio?» (antes respondía la hora local).
- Fechas: «¿cuántos días faltan para Navidad?», «¿qué día cae el 20 de diciembre?», «¿qué edad tengo si nací el 3 de mayo de 1985?», «¿cuánto falta para las 5 de la tarde?».
- Conversor: «convierte 5 millas a kilómetros», «¿cuánto son 80 grados Fahrenheit en Celsius?» (longitud, peso, volumen, temperatura, velocidad, tiempo, datos y área).
- Azar: «tira un dado», «dime un número al azar entre 1 y 50», «escoge entre pizza, sushi o tacos».
- «deletrea murciélago», «cuéntame un chiste», «dime un dato curioso», «dame una frase motivadora».
- «genera una contraseña segura»: sale solo en el chat. No se dice en voz alta ni queda en el registro o el historial.

**Habilidades nuevas con internet**
- «mide la velocidad de internet»: bajada, subida, latencia y para qué alcanza.
- «¿cuál es mi IP?»: la del equipo en tu red y la pública.
- «resume este video https://youtu.be/…»: Gemini ve el video y te da el resumen y las ideas clave (necesita la clave de Gemini).
- Traductor hablado: «¿cómo se dice buenos días en inglés?», «traduce al francés: …». Usa un pedido corto a la IA y lo dice con voz de ese idioma (14 idiomas).

## Comprobar la IA local (v12.19.1)

- Botón **«Comprobar IA local»** en la lista del botón de IA del HUD y en Ajustes › Inteligencia artificial › Si se cae el internet. Le hace una pregunta corta a la IA de tu equipo y te muestra, paso a paso, qué funciona y qué no:
  - Ollama: componente en Jarvis, Ollama instalado, encendido (si estaba cerrado lo enciende solo), modelo descargado y respuesta con su tiempo.
  - IA integrada: motor instalado, modelo descargado, encendido y respuesta.
- Comprueba la que responde ahora si es de tu equipo. Si no, la de «sin internet». En Ajustes comprueba la que tengas escogida en la lista, aunque no la hayas guardado.
- Por voz: «comprueba la IA local» o «¿la IA local está conectada?».

## Escoger la IA y Ollama sin abrirlo (v12.19)

- **Botón de IA en la cabecera del HUD**: muestra qué IA está respondiendo ahora (☁ en la nube, morado si es de tu equipo, rojo si no hay ninguna). Al tocarlo se abre la lista de todas tus IA:
  - **En la nube**: las que tienen clave puesta (Gemini, Claude, ChatGPT…).
  - **En tu equipo**: cada modelo de la IA integrada (.gguf) y cada modelo de Ollama que ya descargaste. Jarvis los lee del disco, así que salen aunque Ollama esté cerrado.
  - Toca una para **usarla ya**. El botón «☆ Sin internet» la deja **solo para cuando se caiga el internet**, sin cambiar la que responde ahora.
  - También está en el **Menú** (fila «IA») y en Ajustes › Inteligencia artificial › Si se cae el internet. Ese campo ahora es una lista con lo que tienes descargado, no un texto.
- **Sin internet se usa la IA que escogiste**. Antes, si estaba la IA integrada, siempre ganaba ella y no se podían usar los modelos de Ollama.
- **No hace falta abrir Ollama**: si está instalado y hace falta, Jarvis lo enciende solo, escondido y sin ventana. Lo hace al abrir Jarvis (si tu IA o la de respaldo es de Ollama), al caerse el internet y antes de cada pregunta.
- **Por voz**: «cambia a la IA qwen», «usa la IA local», «cambia a la IA Gemini» y «¿qué IA tengo descargadas?».

## Voz que se oye y va con el texto (v12.18.1)

- **Órdenes habladas sin voz**: con la clave de Gemini, lo que dices por voz va a la conversación en vivo. Mientras Jarvis hablaba, el micrófono le devolvía su propia voz desde los parlantes y Gemini creía que lo habías interrumpido: cortaba el audio y solo quedaba el texto. Ahora su voz no vuelve a Gemini.
  - Para cortarlo di «Jarvis, …» o «basta».
  - Si usas audífonos, actívalo en **Ajustes › Escucha › Uso audífonos** y también podrás interrumpirlo hablándole fuerte.
- **Texto al ritmo de la voz**: en vivo, la respuesta se va escribiendo a medida que suena, con un cursor, y queda completa al terminar. En la voz normal, la respuesta que está sonando se ilumina en el chat («🔊 hablando»).
- **La voz dice lo mismo que está escrito**: antes leía solo la primera línea. Ahora lee las primeras líneas (unas 3 o 4 frases, sin tablas, código ni rutas) y, si hay más, dice «El resto está en la pantalla».
- **Cambio de parlantes o audífonos**: la salida de audio se vuelve a abrir tras un rato en silencio y en cada conversación en vivo. Así suena por el dispositivo que tengas puesto ahora.
- Si la conversación en vivo responde sin audio, Jarvis dice la respuesta con la voz normal.

## HUD rediseñado (v12.18)

- **Cabecera limpia**: el estado (En espera, Escuchando, Pensando, Hablando) sale en una pastilla con luz de color. Arriba quedan solo 5 botones: **Menú**, avisos, tamaño, orbe y ocultar.
- **Menú nuevo** (botón «Menú» o **Ctrl+M**). Reúne todo lo que antes eran iconos sueltos:
  - Mi día, Documentos, Aplicaciones, Médico del PC, Guía y Salud de Jarvis, cada uno con su descripción.
  - Accesos rápidos: micrófono, no molestar, nueva charla y buscar orden.
  - Ajustes y Salir. «Salir» queda lejos de «Ocultar» para no cerrarlo por error.
  - Se cierra con Esc o haciendo clic afuera.
- **Bienvenida con accesos**: Clima, Pendientes, Mi día, Documento, Guía y Revisar PC, a un clic. Las sugerencias ya no salen repetidas abajo cuando el chat está vacío.
- **Conversación más clara**: las respuestas de Jarvis llevan una línea de luz a la izquierda y lo que tú dices sale a la derecha en otro color. Las pestañas son botones redondeados.
- **Panel «Hoy» en tarjetas**: lo que está por vencer se resalta en naranja y se corrigió la primera letra de color raro.
- **Barra de escritura**: brilla al escribir. El micrófono se enciende con un anillo cuando Jarvis escucha.
- **Línea de energía** arriba del HUD que se mueve mientras Jarvis escucha, piensa o habla.
- Funciona igual en la vista compacta, la expandida, la angosta y el aspecto Aurora. Si el equipo pide menos animaciones, se respetan.

## Ajustes rediseñados (v12.17)

- **Barra lateral por secciones** (Esencial, Voz y escucha, Inteligencia, Tu trabajo, Conexiones, Sistema) con íconos, en vez de 12 pestañas planas. Lo que estaba revuelto quedó en su lugar: **Aula y colegio** (horario, estudiantes, áreas, planeación, periodos, seguimiento), **Cuentas y mensajes** (Google, correo, Telegram, WhatsApp, Spotify, casa inteligente, clima), **Datos y copias** (copias de seguridad y la copia cifrada en Drive) y **Windows y celular**.
- **Resumen**: al abrir Ajustes ves cómo está todo (IA, micrófono, palabra de activación, voz, Google, correo, Telegram, copia en Drive, datos de estudiantes, HUD) con un porcentaje y lo que falta. Cada tarjeta te lleva directo al ajuste y lo resalta.
- **Cada grupo es una tarjeta**; el ajuste que cambias queda marcado hasta que guardes, y la **barra de guardado** aparece abajo solo cuando hay cambios (con «Descartar»).
- **Búsqueda** con conteo de resultados por sección en la barra lateral. Atajos: `Ctrl+K` buscar, `Ctrl+S` guardar, `Alt+↑/↓` cambiar de sección. Cada sección tiene su enlace (por ejemplo `/ajustes#cuentas`).
- La ventana se abre más grande (se ajusta a tu pantalla) y en ventanas angostas las secciones pasan arriba. Funciona con los dos estilos (clásico y aurora) y todos los colores.
- Los mensajes de Jarvis que dicen dónde está un ajuste («Ajustes › Cuentas y mensajes › Cuenta de Google», «Ajustes › Aula y colegio › Horario»…) ya apuntan a la sección nueva.

## La copia en Drive dice qué falta (v12.16.2)

- Sin la cuenta de Google conectada, la copia cifrada de cada noche (y todo lo que usa Drive, Calendar o Gmail) mostraba «'NoneType' object has no attribute 'call'». Ahora dice qué falta: conectar la cuenta en Ajustes › Memoria › Cuenta de Google, o volver a conectar para dar el permiso de Drive.

## Contraseña de aplicación de Gmail más tolerante (v12.16.1)

- Al pegar la contraseña de aplicación se colaban caracteres que no se ven (o un punto, guion o comillas) y Jarvis decía que tenía 17 caracteres. Ahora los quita solo: si quedan exactamente 16 letras, esa es.
- Si de verdad no es una contraseña de aplicación (por ejemplo tu clave normal, que suele tener números), el mensaje lo explica mejor.

## Guía, Telegram con archivos, compartir con la familia, resumen del mes, no molestar y autoprueba (v12.16)

- **Guía de lo que sé hacer** («abre la guía», «¿qué puedes hacer?» o el botón «?» del HUD expandido): casi 300 ejemplos por grupos (colegio, PC, Mi día, dinero, web, mensajes, casa…), con buscador y botón **Probar**. «¿Qué puedes hacer con el presupuesto?» responde con los ejemplos que coinciden.
- **Telegram recibe fotos y archivos**: manda a tu bot la foto de un recibo, un PDF o la foto de un taller. Si escribes una palabra al enviarlo («recibo», «audio», «revisa», «resume», «texto»), lo hago de una vez; si no, te pregunto qué hacer.
- **Cumpleaños de tus contactos de Google**: «importa los cumpleaños de mis contactos». La primera vez pulsa otra vez «Conectar con Google» en Ajustes (pide el permiso de ver contactos, solo lectura) y, si Google lo pide, activa la People API en tu proyecto.
- **Un solo inicio**: el panel «Hoy» del HUD expandido muestra ahora «Mi día» (la próxima toma con ✓, citas, vencimientos, cumpleaños, presupuesto y viaje) con botones a Mi día, Médico del PC, Documentos, Aplicaciones y la Guía.
- **Autoprueba**: «haz la autoprueba» (y en cada prueba completa) revisa en tu equipo, sin cambiar nada, lo que necesitan las funciones nuevas: selector de archivos, zoom de pantalla, tarjetas que apuntan a algo que ya no existe, librerías del generador, voz para audio, IA que lee fotos, batería, Telegram, permisos de Google y contactos de WhatsApp. El detalle sale en el panel de salud.
- **Compartir con la familia**: «mándale la lista del mercado a mi esposa», «compártele el menú a mi mamá», «avísale a mi hermana del cumpleaños de mamá». Jarvis te muestra el mensaje y solo lo envía por WhatsApp cuando dices «sí» (los contactos van en Ajustes › Integraciones).
- **Resumen del mes**: «resumen del mes» (o el día 1, solo): cuánto gastaste por categoría frente al presupuesto, cobros fijos, lo que se vencía, pastillas agotadas y lo que viene el mes siguiente.
- **No molestar inteligente**: en tu horario de clase, con la clase en vivo o en Zoom/Meet/Teams, los avisos no se dicen en voz alta: se guardan y te los cuento al terminar. Medicamentos, citas y alarmas llegan en silencio al HUD y al celular. «No me molestes por una hora», «no me molestes hasta las 4», «¿qué me perdí?», «ya puedes hablar». Se apaga en Ajustes › HUD.

## Mi día: vencimientos, recibos, medicamentos, citas, cumpleaños, presupuesto, menú, audio, médico del PC y viajes (v12.15)

Todo está también en la página **Mi día** («abre mi día» o el botón del calendario en el HUD expandido), y lo importante sale en el resumen de la mañana.

- **Vencimientos**: «el SOAT se vence el 15 de marzo», «la revisión técnico-mecánica se vence el…», «¿qué se me vence este mes?», «ya renové el SOAT». Aviso 30, 7 y 1 día antes (y por Telegram si lo tienes). **Renta**: «los últimos dígitos de mi cédula son 45» y luego «¿cuándo declaro renta?»: Jarvis busca tu fecha en el calendario de la DIAN de ese año.
- **Recibos por foto**: sube la foto (o el PDF) con el clip del HUD y pulsa **Registrar recibo**, o súbela en Mi día. Jarvis anota el valor, la fecha, el negocio y la categoría en tus gastos; si es un aparato, guarda la garantía con su vencimiento. «Exporta mis gastos del mes a Excel».
- **Medicamentos**: «recuérdame tomar losartán de 50 mg a las 8 de la mañana y a las 8 de la noche, tengo 30 pastillas», «recuérdame darle amoxicilina a mi hijo cada 8 horas desde las 6 por 7 días». Aviso a cada hora; «ya me la tomé» lo marca y descuenta. Si pasa una hora sin marcar, pregunta; cuando quedan pastillas para 5 días, avisa que compres. «Compré 30 pastillas de losartán».
- **Citas médicas**: «tengo cita con el odontólogo el 20 a las 3 de la tarde en la EPS». Aviso la víspera y el mismo día.
- **Cumpleaños**: «el cumpleaños de mi mamá es el 3 de mayo de 1965». Aviso 3 días antes y ese día; «escríbele un mensaje de cumpleaños a mi mamá» (lo envías tú), «ideas de regalo para Ana de 100 mil».
- **Presupuesto**: «mi presupuesto de comida es de 800 mil», «¿cómo voy con el presupuesto?». Aviso al 80 % y al 100 %. **Suscripciones**: «¿qué suscripciones tengo?» encuentra los cobros que se repiten y cuánto suman al año.
- **Menú y mercado**: «arma el menú de la semana para 3 personas» (lo ves en Mi día y lo que hay que comprar va a la lista del mercado), «¿qué cocino con arroz, pollo y tomate?».
- **Documentos en audio**: sube un PDF, Word o texto y pulsa **Convertir en audio** (o «convierte este PDF en audio», o «convierte en audio https://…»). Queda en la carpeta *Audios*, por partes. Con internet usa la voz de Edge; sin internet, Piper.
- **Médico del PC** («revisa mi PC», o el botón del chip en el HUD): disco, memoria, batería (y cuánto se ha desgastado), programas que arrancan con Windows (los apagas con un clic), antivirus, actualizaciones pendientes y días sin reiniciar. Cada problema trae su arreglo; lo que cambia algo pide tu permiso y nunca usa permisos de administrador.
- **Viajes**: «me voy a Cartagena del 20 al 24 de noviembre» arma la lista de maleta según el pronóstico del destino, «mi vuelo sale a las 6 de la mañana». Aviso de documentos dos días antes, check-in un día antes y hora de salir al aeropuerto; si es fuera del país, el cambio de moneda.

## Generador de documentos y Mis aplicaciones (v12.14)

**Generador de documentos** («abre el generador de documentos», o el botón del HUD expandido):
- Formatos **Word, PDF, Texto, Excel, PowerPoint y CSV**.
- Plantillas: documento libre, informe, guía de aprendizaje, taller, evaluación con hoja de respuestas, planeador de clase, rúbrica, circular para padres, acta, y **planilla de notas** y **lista de asistencia** del curso (estas dos sin IA, con la lista del Aula).
- Curso, asignatura, extensión (1, 2 o 5 páginas) y encabezado con tu nombre e institución.
- **Partir de un archivo** que subas a la página (PDF, Word, foto…): solo se lee ese archivo.
- **Vista previa** antes de guardar y cambios por partes («cambia la pregunta 3», «más corto»). El mismo borrador se puede guardar en Word y en PDF.
- **Historial** con Abrir, Carpeta, Proyectar y Drive. Los archivos quedan en la carpeta *Documentos*.
- Por voz: «hazme un acta en PDF de la reunión de padres», «redacta una circular en Word sobre la salida pedagógica». Los talleres, guías y evaluaciones por voz siguen como siempre.

**Mis aplicaciones** («abre mis aplicaciones», el botón del HUD expandido o Ajustes › Control del PC):
- Tarjetas con nombre, tipo (programa, web, carpeta o archivo), varias frases y la ruta; botones Probar/Abrir, Editar, Eliminar y «+».
- **Examinar…** abre el selector de Windows para escoger el programa o la carpeta, y **Agregar desde los programas encontrados** usa los del menú Inicio.
- Navegador por tarjeta (Brave, Chrome, Edge…), y «abre música en Chrome» lo cambia por esa vez.
- Avisa si una frase ya la usa otra tarjeta, si es muy corta o si es una orden que Jarvis ya conoce.
- **Grupos** («prepara la clase» abre Campus, PowerPoint y la carpeta del curso) y **horario** (Campus entre semana a las 6:50).
- **Probar una frase**: muestra qué haría Jarvis sin abrir nada.
- Las más usadas, y la ★ de cada tarjeta la pone como botón en el HUD.
- Tus atajos de texto (`nombre = destino`) pasaron solos a tarjetas; lo que escribas ahí también se vuelve tarjeta.

## El micrófono ya no se pausa sin querer desde la píldora (v12.13.2)

- **Causa**: al abrirse, la ventana pasaba un instante con el tamaño de la píldora mostrando el HUD apretado, y justo bajo el ratón quedaba el **botón del micrófono**. Un segundo clic (o doble clic) sobre la píldora lo pausaba, y como esa pausa se guarda, Jarvis dejaba de escucharte.
- Ahora, con tamaño de píldora, siempre se ve la píldora (aunque la página aún no lo sepa) y el botón del micrófono no responde en la píldora ni mientras la ventana cambia de tamaño.
- El registro dice desde dónde se pausó o activó el micrófono (botón del HUD, bandeja o enlace), y el HUD distingue «Micrófono en pausa · pulsa el botón del micrófono», «Activando el micrófono…» y «El micrófono falló».

## La píldora se abre al decir «Jarvis» y la escucha nunca la espera (v12.13.1)

- Al decir «Jarvis» (solo o con la orden de una vez), mientras piensa o cuando te responde, **Jarvis mismo abre la píldora**; antes dependía de la página del HUD y a veces no se abría.
- Mover o cambiar el tamaño de la ventana se hace aparte: la escucha pide abrir la píldora y sigue oyéndote al instante, aunque Windows tarde en mover la ventana.
- La píldora muestra si te puede oír: **punto azul** = te escucha; **gris** = micrófono en pausa; **rojo** = el micrófono falló (pasa el ratón para ver el detalle).
- Arreglado: un abrir y cerrar muy rápido podía dejar el HUD recortado en forma de óvalo.

## El HUD se esconde como píldora en el borde derecho (v12.13)

- Cuando no lo usas, el HUD se vuelve una **píldora delgada pegada al borde derecho** de la pantalla y deja libre el escritorio. Pasa el ratón por la píldora y se abre ahí mismo, a la misma altura.
- Se vuelve a esconder tras **5 segundos** sin usarlo. No se esconde mientras tengas el ratón encima del HUD, mientras escribes una orden, con la paleta (`Ctrl+K`) o los avisos abiertos, durante el dictado ni mientras Jarvis te escucha, piensa o te habla.
- Cuando dices «Jarvis» o te responde, se abre solo para que veas la respuesta. La píldora late más rápido mientras habla, se pone ámbar si algo espera tu aprobación y muestra un punto verde si llegó un mensaje.
- Por voz: «escóndete a la derecha» (ya), «no te escondas» (se queda fijo), «escóndete solo» (vuelve la píldora). En **Ajustes › HUD › Ventana flotante**: activar o desactivar y cuántos segundos espera (de 2 a 30).
- Jarvis solo lee dónde está el puntero para no esconderse debajo de él; nunca lo mueve.

## Recuperaciones, calendario escolar, QR que cambia, modo examen, coevaluación, copia, juegos y laboratorio de Python (v12.12)

- **Recuperaciones con seguimiento**: «¿quiénes deben recuperar?» (por debajo de 3,0 en el periodo). Al hacer los planes («haz los planes de recuperación de 7A»), cada estudiante queda en seguimiento con su fecha límite: «Ana Gómez entregó la recuperación», «Ana Gómez sacó 3,5 en la recuperación» (queda en sus notas), «¿cómo van las recuperaciones?». Jarvis avisa dos días antes, el día y si se venció.
- **Calendario escolar**: los festivos de Colombia calculados según la ley (no necesita internet). «¿Cuándo es el próximo festivo?», «¿mañana hay clase?», «semana de receso del 6 al 10 de octubre», «entrega de notas a coordinación el 20 de noviembre», «¿qué hay en el calendario escolar?». Avisa con tiempo, sale en el resumen de la mañana y, al agendar algo en un festivo o receso, te lo advierte.
- **Asistencia con QR que cambia cada 30 segundos**: «toma asistencia con QR». Cada estudiante marca desde su celular con su nombre y su PIN; el código que se manda por chat ya no sirve, y un celular marca a un solo estudiante. Los que llegan después de 15 minutos quedan como «tarde». «Cierra la asistencia» la guarda en el Aula.
- **Modo examen**: «modo examen 45 minutos». La práctica, los retos, las guías y los juegos se bloquean en los celulares y el proyector muestra solo el reloj. «Termina el examen».
- **Coevaluación por QR**: «abre la coevaluación de 9A». Cada estudiante valora a los de su grupo (los últimos grupos que armaste) con 4 criterios de 1 a 5; al cerrarla, el promedio queda como nota de «Ser» (con al menos 2 evaluaciones).
- **Detector de copia**: «¿hay copia en las entregas de 8A?», o sube varios trabajos con el clip y pulsa «Detectar copia». Compara fragmentos de texto o la estructura del código (cambiar el nombre de las variables no esconde la copia) e informa en Word cuánto se parecen y qué partes son iguales.
- **Juegos de matemáticas para imprimir**: «haz un bingo de fracciones para 7A» (un cartón por estudiante y la hoja del profe), «dominó de enteros», «parejas de potencias». Los ejercicios de aritmética se generan sin IA y siempre con respuestas correctas y distintas; para otros temas, la IA propone las parejas.
- **Laboratorio de Python en el celular**: «abre el laboratorio de Python para 8A, el reto es: …, la salida debe ser: …». Los estudiantes escriben y ejecutan su código en el celular (corre en su navegador, no en tu equipo; un ciclo infinito se corta solo) y ven si su salida es la del reto. «¿Cómo va el laboratorio?». Con tu «sí», Jarvis guarda Python en tu equipo (6 MB, verificado) para que funcione con el Wi-Fi del colegio aunque no tenga internet.
- **Dificultad medida**: «¿qué tan difíciles son mis preguntas de fracciones?» (fácil, media o difícil según lo que respondieron tus estudiantes en las evaluaciones con hoja), «haz un examen equilibrado de fracciones de 10 preguntas».

## Modo Código, dólar en vivo, IA local verificada y Jarvis sigue el contexto (v12.11)

- **Sigue el contexto del navegador**: «abre YouTube en Brave» lo abre en Brave (antes buscaba un programa llamado «youtube en el navegador brave»). Jarvis recuerda el navegador que abriste o usaste: después de «abre Brave», «abre Gmail», «busca recetas» o «pon música de… en YouTube» van a Brave. También «busca noticias en Chrome», «abre la página del colegio en Edge».
- **Sigue el contexto del Explorador**: con una ventana del Explorador abierta, «abre descargas», «abre documentos», «ve a escritorio» cambian de carpeta en esa misma ventana en vez de abrir otra.
- **Modo Código** (Tecnología e Informática): sube un archivo de código con el clip (.py, .js, .html, .css, .java, .c, .cpp, .ino, .php, .sql…) y pulsa «Revisar código» o «Ejercicios con este código», o escribe «revisa este código:» y debajo el código. Primero un analizador encuentra los errores de sintaxis reales con su línea (Python, JSON, HTML, llaves y paréntesis), sin ejecutar nada; después la IA explica qué hace, encuentra errores de lógica, sugiere mejoras y da el código corregido. Informe en Word en Documentos › Jarvis › Código. También «explícame este código», «corrige mi programa», «haz ejercicios con este código».
- **Dólar, euro y cripto en vivo**: «¿a cómo está el dólar?» (TRM oficial del día), «precio del euro», «¿cuánto vale el bitcoin?», «¿cuánto son 50 dólares en pesos?», «convierte 200 mil pesos a dólares». Y «gasté 50 dólares en un curso» queda en tus gastos en pesos con la TRM.
- **La IA local, verificada**: el motor, el modelo y su visión se comprueban con su huella SHA-256 publicada antes de usarlos; si no coincide, se borran.

## Control por voz del mouse con Windows (v12.10.1)

- «Jarvis, activa el control por voz» abre el **Acceso por voz** de Windows 11: tú manejas el mouse con la voz («mostrar números», «clic en 5», «doble clic en 5», «cuadrícula del mouse», «desplazar hacia abajo»). «Desactiva el control por voz» lo cierra. Jarvis no hace clic por su cuenta.

## Pestañas, carpetas y ventanas por voz (v12.10)

- **Pestañas del programa que nombres**: «cierra la pestaña del explorador», «cierra la pestaña de Chrome», «abre una pestaña nueva en el explorador», «siguiente pestaña de Edge». Jarvis pone ese programa al frente y actúa en él. Sin nombrar programa, actúa en la ventana del frente si tiene pestañas (navegador, Explorador, Terminal, Bloc de notas, VS Code); si es Word o Excel, va a tu navegador (así no cierra tu documento).
- **Explorador**: «sube una carpeta», «carpeta anterior», «nueva carpeta», «vista de detalles», «iconos grandes», «vista previa», «renombra», «propiedades».
- **La ventana del frente**: «guarda el archivo», «selecciona todo», «copia eso», «pega aquí», «imprime esto», «acerca», «aleja», «zoom normal», «pon la ventana a la izquierda/derecha», «pasa la ventana al otro monitor».
- **Windows**: «nuevo escritorio virtual», «siguiente escritorio», «cierra el escritorio virtual», «vista de tareas», «historial del portapapeles», «recorte de pantalla», «abre los emojis», «abre el explorador».
- Cada orden es un atajo de teclado fijo y conocido: Jarvis no teclea texto ni mueve el mouse por su cuenta. La IA también las conoce si lo pides con otras palabras.

## Las órdenes del PC, también dichas con otras palabras (v12.9.1)

- **Arreglado**: «¿puedes instalar VLC?», «quiero instalar VLC», «¿me puedes limpiar los temporales?», «mi PC está muy lento», «¿podrías apagar el bluetooth?» llegaban a la IA, que no sabía que Jarvis ya podía hacerlo y respondía «no puedo». Ahora se convierten en la orden, la IA conoce las habilidades nuevas (y las usa cuando lo pides con otras palabras) y nunca dice que no puede: sugiere la orden exacta.

## Dos modos: Docente y Asistente general, y Jarvis maneja el PC con órdenes del sistema (v12.9)

- **Modo Docente y modo Asistente general.** En automático, Jarvis es docente en tu jornada (según tu horario) o conectado al Wi-Fi del colegio, y asistente general el resto del tiempo; cambia sus instrucciones y lo muestra en el HUD (✎ docente, ◎ general; clic para cambiar). «Modo docente», «modo general», «modo automático». Ajustes › **Asistente**.
- **Disparadores** («cuando pase esto, haz aquello»): «cuando conecte el cargador, modo general», «cuando me conecte al wifi Colegio, modo docente», «cuando abra Excel, silencia las notificaciones», «cuando la batería esté al 15 %, activa el ahorro de batería», «cuando encienda el PC, dame el resumen de la mañana». Avisos de batería baja.
- **Programas** con winget, el instalador oficial de Windows: «instala VLC», «¿qué programas tienen actualización?», «actualiza todos mis programas», «desinstala Zoom». Siempre con tu «sí».
- **Mantenimiento**: «¿qué está poniendo lento el PC?», «cierra el que más consume», «limpia los temporales», «¿cuánto espacio tengo?», «¿qué programas arrancan con Windows?», «quita Spotify del inicio». Lo que cierra, borra o cambia pide tu «sí».
- **Energía y conexiones**: «plan de energía alto rendimiento», «activa el ahorro de batería», «apaga el bluetooth», «activa el wifi», «modo avión», «¿a qué wifi estoy conectado?», «conéctate al wifi Casa». La luz nocturna y la salida de audio las abre en su ajuste de Windows.
- **Concentración**: «modo concentración 40 minutos» silencia las notificaciones, minimiza (no cierra) lo que distrae y avisa al terminar. «Modo concentración» a secas sigue usando tu habilidad de siempre.
- **Gastos, pagos y listas**: «gasté 20 mil en almuerzo», «¿cuánto he gastado este mes?», «recuérdame pagar el internet el 15 de cada mes de 90 mil» (avisa dos días antes y el mismo día, también por Telegram), «agrega leche y pan a la lista del mercado», «ya compré leche». Funciona igual desde Telegram y entra en las copias de seguridad.
- **Casa inteligente** con Home Assistant: «enciende la luz de la sala», «apaga el ventilador», «luz del cuarto al 40 %».
- El **resumen de la mañana** suma los pagos que vencen, tus listas, la batería y el disco.
- Jarvis no mueve el mouse ni escribe por su cuenta: cada acción es una orden concreta del sistema.

## Boletines en PDF, IA local que ve, copia cifrada cada noche y panel de salud (v12.8)

- **Boletines del periodo para las familias**: «Jarvis, haz los boletines de 7A» (o el botón *Boletines del periodo* en el Aula). Un **PDF por estudiante**, con todas las asignaturas que le das: valoración por dimensión como en Zeti (Conocer, Hacer, Ser y Autoevaluación, con sus actividades), desempeño, fallas, cómo va el año y lo que le falta para aprobar, el observador y un comentario para la familia con recomendaciones para la casa. Además, un PDF de todo el curso para imprimir y los **mensajes para WhatsApp ya escritos**. El comentario lo redacta la IA solo con esos datos; sin IA, Jarvis lo escribe a partir de las notas, así que siempre salen. Nada se envía solo. También: «boletín de Ana Gómez de 7A», «boletines de todos los cursos».
- **La IA local ya ve imágenes**: «Jarvis, dale visión a la IA local» (o *Ajustes › IA › Jarvis local › Darle visión*). Sin internet puede revisar talleres en foto, leer la pizarra y describir lo que subas. Si tu modelo puede ver (Gemma 3 4B), baja solo su archivo de visión (unos 0,8 GB); si no, baja Qwen3 VL 4B, que escribe igual de bien y además ve. Las fotos se le pasan más pequeñas, para que responda antes. Pide tu «sí» antes de bajar nada.
- **Copia de seguridad cifrada cada noche en tu Drive**: pon una **clave de las copias** en *Ajustes › Acerca de › Copia cifrada cada noche* y, con tu cuenta de Google conectada, cada noche se sube a «Jarvis › Respaldos» una copia **cifrada entera** (nadie la abre sin tu clave, ni siquiera Google). Si el equipo estaba apagado a esa hora, se hace la siguiente vez que lo enciendas. En un equipo nuevo, *Traer de mi Drive…* con tu clave la recupera con todo, también la clave de las notas cifradas. «¿Cuándo fue la última copia en la nube?», «trae la copia de mi Drive».
- **Corregido**: al restaurar una copia no se ofrecían los datos de estudiantes cifrados (notas, cursos, observador…); ahora sí se pueden restaurar.
- **Panel de salud**: el nuevo botón del pulso en la barra del HUD, *Ajustes › Acerca de › Abrir el panel de salud* o «Jarvis, abre el panel de salud». En una sola pantalla, con nota de 0 a 100: la IA que responde, la IA local (si ve imágenes, si usa la tarjeta gráfica), voz y micrófono, internet, Google, copias de seguridad, datos de estudiantes, errores de la semana, el equipo (disco, memoria) y la versión, cada uno con su botón para arreglarlo. Desde ahí se lanza también la prueba completa.

## Vuelve el estilo clásico y la IA local más rápida (v12.7)

- **El HUD y toda la aplicación vuelven al estilo clásico** (el visor futurista de antes). Aurora queda como opción en *Ajustes › General › Estilo*. Además, en el clásico los errores de Jarvis ahora se distinguen con borde rojo.
- **La IA integrada responde más rápido**:
  - **Tarjeta gráfica**: en Windows se baja también la versión del motor que usa la tarjeta gráfica (Vulkan: Intel, AMD o NVIDIA); Jarvis mide las dos en tu equipo y deja la más rápida. Si la tarjeta falla, vuelve sola al procesador.
  - **No vuelve a leer lo mismo**: la parte fija de las instrucciones de Jarvis va primero y el motor reusa lo ya leído en cada pregunta (antes las releía completas); al encenderse, la deja leída de una vez.
  - **Lee menos**: con la IA local, el contexto del momento se resume y recuerda los 3 últimos turnos; las respuestas son más cortas.
  - Usa los núcleos reales del procesador y un solo turno a la vez con todo el contexto.
  - Si eliges «Jarvis local» como IA, queda encendida desde que abre Jarvis (no se apaga sola).

## Nuevo estilo «Aurora» e IA local integrada, sin Ollama (v12.6)

- **Estilo Aurora en todo Jarvis**: azul noche con brillo índigo, acento cian y degradado cian → violeta, tarjetas y burbujas redondeadas, botones en píldora y el botón de enviar con degradado. Tus mensajes van en burbuja de degradado; los de Jarvis, en tarjeta oscura con una barra cian a la izquierda (roja cuando es un error). Se aplica al HUD, Ajustes, Aula, proyector y las páginas del celular y del salón. Los colores de acento siguen funcionando. *Ajustes › General › Estilo*: «Aurora» o «Clásico» (el visor de antes).
- **IA local integrada («Jarvis local»)**: Jarvis descarga **una sola vez** el motor de IA llama.cpp (el mismo que usan Ollama y LM Studio por dentro) y un modelo a su carpeta, y lo enciende solo cuando hace falta: si se cae el internet o si eliges «Jarvis local» como IA. **No hay que instalar ni abrir Ollama**, y funciona también en la versión .exe.
  - Modelos: Qwen3 4B (recomendado, unos 2,5 GB, para equipos con 8 GB de RAM o más), Gemma 3 4B, Llama 3.2 3B y Gemma 3 1B (liviano, para 4 GB). Jarvis recomienda el que cabe en tu equipo.
  - Se apaga sola a los 20 minutos sin uso para liberar memoria; sin internet se enciende antes de que preguntes.
  - Para instalarla: *Ajustes › IA › Si se cae el internet › Instalar la IA integrada*, o en el proveedor «Jarvis local», o por voz: «instala la IA integrada». Siempre pide tu «sí» antes de descargar.

## Qué IA responde, a la vista (v12.5)

- **En el HUD, junto a «Aa», se ve qué IA está respondiendo**: «☁ Gemini» (la de la nube), «⌂ Local · llama3.2» (la de tu equipo, por ejemplo cuando no hay internet) o «✕ Sin IA». Al pasar el ratón dice el modelo y si hay IA de respaldo para cuando se caiga el internet; un clic abre los Ajustes. También en *Ajustes › IA › Ahora responde*, y por voz: «¿qué IA estás usando?».
- **«Si se cae el internet» ahora explica qué falta, pieza por pieza**, y ya no sale en rojo como si fuera un error: con internet, Jarvis funciona con la IA de la nube y esto es opcional. Te dice si Ollama no está instalado, si está instalado pero cerrado o si no tiene modelo, y si falta la voz Piper.
- **Botones para dejarlo listo** (siempre con tu «sí»): *Instalar Ollama*, *Abrir Ollama*, *Preparar la IA sin internet*, *Instalar el componente de Ollama* e *Instalar la voz sin internet* (ya no hay que ejecutar descargar_voz.py). Por voz: «instala la voz sin internet».

## Más seguro con las notas oficiales y los datos de los estudiantes (v12.4)

- **El mapa de errores se protege como las notas**: guarda nombres de estudiantes, así que ahora se cifra si tienes activado *Datos de estudiantes cifrados*, entra en las copias de seguridad y en la sincronización, y se restaura con lo demás.
- **Guardar en la plataforma solo con tu «sí»**: «guarda la planilla» ya no pulsa Guardar de una vez; te dice cuántas notas de cuántos estudiantes va a guardar y espera tu «sí» (por voz o en la bandeja).
- **No cambia notas que ya estaban**: al llenar la planilla, si un campo ya tenía otro valor en la plataforma, Jarvis no lo toca: te deja en la bandeja «Cambiar 3 notas que ya estaban» con cada cambio («Luis Rojas: 3,0 → 4,0») para que lo apruebes.
- **Instalar programas solo con tu «sí»**: «instala Ollama», «prepara la IA sin internet» (varios GB) e «instala la voz Kokoro» piden tu aprobación antes de descargar o instalar nada.

## Revisar y calificar un taller, corregido (v12.3)

- **«Califica el taller de Juan» ya no abre la cámara si acabas de subir la foto o el PDF**: revisa lo que subiste al chat (en los últimos 30 minutos). La cámara solo se usa si no subiste nada.
- **Talleres de varias páginas**: sube varias fotos juntas o el PDF del taller y pulsa **Revisar trabajo**: la IA revisa todas las páginas como un solo trabajo, con una sola nota, y dice la página de cada error («p. 2, punto 3»).
- **La tarjeta de revisión del HUD, completa**: escoges el **curso** y el **estudiante de la lista** (escribes «luis» y aparece «Luis Rojas»), la actividad y, si quieres, las **respuestas correctas** para que la nota sea más justa. El resultado aparece en la misma tarjeta (nota sugerida, aciertos, errores con su corrección) y puedes revisar otra vez.
- **Nunca se crea un estudiante que no está en la lista**: si el nombre no coincide, Jarvis te lo dice y no anota la nota sugerida.
- Las fotos del celular se revisan derechas, y las fotos JPG ya no fallan con la IA de Claude (se enviaban como si fueran PNG).

## Jarvis llena las plataformas y cerebro local (v12.2)

- **Jarvis pasa las notas a la plataforma por ti.** «Pasa las notas de 7A a Zeti» abre la plataforma en el navegador de Jarvis (el Edge o Chrome que ya tienes, con un perfil aparte que recuerda tu sesión). Entra tú con tu usuario (Jarvis **nunca** escribe ni ve contraseñas), abre la planilla y di «llénala».
  - Jarvis lee los campos de la página con su fila y su columna (también dentro de marcos), la IA decide qué dato va en cada uno y Jarvis **comprueba cada nota antes de escribirla**: que la fila sea la del estudiante que la IA dice y que el valor sea exactamente el de su seguimiento (actividad, definitiva o fallas). Lo que no cuadra no se escribe y te dice por qué.
  - Lo que llenó queda resaltado en amarillo; si un campo ya tenía otro valor y lo cambió, en naranja.
  - **No guarda nada por su cuenta**: revisas y dices «guarda la planilla» (o pulsas tú Guardar).
  - Para otra plataforma, pon su dirección en *Ajustes › Memoria › Otra plataforma de notas* o di «abre la plataforma https://…». «Cierra tu navegador» lo cierra.
- **Cerebro local: la mejor IA que cabe en tu equipo.** «¿Qué IA puedo usar sin internet?» revisa tu memoria, el disco libre y si tienes Ollama, y te dice si es posible y qué cabe (con 16 GB, un modelo de unos 12 mil millones de parámetros; con 8 GB, uno de 4 mil millones).
  - «Prepara la IA sin internet» descarga el mejor candidato y lo **prueba en tu equipo** con tareas de docente (un quiz en formato de datos, una cuenta y una explicación en español), midiendo la velocidad. Solo lo deja si responde bien y a más de 5 tokens por segundo; si no, prueba uno más liviano. Queda como la IA sin internet.
  - «Instala Ollama» lo instala con winget si no lo tienes.

## Más inteligente, veloz e interactivo (v12.1)

- **Cero silencio.** Si la IA va a tardar más de 0,7 s, Jarvis dice al instante una frase corta según lo que pediste («A ver…», «Calculo…», «Voy con eso…») y la respuesta entra encadenada. Esas frases quedan en la caché de la voz, así suenan sin esperar a internet. Si la respuesta llega rápido, no dice nada de más. *Ajustes › IA › Más ágil e inteligente*.
- **Espera a que termines.** Si la frase queda colgando («haz un quiz de… eh…», «pon un temporizador para la…»), Jarvis espera un momento (1,6 s por defecto) a que la completes, sin que repitas «Jarvis», y une las dos partes. Si no sigues, atiende lo que dijiste.
- **Varias órdenes en una frase.** «Pon un temporizador de 10 minutos, abre la pizarra y muéstrales el QR» son tres órdenes. Solo se parte la frase cuando cada trozo es una orden completa: «haz un quiz de suma y resta» o «crea un taller y pon 10 preguntas» siguen siendo un solo pedido, y los dictados y mensajes nunca se parten.
- **Dos cerebros.** Lo simple («¿cuánto es el 15 % de 240?», «¿quién escribió…?») lo contesta un modelo rápido de tu misma cuenta, y lo difícil («planea el periodo», «compara…») el potente. Si el rápido no está seguro, le pasa la pregunta al potente sin que lo notes. El modelo rápido se elige solo de tu lista de modelos (o lo pones en Ajustes; `off` lo apaga). Responde antes y gasta menos de tu clave.
- **Respuestas interactivas.** «¿Qué pasa si Juan saca 4 en el último periodo?», «simula el interés compuesto», «compárame…»: la respuesta llega como un panel en el HUD con deslizadores, resultados que se recalculan al moverlos (en verde o rojo según la meta), una tabla que se ordena y botones que lanzan órdenes. Las fórmulas se leen con un analizador propio: nunca se ejecuta código.
- **Voz local Kokoro (opcional).** «Instala la voz Kokoro» baja un modelo de voz más natural que Piper (unos 90 MB, voces Dora y Alex) y «mide las voces» compara en TU equipo cuánto tarda cada una y te dice cuál conviene. «Usa la voz Kokoro» la deja como voz; sin internet, si está instalada, Jarvis la usa antes que Piper. En la versión .exe no se puede instalar (usa la de Python).
- **Memoria que se ordena sola.** Cada noche (o al prender, si el equipo estaba apagado) Jarvis repasa lo que le dijiste y guarda en tu perfil lo duradero (tus cursos, cómo te gusta el material, lo que te funciona). Cada dato guarda la cita textual de dónde salió: si la cita no aparece de verdad en la conversación, no se guarda, y si contradice algo que ya sabía, te pregunta antes de cambiarlo. «¿Qué aprendiste de mí?», «ordena tu memoria», «olvida que…».

## Ocho habilidades nuevas para el salón (v12.0)

- **Videos animados estilo 3Blue1Brown.** «Jarvis, hazme un video de 2 minutos que explique el teorema de Pitágoras para noveno». La IA escribe el guion por escenas y Jarvis las anima él mismo (triángulos con sus cuadrados, gráficas que se dibujan, recta numérica, fracciones, pasos de álgebra que se transforman…), las narra con su voz y les pone subtítulos. Queda un MP4 en *Documentos › Jarvis › Videos* (con su .srt), listo para proyectar o mandar por WhatsApp; «muestra el QR del video» para verlo en el celular. Los pasos de álgebra se verifican con SymPy antes de grabarlos, y nunca se ejecuta código escrito por la IA (el motor de animación es propio, inspirado en Manim, y funciona sin instalar LaTeX). Sin internet usa la voz del equipo (Piper).
- **Revisar el procedimiento, no solo la respuesta.** Toma foto del desarrollo («revisa el procedimiento de Juan»), o sube la foto al chat y pulsa **Revisar procedimiento**. La IA transcribe cada renglón y SymPy comprueba cada paso contra el anterior: Jarvis dice en qué paso exacto se equivocó («en el paso 2 pasó el 4 restando: debía sumar 4») y cómo debía quedar, con un Word paso a paso (✔ / ✘). Cada revisión alimenta el **mapa de errores del curso** («¿cuál es el mapa de errores de 9A?» → «12 estudiantes fallan al despejar…») y «prepara el refuerzo del error más común de 9A» arma el taller justo para ese error.
- **Turno de noche.** «Activa el turno de noche» (o en *Ajustes › Memoria › Turno de noche*). Desde las 9 p. m. deja lista cada clase del día siguiente según tu horario y tu planeación anual o diario de clase (plan, evaluación corta y diapositivas, en *Documentos › Jarvis › Turno de noche*), califica las fotos de procedimientos que dejes en *Documentos › Jarvis › Por calificar › <curso>* y redacta los mensajes a padres de quien viene bajando. **Nada se guarda ni se envía sin tu aprobación**: las notas y los mensajes quedan en la bandeja hasta el mediodía. En la mañana: «Buenos días: te dejé lista la clase de 10A, califiqué 23 entregas y hay 2 cosas por aprobar». Deja el equipo encendido; si estaba apagado, lo hace temprano antes de tu primera clase. También: «haz el turno de noche ahora», «¿qué me dejaste listo?».
- **Pizarra inteligente en el proyector.** «Abre la pizarra». Escribes con el mouse o una tableta, o con tu celular como lápiz inalámbrico («usa el celular como lápiz»: escanea el QR con *tu* celular). **✨ Reconocer** (o «reconoce lo que escribí») pasa tu letra a fórmula bonita, verifica la cuenta («Ojo: da 5/4») o resuelve la ecuación, y grafica la función si escribiste una. Los estudiantes ven la pizarra en vivo en su celular («comparte la pizarra con los estudiantes») y al final «guarda la pizarra en PDF» la deja como apuntes en *Documentos › Jarvis › Pizarras*. Necesita la IA con visión para reconocer la letra.
- **Geometría en 3D y realidad aumentada.** «Muéstrales los sólidos en 3D en el celular»: con un QR, en el navegador del celular y sin instalar nada, ven el cubo, prismas, pirámides, cilindro, cono y esfera; los giran con el dedo, los cortan con un plano (la sección y su área), los despliegan (desarrollo plano para recortar) y miden (áreas, volumen, caras, vértices y aristas). **📷 Sobre mi pupitre** pone el sólido sobre la foto de su pupitre; en el computador del salón usa la cámara en vivo (los navegadores de los celulares solo permiten la cámara en vivo en páginas seguras, por eso allí se usa la foto).
- **Aventura matemática en el proyector.** «Lanza una aventura de ecuaciones para 8A»: una historia por capítulos (escapar de una nave, resolver un misterio…) donde cada puerta se abre con un problema del tema. Los celulares son los controles (se unen a un equipo con un QR), hay reloj, marcador en vivo, Jarvis narra cada capítulo y el final tiene podio. Las respuestas correctas se verifican con SymPy cuando se puede. «Siguiente capítulo», «¿qué equipo va ganando?», «termina la aventura».
- **Ensayar la clase con estudiantes simulados.** «Ensaya la clase de factorización con 9A»: Jarvis arma 4 o 5 estudiantes con los errores típicos de ese curso (del mapa de errores y de las notas; a la IA no le llegan nombres reales). Hablas como en el salón y ellos responden con voces distintas, preguntan y se equivocan como lo harían. «Termina el ensayo»: el informe con las confusiones que van a aparecer, cómo anticiparlas y las preguntas difíciles, en *Documentos › Jarvis › Ensayos de clase*.
- **Rostro holográfico.** «Muestra tu rostro» (o *Ajustes › HUD*): en lugar del reactor, un rostro que mueve la boca al ritmo de la voz, parpadea, mira hacia arriba cuando piensa y cambia de expresión según lo que dice. «Proyecta tu rostro en el proyector» lo muestra en grande, con subtítulos. «Vuelve al reactor» lo quita.

## Corrección: la 11.8 se deshacía sola al actualizar (v11.8.1)

- **Qué pasaba**: al prender el computador, Windows abre Jarvis dos veces casi al mismo tiempo (el inicio automático y el enlace de inicio). Las dos copias arrancaban a la vez (por eso salía «Atajo ocupado por otro programa: Ctrl+Alt+J») y cada arranque contaba para la protección de actualizaciones, que creía que la versión nueva fallaba y la deshacía, aunque funcionara.
- **Un solo Jarvis a la vez**: si se abre dos veces, la segunda copia le pasa la orden a la primera y se cierra, sin cerrar a la que está cargando.
- **La protección de actualizaciones ahora es exacta**: solo cuenta un arranque como fallido si el proceso se murió sin salir bien y antes de terminar de arrancar; cerrar, reiniciar o abrir dos veces ya no cuenta. Si una versión de verdad falla, el final del registro de ese arranque queda en el informe de errores, y esa versión no se vuelve a instalar sola de noche.
- Si la ventana del HUD se cierra sin pedir salir, Jarvis sigue funcionando (desde el icono de la bandeja o «mostrar panel») y queda anotado.

## HUD de alto impacto (v11.8)

- **El HUD cambia según el momento del día.** Arriba del panel «Hoy» aparece la tarjeta **Ahora**:
  - *antes de clase* («Prepárate»): la próxima clase, el tema de la semana según tu planeación anual y «Prepárame esto»;
  - *en clase*: el curso, el tiempo que falta y la **lista del curso**: un clic en un nombre para anotar participación, falla u observación, o ver su ficha;
  - *entre clases* y *después de clases*: lo que hay que atender, calificar hojas, notas a Zeti;
  - *en la noche* («Planear mañana»): las clases de mañana con su tema y un botón «Preparar» en cada una (el domingo, «Prepárame la semana»).
  - La cabecera ya no dice «EN ESPERA»: dice «EN CLASE · 7A · 12 MIN» o «10A EN 8 MIN». El chat vacío muestra un inicio con tu próxima clase y cuatro botones del momento.
- **Una sola bandeja**: aprobaciones y lo que necesita tu atención en un mismo lugar, con «Sí / No» y «Ocultar» (hasta mañana). Atajos: **Alt+B** para ir a la bandeja, **S** aprueba o abre, **N** rechaza u oculta, flechas para moverte. Las aprobaciones ya no salen repetidas, y en el HUD compacto el aviso ocupa una sola línea. Desde la campana también puedes aprobar.
- **Letra legible**: todo el HUD con letra más grande y más contraste, y tres tamaños: normal, grande y para proyectar (botón **Aa**, **Ctrl +** / **Ctrl −** o Ajustes › HUD). Además, el HUD **ya no se atenúa** en clase, con algo en la bandeja, con un temporizador o mientras Jarvis trabaja.
- **Respuestas de profesor de matemáticas**: las fórmulas se ven bien dibujadas (fracciones, raíces, exponentes, sistemas), las tablas salen con formato, y Jarvis dice las fórmulas en palabras al hablar («x al cuadrado más 3x»). Cada respuesta trae botones: **Proyectar**, **Word**, **Más corto**, **Oír** y **Graficar** (si hay una función como y = 2x + 1).
- **Proyectar con un clic**: cualquier respuesta o imagen va al proyector en letra gigante (con las fórmulas bien dibujadas). En el HUD ves «Proyectando: …» y con un clic lo quitas. Por voz: «proyecta eso», «pon la imagen en el proyector».
- **Paleta inteligente (Ctrl+K)**: primero lo que toca ahora y el curso que tienes (con el curso ya puesto: «exporta las notas de 7A para Zeti»), luego lo de mañana y lo que tienes por aprobar. Las órdenes que hay que completar se marcan con «…».
- **El orbe informa**: un anillo verde que se llena con el tiempo de la clase (rojo en los últimos 5 minutos) y el número de cosas en la bandeja.
- **Lo que hice hoy, con deshacer**: notas anotadas, observaciones, fallas, pendientes, aprobaciones y archivos creados, con el botón **Deshacer** cuando se puede (los archivos van a la carpeta «Papelera de Jarvis», no se borran). Por voz: «deshaz lo último», «¿qué hiciste hoy?». Esta lista se borra al cerrar Jarvis.

## Estudio de imágenes (v11.7)

- **Crea imágenes a partir de lo que pides**: «hazme una ilustración del ciclo del agua para quinto», «crea tres opciones de un afiche del día del idioma en acuarela», «dibújame un triángulo rectángulo para colorear», «genera una imagen horizontal de la célula animal para proyectar», «hazme un logo para el club de matemáticas».
- **Estilos**: ilustración (por defecto), caricatura, realista, acuarela, plano, 3D, para colorear (líneas negras, lista para imprimir), pixel art, boceto, diagrama y cómic. **Formato**: horizontal para proyectar o diapositivas, vertical para afiches y portadas, cuadrada para logos. **Varias opciones**: hasta 4 («tres opciones de…»).
- **Sigue trabajándola**: «otra versión», «cámbiale el fondo a azul», «quítale el texto», «conviértela en caricatura», «hazla horizontal», «imprímela» (en una hoja tamaño carta en PDF). La imagen aparece grande en el chat con esos botones y una casilla para pedir cambios.
- **Edita tus fotos**: sube una imagen al chat y pulsa «Editar con IA» («ponle un fondo de tablero verde»).
- La crean **Gemini o ChatGPT** con tu clave (Ajustes › Agente › Imágenes para la clase: «Automático», «Gemini» o «ChatGPT»). Con ChatGPT usa el modelo de imágenes más nuevo de tu cuenta (por ejemplo gpt-image-2). Crear imágenes puede tener costo según tu cuenta.
- Se guardan en Documentos › Jarvis › Imágenes.

## Leer los archivos que subes y convertirlos (v11.6)

- **Sube cualquier archivo al chat**: con el botón del clip, arrastrándolo al HUD o pegando una captura (Ctrl+V). Sirven imágenes, PDF, Word (.docx), Excel (.xlsx), CSV, PowerPoint (.pptx) y texto, hasta 18 MB, y varios a la vez. Cada uno aparece en el chat con su miniatura, lo que es y botones con lo que puedes hacer.
- **Pregúntale**: escribe en la tarjeta o dime «¿de qué trata este documento?», «resúmelo», «¿cuántas preguntas tiene?», «¿qué dice la foto que te subí?». Jarvis lee el texto (con el número de página o la hoja) y, si es una foto o un PDF escaneado, lo mira con la IA con visión.
- **Sacar el texto** de un PDF, una presentación o incluso de una foto o un escaneo («sácale el texto»), en un .txt.
- **Tabla a Excel**: «pasa la lista de esta foto a Excel» lee las tablas de una foto, un PDF o un Word y las deja en una hoja de cálculo (revisa los números si vienen de una foto).
- **Conversiones**: imágenes a PDF (varias en uno: «únelos en un solo PDF»), imagen a JPG, PNG o WEBP, «comprímela»; PDF a Word, a imágenes o a texto; unir PDF, «déjame solo las páginas 2 a 5», «gíralo»; Word, PowerPoint o Excel a PDF; Excel a CSV y CSV a Excel. Quedan en Documentos › Jarvis › Conversiones.
- Word, PowerPoint y Excel a PDF (y el PDF a Word con su diseño exacto) los hace tu Microsoft Office o, si no lo tienes, LibreOffice. Sin ninguno, el PDF a Word sale con el texto, editable.
- «Revisar trabajo» en la tarjeta de una foto la revisa como el trabajo de un estudiante, como antes al arrastrarla. «Hacer un quiz» arma un quiz con el contenido de un PDF o un Word.
- Jarvis solo trabaja con los archivos que tú subes al chat. Se guardan en tu equipo y se borran solos a los 7 días.

## Quiz desde un video de YouTube y libro guía del curso (v11.5)

- **Quiz desde YouTube:** «**haz un quiz de este video https://youtu.be/…**» (o «…de 10 preguntas…»). Jarvis lee los
  subtítulos del video y arma el quiz con el **minuto exacto** donde está cada respuesta, un resumen y una **guía de
  pausas** para verlo en clase (el minuto y la pregunta para el curso). Queda en Word y listo para «pásalo a Forms»,
  «a Kahoot» o «prepara las hojas de respuesta del quiz». Si el video no deja leer sus subtítulos: en YouTube «…más» ›
  «Mostrar transcripción», cópiala y di «**quiz del video:**» y pégala.
- **Libro guía:** en Ajustes › Memoria › Libro guía subes el PDF (o Word o texto) del libro de texto o del plan de
  área, con su asignatura. Al preparar talleres, quices, guías vivas o la planeación anual, Jarvis busca las páginas
  que hablan del tema y las usa como base, citando la página. «**Busca en el libro guía: teorema de Pitágoras**»,
  «¿qué libros guía tengo?». Solo usa lo que subes ahí; el texto se guarda en tu equipo (y en la copia de seguridad).
  Los PDF escaneados como imagen no traen texto: Jarvis te lo dice.

## Guía viva por QR y podcast de repaso (v11.4)

- **Guía viva:** «**haz una guía viva de funciones lineales para 9A**»: una guía interactiva para el celular (QR en el
  proyector) con explicación con un ejemplo cotidiano, ejemplo resuelto paso a paso, figura, un laboratorio para
  explorar, tarjetas para voltear y un mini quiz. El quiz se responde con nombre y PIN y **suma a la práctica y a la
  ruta de dominio** de cada uno. «**¿Quién ha leído la guía?**» (quién la terminó, % de aciertos y quién falta) y
  «cierra la guía».
- **Podcast de repaso:** «**haz un podcast de repaso de fracciones para 7A**»: un guion de unos 4 minutos donde Laura y
  Mateo conversan sobre el tema (pregunta curiosa, ejemplo cotidiano, un ejercicio en voz alta, el error típico y un
  reto), grabado con las voces de Edge en MP3. Los estudiantes lo escuchan con el QR (con el guion para leer) y el MP3
  queda en Documentos, Jarvis, Podcasts, para compartirlo por WhatsApp.

## Solucionario verificado con SymPy y laboratorio interactivo (v11.3)

- **Solucionario paso a paso verificado:** «**resuelve paso a paso: 2x + 3 = 7; x² − 5x + 6 = 0**» o «**haz el
  solucionario del taller**» (o del quiz). La IA escribe los pasos y Jarvis **comprueba cada resultado con SymPy**
  (ecuaciones, operaciones, simplificaciones, derivadas, integrales y sistemas). Si la IA se equivocó, corrige el
  resultado y rehace los pasos antes de que llegue al estudiante. El Word marca cada problema: ✔ verificado,
  ⚠ corregido o sin verificación automática (razonamientos, tablas). Las expresiones se leen con una lista cerrada de
  símbolos: nunca se ejecuta texto libre.
- **Laboratorio interactivo para el proyector:** «**abre el laboratorio de la parábola**». Con deslizadores: la parábola
  (vértice, discriminante y raíces), la recta (pendiente e interceptos), el círculo unitario (seno, coseno, tangente),
  la función seno (amplitud, período, desfase), el crecimiento exponencial, el teorema de Pitágoras con sus cuadrados,
  fracciones con pizzas, probabilidad con dados (lo que sale contra lo teórico) y áreas. Cada uno trae preguntas para
  hacerle al curso antes de mover los deslizadores. «¿Qué laboratorios hay?».

## Ruta de dominio y tarjetas de memoria con repaso espaciado (v11.2)

- **Ruta de dominio:** los temas del periodo, en el orden de tu planeación anual (o de la malla del periodo), son la
  ruta de cada estudiante. En la práctica del celular ve su ruta (✔ dominado, ▶ el que está trabajando, 🔒 lo que
  sigue) y **no avanza hasta dominar** cada tema: dominarlo es llegar al nivel avanzado y acertar dos seguidos a la
  primera. Lo que falló en evaluaciones sigue apareciendo como repaso. «**¿Cómo va la ruta de 7A?**» te dice cuántos
  dominan cada tema y abre el mapa de la ruta (estudiantes × temas).
- **Tarjetas de memoria:** «**haz tarjetas de fracciones para 7A**» o «**haz las tarjetas de la ruta de 7A**». En la
  práctica aparece «Repasar tarjetas»: si la sabía, la tarjeta vuelve en 1, 3, 7, 14 y 30 días; si no, mañana (repaso
  espaciado). «**¿Cómo van las tarjetas de 7A?**» y «**exporta las tarjetas de 7A a Anki**» (o a Quizlet).

## Entregas de programación revisadas por la IA y el reto matemático de la semana (v11.1)

**Entregas de programación (Tecnología e Informática).** «**Recibe los programas de 8A, la tarea es: un programa que
diga si un número es par**»: en el proyector sale un QR; cada estudiante entra con su nombre y su PIN (el mismo de la
práctica), escoge el lenguaje (Python, pseudocódigo/PSeInt, JavaScript…) y **pega su código** o **le toma foto** a su
diagrama de flujo o a su programa en Scratch. Al momento recibe qué está bien, qué mejorar y una pista, **sin la
solución** (si la IA intenta dársela, Jarvis la cambia por una pista), y puede mejorarlo hasta 3 veces. **Jarvis nunca
ejecuta el código**: lo lee. La nota sugerida (1,0 a 5,0) solo la ves tú: «**¿cómo van las entregas?**», «**cierra las
entregas**» y «**anota las entregas**» (la mejor de cada estudiante, en Hacer de Tecnología, con tu «sí»).

**Reto de la semana.** «**Lanza el reto de la semana para 7A**» (o «…sobre fracciones»): tres problemas de opción
múltiple, **bronce, plata y oro**, en el celular por QR (nombre y PIN). Puntos: 1, 2 y 3 (la mitad con el segundo
intento), +1 al primero en resolver todo y +1 por racha desde la tercera semana seguida. **Insignias**: 🥇 Oro,
💯 Perfecto, ⚡ Primero, 🔥 Racha 3 y 5, 📈 Mejora. «**Cierra el reto**» suma la semana y dice el podio; «**muestra el
ranking de 7A**» lo abre en grande para el proyector (se actualiza solo).

## Evaluaciones en versiones A, B, C, D y material con gráficas y figuras (v11.0)

**Versiones.** «**Prepara las hojas de respuesta del quiz para 7A en 4 versiones**» (o «…con versiones»; también 2 o
3): del mismo quiz salen versiones con las preguntas y las opciones en otro orden. Recibes un Word con el cuadernillo
de cada versión y, al final, la tabla de claves por versión; y el PDF de hojas de respuesta, cada una con su
**VERSIÓN** bien visible y repartidas en el orden de la lista (los vecinos quedan con versiones distintas), más una en
blanco por versión. Al tomar la foto, Jarvis reconoce la versión sola, califica con su clave y te dice las preguntas
malas con la numeración de su cuadernillo; el análisis de la evaluación y el refuerzo salen unificados, en el orden
original.

**Gráficas y figuras.** Los quices, talleres y preguntas tipo Saber traen, cuando ayuda, su figura dibujada en el
Word: gráficas de funciones (una o dos), puntos y polígonos en el plano cartesiano, triángulos con lados, ángulos y
ángulo recto (para trigonometría), círculos, rectángulos, diagramas de barras y de torta. Se dibujan en tu equipo,
sin internet; también aparecen en los cuadernillos por versiones.

## Más HUD: línea del día, mapa del curso, modo clase, barra del año y avisos con botones (v10.9)

- **Línea del día:** tus clases de hoy en una franja; la que estás dando se va llenando y, al tocar una, salen sus
  botones: preparar, empezar la clase, asistencia, ticket de salida, práctica y calificar hojas.
- **Mapa del curso:** al tocar un curso en la tarjeta Cursos, una cuadrícula estudiantes × actividades coloreada por
  desempeño (S, A, B, Bj) con la Val de cada uno, los más bajos arriba; las actividades con el color de su dimensión.
  Tocar un nombre abre su ficha; botones para «en riesgo» y la planilla de Zeti.
- **Modo clase:** mientras conduces una clase o hay un QR activo (ticket, práctica, calificación), arriba aparece la
  tarjeta «En clase» con el momento, una cuenta regresiva grande y cuántos han respondido o escaneado.
- **Barra del año:** en qué semana y periodo vas, si vas al día con la planeación y cuántos días faltan para el cierre.
- **Avisos con botones:** cada aprobación nueva sale como notificación con «Sí», «No» y «Ver»; las alertas
  importantes también, con «Ver».

## El año escolar planeado solo (v10.8)

- «**Planea mi año**»: la planeación de **todo el año** de cada curso y asignatura (por ejemplo 7A Matemáticas,
  7A Tecnología e Informática, 10A Trigonometría), semana a semana, con el tema, el **DBA o estándar del MEN** y la
  evaluación de cada semana, repartida en los periodos con sus pesos (14, 13 y 13 semanas en un año de 40). Si pegas
  el **plan de área** de tu institución, respeta sus temas y su orden. Queda en Word, en Documentos, Jarvis,
  Planeación anual. También uno solo: «haz la planeación anual de 10A».
- La planeación del periodo en curso **pasa sola a tu diario de clase**: la usan «¿qué temas me faltan?» y la
  **semana lista del domingo**, y cambia sola cuando pasas de periodo.
- «**¿Cómo voy con la planeación de 7A?**» (o «¿qué me toca esta semana?»): el tema de esta semana y si vas al día,
  adelantado o atrasado, comparando con lo que anotas en el diario de clase. Si vas atrasado 2 temas o más, aparece
  en «¿qué necesita mi atención?».
- «**Reajusta la planeación de 7A**»: reorganiza los temas que faltan en las semanas que quedan, priorizando lo
  esencial, y sugiere qué dejar como trabajo autónomo.
- En Ajustes › Memoria › Planeación del año: el primer día de clases, las semanas del año y el plan de área.

## Tutor personal para cada estudiante (v10.7)

- «**Activa la práctica de 7A**»: en el proyector aparece un código QR. Cada estudiante lo escanea con su celular (en
  la wifi del colegio), escoge su nombre y crea un PIN de 4 números la primera vez.
- Practica **lo que a él le cuesta**: lo que falló en las evaluaciones con hoja de respuestas, su competencia Saber
  más floja, sus notas bajas o el tema de la clase. Los ejercicios **suben o bajan de nivel** solos (dos aciertos
  seguidos: sube; dos fallos: baja).
- Si se equivoca recibe una **pista que no da la respuesta** y vuelve a intentar; a la tercera, la explicación paso a
  paso. Puede **preguntarle al tutor**, que lo guía con preguntas sin decirle la opción correcta.
- Tú ves el avance: «**¿quién ha practicado en 7A?**» (y el tablero con ejercicios, % a la primera, días y nivel por
  tema). «**Anota la práctica de 7A**» propone la nota de práctica en **Hacer** (acertar a la primera = 1 punto, con
  pista = ½; la meta para el 5,0 se ajusta en Ajustes), solo con tu «sí». «Borra el PIN de Juan de 7A» si lo olvida.
- Sin la IA, el tutor usa las preguntas de tu banco.

## Programa Saber 11 y Saber 9 (v10.6)

- «**Haz un simulacro Saber de 20 preguntas para 11A**»: preguntas tipo ICFES con contexto, repartidas entre las
  competencias de Matemáticas (Saber 11: interpretación y representación, formulación y ejecución, argumentación;
  Saber 9 para 6° a 9°: comunicación/representación/modelación, razonamiento y argumentación, planteamiento y
  resolución de problemas). Sale el **cuadernillo en Word y las hojas de respuesta**; se califican con el celular
  (v10.5) y el resultado entra solo al programa Saber del curso.
- «**Lanza el mini simulacro de 11A**»: 5 preguntas cortas que los estudiantes responden en su celular con el QR del
  proyector (como el ticket de salida); al cerrar, también entran al programa.
- «**¿Cómo va 11A en el Saber?**»: el % de acierto por competencia en el último simulacro, cuánto ha subido desde el
  primero y la competencia más floja del curso; abre el **tablero de evolución** (gráfica por competencia y la tabla
  de cada estudiante con lo que debe reforzar).
- «**Haz los planes de estudio Saber de 11A**»: una guía para cada estudiante con sus dos competencias más flojas,
  qué evalúan, estrategias y preguntas de práctica.
- «**Haz el informe Saber de 11A**»: el informe para coordinación con la evolución del curso y de cada estudiante.

## Calificar con el celular: hojas de respuesta, análisis y refuerzo a la medida (v10.5)

1. «**Prepara las hojas de respuesta del quiz para 7A**» (el último quiz que hiciste o uno del banco: «…del quiz de
   fracciones…»). Para un simulacro o examen impreso aparte: «…del simulacro para 11A, la clave es a, c, b, d…».
   Sale un PDF con **una hoja por estudiante** (con su nombre, en el orden de tu lista) y 3 en blanco.
2. Los estudiantes rellenan las burbujas. «**Califica las hojas**»: en el HUD aparece un código QR; lo escaneas con
   tu celular (en la misma wifi) y le tomas **foto a cada hoja**: Jarvis la endereza, lee las burbujas y te dice la
   nota al instante (aciertos, cuáles erró, doble marca). Sin internet ni IA (si una foto sale muy mal y tienes la IA,
   la lee con visión). También puedes **arrastrar las fotos al HUD**. Si te equivocaste en la clave: «la clave es…»
   y recalifica todo.
3. «**Terminé de calificar**»: el **análisis de la evaluación** (promedio, quiénes bajo 3,0, las preguntas más
   difíciles y la opción errada que más marcaron) en voz y en Word, y te propone **anotar las notas** en su
   asignatura (dimensión Conocer), listas para Zeti.
4. «**Prepara el refuerzo**»: la clase de refuerzo para todo el curso y una **guía personal para cada estudiante**
   con la explicación y ejercicios de solo las preguntas que falló (las respuestas, al final, para ti).

## Áreas y asignaturas: Matemáticas y Tecnología e Informática (v10.4)

- **Escoge el área o la asignatura:** en Ajustes › Memoria › Áreas y asignaturas pones tus áreas («Matemáticas:
  Aritmética, Álgebra, Geometría, Estadística, Trigonometría, Cálculo», «Tecnología e Informática: Tecnología,
  Informática, Sistemas») y, si no están en tu horario, qué asignaturas das en cada curso. Por voz: «**estamos en
  tecnología**», «**¿en qué asignatura estamos?**». En clase, Jarvis toma la de tu horario.
- **Notas aparte por asignatura** cuando en un grupo das más de una (Matemáticas y Tecnología en 7A): «ponle 4 a Juan
  en el taller de tecnología de 7A» va a «7A · Tecnología e Informática»; si no dices cuál, usa la escogida o te
  pregunta. La lista de estudiantes y la asistencia son las del grupo. La planilla de Zeti, el acumulado del año y
  «¿quiénes pueden perder el año?» salen **por asignatura**.
- **Revisar y corregir trabajos (1,0 a 5,0) según el área:** en el tablero del aula y en el HUD (arrastrando la foto)
  escoges el área o asignatura. En Matemáticas revisa operaciones y procedimiento; en Tecnología e Informática, el
  procedimiento, las herramientas, la lógica (algoritmos, diagramas, programación) y la presentación. Usa el grado del
  curso, y al terminar te propone **anotar la nota en su asignatura** (solo con tu «sí»; la puedes corregir).
- El material de clase también sale con la asignatura del momento cuando no la dices.

## Varios grados, de sexto a undécimo (v10.3)

- **Cursos con cualquier nombre:** «6A», «Séptimo», «10-2», «11 Física», «Décimo B». Jarvis entiende «undécimo»,
  «once», «11 2», «sexto A»; si dices solo el grado y tienes un único curso de ese grado («de 7»), lo toma; si tienes
  varios («de 11» con 11-1 y 11-2), **pregunta cuál** en vez de adivinar.
- **Orden natural** en todas partes: 6°, 7°, 8°… 10°, 11° (antes «10» salía antes que «6»), y hasta 24 cursos en
  «¿qué necesita mi atención?», la tarjeta Cursos, el resumen semanal y el cierre de periodo.
- **Material al nivel del grado:** si no dices el grado, Jarvis usa el del curso activo (el de tu horario), y le pide
  a la IA ajustar dificultad, vocabulario y ejemplos a la edad (6° ≈ 11–12 años … 11° ≈ 16–17) y a los DBA y
  Estándares del MEN de ese grado.
- **Todo de una vez:** «**exporta las notas de todos mis cursos para Zeti**» (una planilla por curso, con su
  asignatura del horario) y «**¿quiénes pueden perder el año?**» (resumen de todos tus cursos).

## El año completo: acumulado (VF) y lo que falta para aprobar (VRA), como en Zeti (v10.2)

Jarvis ya sabe **cómo va cada estudiante en el año**, con las mismas cuentas de Zeti: el acumulado de los periodos
cerrados (**VF**, con los pesos 34 %, 33 % y 33 %) y lo que le falta en promedio en lo que queda del año para llegar
a 3,0 (**VRA**).

- **Periodos anteriores:** al cerrar un periodo con Jarvis, la Val de cada estudiante se guarda sola. Para los que ya
  pasaron: en Zeti abre «Valoraciones Periódicas de Desempeño» de ese periodo, copia la tabla y pégala en Ajustes ›
  Memoria › Periodos anteriores. Jarvis lee la Val de cada fila y la empareja con tu lista (si el curso no tiene lista
  en Jarvis, la crea con la de Zeti, en su orden). «**Estamos en el tercer periodo**» le dice en qué periodo vas.
- «**¿Quiénes pueden perder el año en 10A?**»: quién no alcanza con lo que lleva en este periodo y cuánto necesita;
  «**¿cuánto necesita Juan de 10A para pasar?**»; «**¿quiénes ya ganaron el año en 10A?**».
- Aparece en «¿qué necesita mi atención?» («3 pueden perder el año en 10A»), en la **ficha del estudiante** y en la
  **planilla para Zeti**, que ahora trae las columnas **VF** y **VRA** (✓ si ya aprobó).
- Son datos de estudiantes: van cifrados con los demás si lo activaste, y en la copia de seguridad.

## Notas como en Zeti: Valoraciones Periódicas de Desempeño (v10.1)

Jarvis calcula las notas **igual que la planilla de Zeti** (zeti.co/calificaciones): cada actividad va en su dimensión,
**Conocer (35 %), Hacer (30 %), Ser (30 %) y Autoevaluación (5 %)**; el promedio de cada una (DC, DH, DS, AEE) se
pondera con dos decimales y la suma es la **Val** del periodo con su letra (**S** 4,5–5,0 · **A** 4,0–4,4 · **B**
3,0–3,9 · **Bj** 1,0–2,9). Lo comprobamos con filas reales de la planilla: mismo resultado, centésima por centésima.

- La dimensión sale del nombre de la actividad (quiz o evaluación → Conocer; taller, proyecto, exposición → Hacer;
  actitud, participación, convivencia → Ser; autoevaluación) o se la dices: «**ponle 4 a Juan en ser de 7A**». Al
  anotar, Jarvis te dice en qué dimensión quedó.
- «**Exporta las notas de 10 para Zeti**»: un Excel con la misma forma de «Valoraciones Periódicas de Desempeño»
  (dimensiones con sus colores, actividades, DC/DH/DS/AEE, porcentajes, Val, VL, fallas) y la hoja «Para copiar» con
  una columna por actividad, para pegar en la misma actividad de Zeti.
- «**Abre Zeti**» abre la página de calificaciones.
- El promedio que Jarvis usa en todas partes (riesgo, ficha, informes, cierre de periodo) es ahora esta valoración.
- En Ajustes › Memoria: los pesos, la escala de desempeño y el orden «Alfabético» (para listas ya escritas «Apellidos
  Nombres», como en Zeti).

## Kit para colegas y reuniones de área (v10.0)

**Kit para colegas.** «**Exporta mi kit para colegas**» (o Ajustes › Agente › Kit para colegas): un archivo con lo que
le enseñaste a Jarvis —tus rutinas, habilidades, lecciones, planes de clase, las actividades que mejor te funcionaron
y las preguntas de tu banco— para compartirlo con otro docente por correo o WhatsApp. **Nunca lleva datos de tus
estudiantes**, ajustes ni claves (si un archivo los trae, Jarvis no lo importa). Tu colega lo importa en el mismo
lugar: primero ve qué trae y luego se suma a lo suyo, sin repetir lo que ya tenía; las rutinas ajenas nunca se lanzan
solas.

**Reuniones de área.** «**Prepara la agenda de la reunión de área sobre notas del periodo y salida pedagógica**»: el
orden del día (con tiempos y con tus datos útiles, como cuánto falta para cerrar el periodo o cuántos estudiantes
están en riesgo), en Word. En la reunión, «**empieza el acta**» y le vas dictando: «**asistentes:** Ana, Luis y
Marta», «**anota en el acta que** se revisaron los resultados», «**acuerdo:** la salida será el 20», «**tarea para
Luis:** la circular», «**yo me encargo de** consolidar el informe para el lunes». Jarvis no graba la reunión: solo
anota lo que le dices. Con «**termina el acta**» redacta el acta formal en Word (asistentes, orden del día,
desarrollo, acuerdos y tabla de compromisos con firmas) y tus compromisos quedan en «¿qué compromisos tengo?».

## Personalidad según el momento, color del día y retrospectiva del año (v9.9)

**Personalidad según el momento.** Jarvis ajusta su forma de hablar con tu horario: **en clase** responde breve y
claro, pensando en que lo escuchan los estudiantes; **en la jornada** va al grano; **en la tarde, la noche y el fin de
semana** es más cálido y relajado (y no te recuerda pendientes si no preguntas). A mano por 3 horas: «**ponte
relajado**», «**ponte serio**», «**personalidad de clase**»; «**personalidad automática**» para volver. «¿En qué modo estás?».

**Color del día.** El reactor del HUD y el orbe de la barra de tareas cambian de color según cómo viene tu día: el de
tu tema si está tranquilo, **ámbar** si está cargado, **coral** si hay algo urgente (un compromiso vencido, una reunión
en minutos) y **verde** para celebrar (felicitaste a alguien hoy, cerraste el periodo). Pasa el ratón por el reactor
para ver por qué, o pregunta «**¿cómo viene mi día?**».

**Retrospectiva del año.** «**Haz mi retrospectiva del año**» (y Jarvis te la propone a fin de año escolar): los temas
que diste en cada curso, las notas y felicitaciones, los proyectos que preparamos, **los estudiantes que más
avanzaron** y **las actividades que mejor funcionaron**, con una carta para ti, en un Word.

## La semana lista el domingo, cierre de periodo y bandeja limpia (v9.8)

**Semana lista.** El domingo en la tarde Jarvis mira tu horario y, por cada curso, el siguiente tema de la malla del
periodo (o el último del diario de clase), y te propone preparar el **plan de clase de la semana y una evaluación
corta** de cada curso, junto con lo que viene (compromisos de la semana y estudiantes a los que hay que ponerles ojo).
Con tu «sí» lo hace como un proyecto y te deja todo en una carpeta. Cuando quieras: «**prepárame la semana**»,
«**¿cómo viene la semana?**».

**Cierre de periodo.** «**El periodo termina el 28 de noviembre**» (o en Ajustes › Memoria). Una semana y tres días antes
te avisa cómo va cada curso: promedio, quién está en riesgo, quién no tiene notas y qué temas de la malla faltan. Ese
día te propone el cierre: un **consolidado en Word** de todos tus cursos y las **planillas para Zeti**; luego «Notas
desde» pasa sola al periodo siguiente. También: «**cierra el periodo**», «**¿cuánto falta para cerrar el periodo?**».

**Bandeja limpia.** Entre semana, temprano, Jarvis lee tu correo, redacta con tu estilo la respuesta de cada correo que
la pide (lo que solo tú sabes lo deja entre [corchetes]) y las deja en **por aprobar**, con un solo aviso. Se envían
solo si dices «sí». También: «**limpia mi bandeja**».

## Alertas tempranas, ficha del estudiante y felicitaciones (v9.7)

**Alertas tempranas.** Jarvis ya no espera a que alguien quede en riesgo: cada tarde de semana mira la *tendencia* de
cada estudiante. Te avisa en la campana si alguien **viene bajando** (iba bien y sus dos últimas notas cayeron) o
**está faltando seguido** (2 fallas en la última semana, o siempre el mismo día de la semana). También aparecen en
«¿qué necesita mi atención?». Pregúntale cuando quieras: «**¿quién viene bajando?**», «**¿quiénes están faltando?**».

**Ficha del estudiante en el HUD.** «**Muéstrame a Juan de 7A**» o «**ficha de Juan Pérez de 7A**»: una tarjeta con su
promedio y desempeño, la minigráfica de sus notas (la línea punteada es el 3,0), sus fallas, lo último del
observador, sus alertas y tus compromisos con él, y botones para sacar el observador o el informe para padres.

**Felicitaciones.** Cuando alguien **mejora** claramente, Jarvis te propone anotarle una felicitación en el observador
(solo con tu «sí»). «**¿A quién debo felicitar?**» te dice quiénes van subiendo. Se apaga en Ajustes › Memoria › Alertas
tempranas y felicitaciones.

## Clase en vivo, ticket de salida con el celular y actividades que funcionaron (v9.6)

**Clase en vivo.** «**Empieza la clase de fracciones**» (o solo «empieza la clase», y Jarvis toma la materia de tu
horario): usa tu plan de clase de ese tema (o lo prepara en un momento) y la conduce contigo en el proyector: la
pregunta de enganche en grande, el momento actual con sus actividades y su cuenta regresiva, y los momentos que siguen.
«**Siguiente momento**», «**dame 5 minutos más**», «**termina la clase**» (también con los botones del HUD). Un minuto
antes de que acabe cada momento te avisa en la campana. Al terminar, anota el tema en el diario de clase y te propone
el ticket de salida.

**Ticket de salida con el celular de los estudiantes.** «**Lanza el ticket de salida**»: en el proyector aparece un
código QR; cada estudiante lo escanea con su celular (en la misma wifi), escribe su nombre y responde 2 preguntas del
tema (de tu banco o del último quiz). Ves cuántos van respondiendo y, con «**cierra el ticket**», el porcentaje de
aciertos de cada pregunta (también en el proyector) y quién necesita refuerzo. La página de los estudiantes no
muestra nada más de Jarvis, no necesita cuentas y deja de funcionar al cerrar el ticket. Necesita el «panel del
celular» encendido (Ajustes › Integraciones).

**Semáforo de comprensión.** «**Semáforo de comprensión**»: cada estudiante marca 🟢 lo entendí, 🟡 tengo dudas o 🔴 no lo
entendí. Si hay muchos en rojo, Jarvis te sugiere repasar, y lo anota en el diario de clase.

**Banco de actividades que aprende.** Tras una clase en vivo, el resultado del ticket o del semáforo queda asociado a la
actividad de desarrollo. Cuando vuelves a preparar un plan de ese tema, Jarvis propone las actividades que mejor
funcionaron. «**¿Qué actividades funcionaron en fracciones?**».

## Resumen de la mañana en audio, tu estilo al escribir y retroalimentación de textos (v9.5)

**Resumen de la mañana como nota de voz.** Con Telegram conectado, el reporte de la mañana te llega también en audio,
para escucharlo camino al colegio: el clima, tus clases de hoy, la agenda, los compromisos del día y lo que necesita tu
atención. Cuando quieras: «**mándame el resumen de la mañana en audio**». Se apaga en *Ajustes › Rutinas*.

**Tu estilo al escribir.** Jarvis aprende de los correos y respuestas que envías con él para que lo que redacta (correos,
respuestas, informes para padres) suene como tú: tu saludo, tu despedida, tu tono y tu firma. También: «**aprende mi
estilo con este texto: …**», «**¿cómo escribo?**», «**olvida mi estilo**». Todo queda en tu equipo.

**Retroalimentación de textos.** «**Retroalimenta este texto de Juan de 7A: …**» (pegas el escrito en la barra del HUD):
fortalezas, aspectos por mejorar, los errores de ortografía y gramática con su corrección, un comentario para el
estudiante y una nota sugerida, en un Word. Si dices de quién es, Jarvis te pregunta si guarda la nota en el
seguimiento. También «… con la rúbrica: …».

## Lecciones de tus correcciones, vigilante de páginas web y modo tutor socrático (v9.4)

**Jarvis aprende de ti.** Las reglas que dices se guardan al momento: «**de ahora en adelante los quices con 5
preguntas**», «**cuando digo 7A me refiero a matemáticas de séptimo A**», «**nunca uses la palabra alumnos**». Cuando lo
corriges («no, me refería a…», «eso no es lo que pedí»), atiende la corrección y además te propone una lección para la
próxima, que solo se guarda si la apruebas. Las usa en cada respuesta y al preparar material. «**¿Qué lecciones
tienes?**», «**olvida la lección de los quices**»; también se ven y se quitan en *Ajustes › Agente*.

**Vigilante de páginas web.** «**Avísame cuando publiquen algo nuevo en https://…**» (circulares de la Secretaría de
Educación, convocatorias, noticias del colegio): Jarvis revisa la página cada 6 horas (se ajusta) y, si aparece algo
nuevo, te avisa con un resumen (los cambios de fechas o contadores no cuentan). «**¿Qué páginas estás vigilando?**»,
«**deja de vigilar la página de…**».

**Modo tutor socrático.** «**Activa el modo tutor de matemáticas para séptimo**»: Jarvis guía a los estudiantes con
preguntas y pistas, sin darles la respuesta, con lenguaje sencillo y redirigiendo lo que no es de la clase. Con el «modo
proyector» abierto, la pregunta y la pista se ven en grande en el televisor. En el HUD aparece «🎓 TUTOR». «**Desactiva el
modo tutor**» para volver a lo normal.

## ¿Qué necesita mi atención?, compromisos, lectura nivelada y material desde un enlace (v9.3)

Ideas tomadas de otros asistentes (OpenJarvis, Vellum, Slashy, Diffit, Brisk), adaptadas a Jarvis.

**«¿Qué necesita mi atención?»** junta en una sola lista priorizada lo que no puede esperar: aprobaciones, compromisos
que vencen hoy o ya se vencieron, correos que te toca responder, pendientes atrasados, la clase que empieza en menos de
una hora, eventos próximos, estudiantes en riesgo y errores de Jarvis. Aparece también arriba en el panel «Hoy» (clic en
cada cosa para atenderla). Y el **pulso**: cada hora, en tu horario de trabajo, Jarvis revisa todo y te avisa solo de lo
**nuevo** e importante (en la campana y, si quieres, en el celular). Se ajusta en *Ajustes › Agente*.

**Compromisos.** «**Quedé en enviarle el taller a la coordinadora el viernes**», «me comprometí a llamar a la mamá de
Juan mañana»: Jarvis los anota con su fecha y te los recuerda el día antes (desde las 5 p. m.) y el mismo día.
«**¿Qué compromisos tengo?**», «**ya le envié el taller a la coordinadora**» (lo marca cumplido).

**Correos por responder.** Los correos importantes que te piden algo («quedo atenta», «¿podría…?», «por favor
confirme») quedan como pendientes hasta que los contestas con Jarvis. «**¿Qué correos debo responder?**», «**ese correo
de la coordinadora no necesita respuesta**».

**Lectura nivelada.** «**Haz una lectura nivelada sobre los volcanes para sexto**» o «**nivela este texto: …**» (pegas
el texto): la misma lectura en tres niveles (básico, intermedio y avanzado), cada uno con vocabulario, preguntas de
comprensión literal, inferencial y crítica, y los resúmenes para ti. También en la página del aula y en los proyectos.

**Material desde un enlace.** «**Haz un quiz con este artículo https://…**», «**haz un taller con esta página https://…**»,
«**nivela esta lectura https://…**»: Jarvis lee la página y arma el material sobre ese contenido (no sobre algo
genérico). Si la página pide iniciar sesión, copia el texto y pégalo.

## HUD: campana de avisos, favoritos, cursos y encabezado compacto (v9.2)

- **Encabezado compacto**: en el HUD expandido el reactor, el título, la última línea y los controles van en una sola
  fila, así la conversación y el panel «Hoy» ganan espacio. Un **vúmetro** junto al título se mueve con tu voz (y con la
  de Jarvis cuando habla).
- **Campana de avisos** (arriba a la derecha): recordatorios, temporizadores, lo que espera tu aprobación y los errores,
  con su hora y un contador de no leídos. La campana se mueve cuando llega algo nuevo.
- **Favoritos**: en la paleta de órdenes (Ctrl+K) pulsa la ☆ de una orden y quedará como botón ★ en el HUD (clic derecho
  en el botón para quitarla). Se guardan en Ajustes, así que no se pierden.
- **Tarjeta «Cursos»** en el panel «Hoy»: el promedio de cada curso y una barra con cuántos estudiantes van en Superior,
  Alto, Básico y Bajo; clic para ver quién está en riesgo.
- **La conversación por días** («Hoy», «Ayer», la fecha) y de dónde vino cada orden (voz, celular, reactor).
- **Buscar en la conversación** con Ctrl+F.

## El HUD expandido ahora es amplio (v9.1)

Las mejoras del HUD de la 8.6 y la 9.0 casi no se veían: el HUD expandido medía 440 px de ancho, así que el panel
«Hoy» quedaba escondido en una pestaña y la ventana podía seguir usando los archivos de la versión anterior.

- El HUD expandido ahora es **amplio** (940 × 680, ajustado a tu pantalla), con el panel «Hoy» al lado de la
  conversación. En *Ajustes › HUD › Tamaño del HUD expandido* puedes elegir **estrecho** (como antes), **amplio** o
  **grande**; cambia al momento.
- Después de cada actualización, el HUD, Ajustes, el aula y el proyector cargan siempre los archivos nuevos (antes la
  ventana podía quedarse con los de la versión anterior hasta reiniciar el equipo).

## HUD expandido, segunda vuelta (v9.0)

- **«Trabajando…»**: encima de la conversación, una franja con lo que Jarvis está haciendo en segundo plano (material
  de clase, informes, planes de recuperación, formularios, imágenes, subidas a Drive, el proyecto en marcha) y cuánto
  lleva. El núcleo del reactor late mientras trabaja, y si algo falla queda en el registro de errores.
- **Respuestas más legibles**: negritas, listas y código; las órdenes que Jarvis sugiere entre `comillas de código` se
  copian a la barra con un clic; botón «Copiar» en cada respuesta; los tres puntos mientras piensa; y el botón
  «↓ Nuevos mensajes» si estabas leyendo más arriba.
- **Barra de órdenes**: ↑ y ↓ recorren tus órdenes anteriores.
- **Panel «Hoy»**: barra de avance de la clase actual; la agenda dice «en 12 min» (y resalta lo que empieza pronto); los
  pendientes tienen casilla para marcarlos hechos; el clima con su icono; cada tarjeta se pliega con un clic (y se
  recuerda); y el botón del panel lo oculta para que la conversación ocupe todo el ancho.
- **Registro**: filtros «Errores» y «Avisos» y búsqueda.
- **Arrastra una foto al HUD** (la del taller o el examen de un estudiante): aparece una tarjeta para decir de quién es y
  pulsar «Revisar».
- **Atajos**: Ctrl+1 conversación, Ctrl+2 panel «Hoy», Ctrl+3 registro, Ctrl+L escribir, Ctrl+K paleta de órdenes.

## Datos de estudiantes cifrados y copias de seguridad en Drive (v8.9)

**Datos de estudiantes protegidos.** En *Ajustes › Memoria › Datos de estudiantes*, «Proteger los datos de
estudiantes»: las notas, el observador, los cursos con asistencia y el diario de clase (datos de menores, Ley 1581)
se guardan **cifrados** en tu equipo, en las copias de seguridad y en la carpeta de sincronización. La clave se guarda a
su vez con la protección de Windows. La **clave de recuperación** (botón «Ver la clave de recuperación») sirve para
abrir esos datos en tu otro computador o al restaurar una copia en un equipo nuevo: guárdala en un lugar seguro. Si un
archivo está cifrado con otra clave, Jarvis no lo lee ni lo sobrescribe hasta que pegues la correcta, así nunca se
pierde nada por un error de clave. La prueba completa te avisa si los datos están sin cifrar o bloqueados.

**Copias de seguridad en Drive.** Con tu cuenta de Google conectada, cada copia de seguridad (la automática de cada
semana y las que pidas) también se sube a «Jarvis › Respaldos» de tu Drive, y se guardan las 10 últimas. Cuando
quieras: «**haz una copia de seguridad en Drive**». La clave de recuperación nunca va dentro de la copia.

## Planes de recuperación, diario de clase y quiz en vivo en el proyector (v8.8)

**Planes de recuperación.** «**Haz los planes de recuperación de 7A**» (para todos los que están en riesgo) o «**plan
de recuperación para Juan**»: con las actividades que perdió cada estudiante, la IA propone 3 o 4 actividades de
nivelación concretas, qué debe entregar, cómo se valora (1,0 a 5,0) y una recomendación para la familia, en el marco
del Decreto 1290. Un estudiante por página, con la carta al acudiente y los espacios para las firmas. El plazo se ajusta
en *Ajustes › Memoria*.

**Diario de clase.** Al terminar la clase: «**hoy en 7A vimos fracciones equivalentes**» (o solo «hoy vimos…», y
Jarvis usa la clase de tu horario). Luego: «**¿qué vimos en 7A?**», «**¿qué temas me faltan del periodo en 7A?**» (lo
compara con la malla curricular que te preparó para ese curso) y «**exporta el registro de clase de 7A**» (Excel para
la plataforma del colegio).

**Quiz en vivo en el proyector.** «**Quiz en vivo**» (con el último quiz) o «**quiz en vivo de fracciones**» (con tu
banco): las preguntas salen una a una en el televisor, con sus cuatro opciones y una barra de tiempo. Al acabar el tiempo
(o al decir «**respuesta**») se ilumina la correcta con su explicación; «**siguiente**» pasa a la otra y «**termina el
quiz**» lo cierra. En el HUD aparecen los botones para controlarlo. Los segundos por pregunta se ajustan en Ajustes.

## Google Calendar y Drive directos, Kahoot, Quizizz y notas para Zeti (v8.7)

**Google Calendar directo.** Con tu cuenta de Google conectada, «**agenda una reunión con los padres de Juan el
jueves a las 3**» queda creada en tu Google Calendar en cuanto la apruebas (sin abrir nada), y si dices «virtual» o
«por Meet», con su enlace de Meet. Jarvis también lee tus eventos de Google para «¿qué tengo hoy?», los avisos y el panel
«Hoy», sin necesidad del enlace .ics.

**Google Drive y Slides.** «**Sube el taller a Drive**», «**pásalo a Google Slides**» (la presentación queda como
Presentación de Google), «**súbelo a Drive y compártelo**» (con tu aprobación, enlace de solo lectura). Todo va a una
carpeta «Jarvis» de tu Drive; también puedes activar que cada material se suba solo. Jarvis usa el permiso más
limitado de Drive: solo ve los archivos que él mismo sube.

**Kahoot y Quizizz.** «**Pasa el quiz a Kahoot**» o «**exporta el quiz a Quizizz**»: la hoja de Excel con el formato de
importación de cada plataforma (en Kahoot: Añadir pregunta › Importar hoja de cálculo; en Quizizz/Wayground: Importar
desde hoja de cálculo). Sirve con cualquier quiz, también los tipo Saber.

**Notas para Zeti.** «**Exporta las notas de 7A para Zeti**»: planilla de Excel con cada actividad, la definitiva
(1,0 a 5,0), el desempeño (Superior, Alto, Básico, Bajo) y las fallas, y una hoja «Para copiar» con la columna de
definitivas lista para pegar en la planilla de Zeti. En *Ajustes › Memoria* eliges desde qué fecha cuentan las notas
(el inicio del periodo), el orden (como tu lista o por apellido) y la coma decimal. Zeti no publica un formato de
importación; si me compartes una planilla exportada desde Zeti, Jarvis puede generar exactamente ese formato.

Para Calendar y Drive: activa la **Google Calendar API** y la **Google Drive API** en tu proyecto de Google Cloud y
pulsa «Conectar» otra vez en *Ajustes › Memoria › Cuenta de Google*.

## El plus del HUD: panel «Hoy», tarjetas, Ctrl+K, sugerencias, subtítulos y modo proyector (v8.6)

**Panel «Hoy».** Al expandir el HUD, a la derecha (o en la pestaña «Hoy» si la ventana es estrecha): la hora y el
clima, la clase actual con cuántos minutos le quedan y la siguiente, la agenda, tus pendientes, **lo que espera tu
aprobación con los botones Aprobar/No**, el proyecto en marcha con su barra de pasos, los correos importantes y quién
está en riesgo en cada curso. Se actualiza solo cada 30 segundos.

**Tarjetas de archivos.** Cada material, informe o imagen que Jarvis crea aparece en la conversación como una tarjeta
con su miniatura (si es imagen) y los botones «Abrir» y «Carpeta».

**Paleta de órdenes (Ctrl+K o la lupa).** Escribe y aparecen las órdenes que coinciden: lo que has pedido últimamente
y los ejemplos de todo lo que sabe hacer. Enter la envía; las que tienen un hueco («informe para los padres de …») se
copian a la barra para que las completes.

**Sugerencias según el momento.** Botones encima de la barra: en clase, «Llamar a lista», «Escoger estudiante»,
«Temporizador 10 min» y «Modo proyector»; antes de una clase, «Preparar…»; si algo espera tu aprobación, «✓ Aprobar»;
el viernes por la tarde, «Resumen semanal».

**Subtítulos.** Mientras Jarvis habla, el HUD muestra lo que dice palabra por palabra (se apaga en *Ajustes › HUD*).

**Modo proyector.** «**Jarvis, modo proyector**» abre una pantalla para el televisor del salón (F11 para pantalla
completa): el temporizador gigante con su barra, el estudiante escogido en grande, los grupos, la última imagen que te
preparó o un reloj grande. «Cierra el proyector» para quitarla.

## Correo con tu cuenta de Google, sin contraseña de aplicación (v8.5)

**Dos formas de conectar el correo** (*Ajustes › Integraciones › Correo por voz*):

1. **Con tu cuenta de Google (recomendada).** Botón «**Conectar con Google**»: usa la misma conexión de Google que
   Classroom (se configura una vez en *Ajustes › Memoria › Cuenta de Google*; activa también la **Gmail API** en tu
   proyecto de Google Cloud). Jarvis envía y lee tu bandeja (solo lectura) con la API de Gmail. Funciona aunque tu
   cuenta no permita contraseñas de aplicación (por ejemplo, cuentas del colegio o sin verificación en dos pasos).
2. **Con una contraseña de aplicación**, como antes. Ahora «Probar» usa lo que acabas de escribir (antes había que
   guardar primero, por eso decía «Falta la contraseña»), acepta la contraseña con o sin espacios, te dice si no tiene
   16 letras y, si funciona, la guarda sola.

Si conectaste Google antes de la 8.5, pulsa «Conectar con Google» otra vez para dar el permiso de Gmail. «Desconectar»
ahora sí borra la conexión.

## Buscador de ajustes, arranque más rápido y proyectos en el reactor (v8.4)

**Buscador en Ajustes.** Arriba a la derecha: escribe «whatsapp», «voz», «clave», «horario»… y aparecen los ajustes
de todas las pestañas que coinciden, con el nombre de su pestaña. Esc para volver.

**Arranque más rápido.** La librería de matemáticas (SymPy), que era un tercio del arranque, ahora se carga sola un
rato después de abrir Jarvis o la primera vez que haces una cuenta. En las pruebas, Jarvis carga un 40 % más rápido.

**Proyectos en el reactor.** El reactor de la barra de tareas (Windhawk 2.2) muestra un **arco verde** en su anillo
interior con el avance del proyecto que Jarvis está haciendo, y la tarjeta dice «Proyecto · nombre 3/7 pasos». Copia el
mod otra vez desde `windhawk\jarvis-orbe.wh.cpp` en Windhawk (Ajustes › Integraciones › Windows › Abrir la carpeta).

## Resumen semanal, proyectos que se repiten y actualización de noche (v8.3)

**Resumen de la semana.** Los viernes desde las 4 de la tarde (se cambia en *Ajustes › Agente*) te llega al celular,
por Telegram o WhatsApp, o al HUD: lo que hiciste con Jarvis, los proyectos, lo que aprobaste, tus pendientes, quién
está en riesgo en cada curso y lo que viene la próxima semana (clases del horario y eventos del calendario). Cuando
quieras: «**dame el resumen semanal**».

**Proyectos que se repiten.** «**Cada domingo a las 6 de la tarde prepárame la semana de 7A sobre fracciones**»: queda
como tarea programada y cada domingo Jarvis arma el proyecto y te pide aprobación (en el celular si no estás).

**Actualización de noche.** Si está activado (*Ajustes › Acerca de*), entre la 1 y las 5 de la mañana, con Jarvis
quieto, instala la versión nueva con copia de seguridad y se reinicia. Si la versión nueva no logra arrancar bien tres
veces seguidas, vuelve sola a la anterior (esto también protege las actualizaciones que instales tú). No aplica al
.exe, que se actualiza descargando el zip nuevo.

## Preguntas tipo Saber, malla del periodo, ajustes PIAR, observador e informes para padres (v8.2)

**Preguntas tipo Saber.** «**Crea 10 preguntas tipo Saber de lectura crítica para once**», «**prepara un simulacro
ICFES de química**». Cada pregunta trae su contexto (texto, situación o tabla), cuatro opciones con distractores
creíbles y, en la clave del docente, la competencia que evalúa y la justificación. Quedan en tu banco de preguntas y se
pueden pasar a Google Forms («pasa el quiz a Forms»).

**Malla curricular del periodo.** «**Haz la malla curricular de matemáticas de séptimo para el tercer periodo**»:
semana por semana, con tema, DBA o estándar, desempeño, actividades y evaluación, más las evidencias del periodo. En
Word horizontal.

**Ajustes razonables (PIAR).** «**Adapta el taller de fracciones para un estudiante con baja visión**», «**haz ajustes
razonables del quiz de células para una estudiante con dificultades de lectura**». Barreras, ajustes (de acceso,
actividad, tiempos, materiales y evaluación), la actividad adaptada lista para usar y cómo hacer el seguimiento, en el
marco del Decreto 1421 de 2017 y sin lenguaje clínico.

**Observador del estudiante.** «**Anota en el observador de Juan de 7A que hoy ayudó a sus compañeros**» (Jarvis la
clasifica como positiva, académica o de convivencia), «**¿qué tiene Juan en el observador?**», «**genera el observador
de Juan**» (Word con espacio para las firmas).

**Informes para padres.** «**Haz el informe para los padres de Juan**» o «**prepara los informes para los padres de
todo el curso 7A**»: con las notas del seguimiento, las fallas y el observador, la IA redacta una carta respetuosa
(fortalezas, lo que debe mejorar y recomendaciones para la casa), un estudiante por página. No inventa datos y nada se
envía solo: queda en `Documentos\Jarvis\Informes para padres` para que lo revises.

Los tres materiales nuevos también están en la página del aula y se pueden pedir dentro de un proyecto.

## Google Forms, retroalimentación de entregas y horario de clases (v8.1)

**El quiz en Google Forms.** «**Pasa el quiz a Forms**» (el último que preparaste) o «**haz un quiz de 10 preguntas
de fracciones en Forms para 7A**» (usa tu banco si tiene suficientes preguntas; si no, lo crea la IA). Queda como
formulario **autocalificable**, con las respuestas correctas, la explicación cuando se equivocan y el correo de cada
estudiante. Jarvis lo abre para que lo revises y, con tu aprobación, publica el enlace en Classroom. Luego, «**trae las
notas del formulario**»: pasa cada nota a la escala de 1 a 5 y la guarda en el seguimiento con el nombre del
estudiante (lo cruza con la lista de Classroom).

**Retroalimentación de entregas.** «**Revisa las respuestas del taller en Classroom de 7A**»: lee las respuestas
cortas que entregaron, la IA propone una nota y un comentario para cada estudiante, los guarda en un Word en
`Documentos\Jarvis\Retroalimentación` y te pide aprobación antes de guardar las notas. Los trabajos en papel siguen
siendo con «revisa este trabajo» (cámara o pantalla).

**Horario de clases.** En *Ajustes › Memoria › Horario* (una clase por línea: `lunes 7:00-7:55 7A Matemáticas`) o por
voz: «**los martes de 1 a 2 tengo 9B física**». Luego: «**¿qué clase tengo ahora?**», «**¿cuál es mi próxima
clase?**», «**mi horario de mañana**», «**prepárame la próxima clase de leyes de Newton**» (plan de clase para ese
curso). El curso activo del aula cambia solo al empezar cada clase, y si quieres te avisa 5 minutos antes.

Para Forms hay que activar la **Google Forms API** en el mismo proyecto de Google Cloud y pulsar «Conectar» otra vez
en Ajustes (para dar el permiso nuevo).

## Errores, informe y claves cifradas (v8.0)

**Registro de errores.** Cada fallo real (una orden que se rompe, un servicio en segundo plano que se cae) queda
guardado con la orden que lo causó y su traza, sin tus claves. Lo ves en *Ajustes › Acerca de › Errores e informe*.
«**¿Has tenido errores?**» te dice cuántos hubo esta semana.

**Enviar informe.** El botón (o «**genera el informe de errores**», o `/informe` en Telegram, que te lo manda como
archivo) junta la prueba completa, los últimos errores y el final del registro, tapa cualquier clave o token, lo copia
y lo guarda en `Documentos\Jarvis\Informes`. Es lo que necesita quien te ayuda para arreglar algo.

**Revisión de cada conexión.** La prueba completa ahora revisa también lo que tengas configurado: WhatsApp,
Classroom, el correo, la carpeta compartida, las imágenes de Gemini y cada conector, y te lleva al ajuste que falta.
Después de cada actualización Jarvis hace la revisión solo una vez y te avisa si algo quedó mal.

**Claves cifradas.** Las claves de la IA, Telegram, Classroom, WhatsApp y el correo se guardan cifradas con la
protección de datos de Windows: solo tu usuario, en tu equipo, puede abrirlas. Las que ya tenías se cifran solas al
arrancar. En modo USB no se cifran (dejarían de funcionar en otro PC). Si copias Jarvis a otro equipo, la prueba
completa te dice qué claves debes volver a escribir.

## Arreglo del control del navegador (v7.9.1)

«Cambia de pestaña», «cierra la pestaña», «baja», «busca en la página…», «escribe…» y «cierra esta ventana» volvían a
fallar si le dabas la orden desde el reactor de la barra de tareas: Jarvis tomaba el cuadro de órdenes del reactor
(o un menú, o Alt+Tab) como «la ventana activa» y mandaba ahí las teclas. Ahora ignora sus propias ventanas, los menús
y las vistas del sistema, y siempre actúa sobre tu navegador o la última aplicación que usaste. Si esa ventana se
cerró, usa la que esté más arriba en vez de decir «No sé sobre qué ventana actuar».

## Jarvis en todas partes: notas de voz, WhatsApp, celular instalable, imágenes y varios equipos (v7.9)

**Notas de voz por Telegram.** Mándale una nota de voz al bot: Jarvis la transcribe (con tu clave de Gemini, o con
Whisper si lo tienes), te muestra lo que entendió, la atiende como cualquier orden y te contesta también con un audio
(se apaga en *Ajustes › Integraciones*).

**Avisos al WhatsApp.** Recordatorios, avisos, tareas programadas y aprobaciones pendientes también te llegan al
WhatsApp con CallMeBot (gratis). Los pasos están en *Ajustes › Integraciones › WhatsApp*, con un botón para probar.
WhatsApp sirve para recibir avisos; para darle órdenes desde el celular usa Telegram o el panel.

**Panel del celular instalable.** Abre el panel del celular en Chrome y elige «Añadir a la pantalla de inicio»: queda
como una app, con el icono de Jarvis y a pantalla completa.

**Imágenes para tus clases.** «**Hazme una ilustración del ciclo del agua**», «**genera una imagen de una célula
animal para sexto**». Usa el modelo de imágenes de Gemini de tu cuenta y las guarda en `Documentos\Jarvis\Imágenes`.
Los proyectos también pueden incluir imágenes («…con investigación, taller e imágenes»). Si te escribe por Telegram,
te manda la imagen ahí.

**Varios equipos.** En *Ajustes › Agente › Varios equipos* pon una carpeta que se sincronice sola (OneDrive, Google
Drive para escritorio, Dropbox) en el PC del colegio y en el de la casa. Cada 3 minutos Jarvis guarda ahí tu perfil,
rutinas, tareas, notas, aula, banco de preguntas, notas de estudiantes, costumbres y habilidades, y trae lo más nuevo
del otro equipo. Tus claves, ajustes e historial no se copian.

## Aula conectada (Classroom, seguimiento, banco de preguntas) y memoria editable (v7.8)

**Google Classroom.** «**¿Qué tareas tengo en Classroom de 7A?**», «**¿quién no ha entregado el taller de fracciones en
Classroom de 7A?**», «**publica en Classroom de 7A que mañana hay examen**» (con tu aprobación) y «**trae las notas de
Classroom de 7A**» (pasa las notas a la escala de 1,0 a 5,0). Se conecta una vez en *Ajustes › Memoria › Google
Classroom*, con un ID de cliente «App de escritorio» de Google Cloud (los pasos están ahí); Jarvis guarda solo el
permiso, nunca tu contraseña.

**Seguimiento por estudiante.** «**Ponle 4,5 a Juan Pérez en el quiz de fracciones de 7A**», «**¿cómo va Juan en
7A?**» (promedio, última nota y fallas de la asistencia), «**¿quiénes están en riesgo en 7A?**» (promedio menor a 3,0
o 3 fallas o más; se ajusta). Los viernes por la tarde te avisa quién está en riesgo en cada curso.

**Banco de preguntas.** Cada quiz que Jarvis prepara guarda sus preguntas (sin repetir). «**¿Cuántas preguntas tengo
de fracciones?**», «**haz un quiz de 10 preguntas de fracciones con el banco**»: lo arma al instante y sin usar la IA,
usando primero las preguntas que menos has usado.

**Planes alineados con los DBA.** Los planes de clase (también los de los proyectos) se alinean con los Derechos
Básicos de Aprendizaje y los Estándares Básicos de Competencias del MEN, sin inventar números de DBA.

**Memoria visible y editable.** En *Ajustes › Memoria*: toca un dato de «Lo que Jarvis ha aprendido de ti» para
corregirlo o añade uno nuevo; busca en el historial de conversaciones y borra líneas sueltas; mira lo que ha
aprendido de tus costumbres y vuelve a permitir lo que rechazaste. Y Jarvis **recuerda solo**: si preguntas algo de lo
que ya le habías hablado, la IA lo tiene en cuenta («la última vez dijiste que el examen de 7A vale 30 %»).

## Galería de conectores, tu correo, tu calendario y tu casa (v7.7)

**Galería de conectores.** En *Ajustes › Integraciones › Galería de conectores* conectas tus apps con un formulario,
sin escribir JSON: **Home Assistant** (tu casa: luces, enchufes, clima, escenas y automatizaciones, con el conector
ha-mcp de unas 90 herramientas; ahora se aceptan direcciones http de tu red, como `homeassistant.local`), **GitHub**,
**Notion**, **Todoist**, **hora en el mundo** y **leer páginas web**. Te dice si a un conector le falta Node.js o uv.
Gracias a la elección por significado de la 7.5, la IA solo ve las herramientas que tienen que ver con lo que pides.

**Los conectores ahora pasan por el centro de aprobaciones.** Lo que no marques como de confianza («apaga las luces
de la sala» con Home Assistant, crear una página en Notion…) se aprueba por voz, en el HUD, el reactor, el celular o
Telegram.

**Tu bandeja de correo.** «**¿Qué correos importantes tengo?**» (resume quién escribió y qué pide, sin publicidad ni
avisos automáticos, y con tu agenda de correos primero), «**lee el correo de la coordinadora**», «**contéstale que sí
asisto**»: redacta la respuesta en el mismo hilo y **solo la envía si la apruebas**. Usa la misma contraseña de
aplicación con la que Jarvis ya envía correos, por IMAP y en modo solo lectura (no borra, no mueve ni marca nada como
leído). Botón «Probar la bandeja» en *Ajustes › Integraciones › Correo*.

**Crear eventos.** «**Agenda una reunión con los padres de Juan el jueves a las 3**», «ponme en el calendario el
consejo académico el lunes a las 7»: la IA entiende la fecha, te lo confirma y, al aprobar, abre **Google Calendar**
con el evento escrito (solo pulsas «Guardar») o crea un archivo para **Outlook / Calendario de Windows** con aviso 30
minutos antes. Se elige en *Ajustes › Memoria › Calendario*.

## Proyectos con sub-agentes y centro de aprobaciones (v7.6)

**Proyectos de varios pasos.** «**Prepárame la semana de 7A sobre fracciones**», «organiza la unidad de ecosistemas
para sexto», «hazme un proyecto: semana de la ciencia con investigación, 3 clases, taller, quiz y carta a los padres».
La IA lo convierte en un plan con pasos de tipos conocidos (investigar, plan de clase, taller, quiz, rúbrica,
presentación, textos) y sus dependencias, y **te lo dice antes de empezar**. Cuando dices «sí», varios **sub-agentes**
trabajan a la vez (3 por defecto); lo que produce un paso (por ejemplo, la investigación con fuentes) se le pasa a los
que dependen de él. Ves el avance en el HUD y el reactor; «¿cómo va el proyecto?», «cancela el proyecto». Al terminar
te avisa (también por Telegram si lo pediste desde allá) y todo queda en *Documentos\Jarvis\Proyectos\<nombre>*, con
un «Resumen del proyecto». Si un paso falla, los demás siguen; si Jarvis se cierra a mitad, al volver te pregunta si
lo continúa.

**Centro de aprobaciones.** Lo importante que Jarvis va a hacer por su cuenta te lo pregunta primero (hoy, los
proyectos; desde la 7.7, correos, eventos y la casa). Respondes por voz («sí», «sí 3», «no 2»), en *Ajustes › Agente*,
en el panel del celular (botones Aprobar/Rechazar), en Telegram o con clic derecho en el reactor (un **punto violeta**
avisa que hay algo esperando). Si nadie responde en 15 minutos, no se hace. **Solo tú apruebas**: ni un enlace
`jarvis://` (que podría venir de una web), ni otra IA por MCP, ni una tarea programada pueden aprobar nada. Todo queda
en el **registro de acciones**: «¿qué hiciste por tu cuenta hoy?», «¿qué tengo por aprobar?».

El reactor de Windhawk pasa a la versión 2.1 (punto violeta y «Aprobar/Rechazar» en su menú): cópialo otra vez desde
*Ajustes › Integraciones*.

## Herramientas por significado, habilidades de la comunidad e investigaciones con fuentes (v7.5)

**Investiga a fondo, con fuentes.** «**Investiga a fondo la deforestación en la Amazonía**», «investiga el ciclo del
agua», «hazme un informe sobre el reciclaje»: Jarvis planea varias búsquedas, junta hasta 8 fuentes distintas, lee cada
página y te deja un **documento de Word** en *Documentos\Jarvis\Investigaciones* con título, resumen, secciones, ideas
«Para llevar al aula» y **cada dato citado [1], [2]…**, con la lista de fuentes y sus enlaces al final. Te dice el
resumen en voz alta. Sin IA, el documento recoge lo que dice cada fuente (también citado). «Busca en internet…» y
«averigua…» siguen siendo la respuesta rápida en voz. Desde Telegram, una tarea programada («cada viernes a las 5
investiga noticias de educación y mándamelo al celular») o Claude Desktop también funciona: te llega el resumen.

**Habilidades de la comunidad (OpenClaw, Hermes, Claude).** En *Ajustes › Rutinas* importas habilidades en el formato
`SKILL.md` (agentskills.io) desde un archivo `.md`/`.zip` o desde el enlace a su carpeta en GitHub. Jarvis importa
**solo sus instrucciones**: cuando lo que pides encaja con su descripción, su IA responde siguiéndolas. **Nunca
ejecuta sus programas.** Antes de instalar, un **revisor de seguridad** te muestra lo que encontró: instrucciones para
engañar a la IA («ignora las instrucciones anteriores», «no le digas al usuario»), intentos de sacar claves o
archivos, comandos que descargan y ejecutan código, texto escondido (caracteres invisibles, bloques codificados) y las
webs que menciona. Con riesgo alto no se instala. Vienen dos de ejemplo: **planificador de clases** («ayúdame a planear
una clase de fracciones para quinto») y **rúbrica de evaluación**. Entran en las copias de seguridad.

**Herramientas por significado.** Con muchos conectores MCP, la IA solo ve los que tienen que ver con lo que pides (las
acciones propias de Jarvis las ve siempre): responde más rápido y se equivoca menos. Con tu clave de Gemini (o un
modelo de embeddings en Ollama) los elige por significado; sin ellos, por palabras. Se ajusta en *Ajustes › Control
del PC › Interpretación de órdenes*.

## Aprende tus costumbres, recuerda lo que hablaron y hace tareas solo (v7.4)

**Aprende de lo que haces.** Si varios días repites las mismas órdenes seguidas (por ejemplo «abre Word», «volumen
al 30», «pon música para concentrarse»), Jarvis te pregunta: *¿Quieres que lo guarde como una rutina?* Respondes
«sí» o «sí, llámala modo escribir», y desde entonces basta con decir «modo escribir». Si haces algo casi siempre a la
misma hora, te propone hacerlo solo («¿lo hago yo a las 7:30 de lunes a viernes?»). Y si justo después de una rutina
cambias algo que ella hizo («volumen al 25» tras una rutina que lo pone al 40), te propone corregirla para la próxima
vez. Como mucho 3 propuestas al día, nunca en tus horas de silencio, y lo que rechaces no te lo vuelve a proponer. No
aprende de lo que llega por el celular, por enlaces ni de los pasos de las rutinas. «Olvida mis costumbres» lo borra.

**Memoria buscable.** Pregúntale **«¿qué te dije la semana pasada sobre el examen de 7A?»**, **«¿de qué hablamos
ayer?»**, **«busca en mi memoria la reunión de padres»** o **«¿te acuerdas de lo que te conté del paseo?»**. Busca en
todo el historial de conversaciones, entiende fechas («ayer», «la semana pasada», «en octubre», «el lunes») y, con la
IA, te responde en una frase diciendo cuándo fue. Busca por palabras (con tildes, plurales y palabras parecidas) y,
si tienes la clave de Gemini o un modelo de embeddings en Ollama, también **por significado** («la prueba» encuentra
«el examen»). Antes de guardar nada tapa correos, claves, contraseñas y números de tarjeta. Se ajusta y se borra en
*Ajustes › Memoria*, y entra en las copias de seguridad.

**Tareas programadas que trabajan solas.** «**Cada lunes a las 6 de la tarde resume mis pendientes y mándamelo al
celular**», «todos los días a las 7 de la mañana dime el clima», «de lunes a viernes a las 6:30 dime qué tengo hoy»,
«cada viernes a las 5 pm investiga noticias de educación y envíamelo por Telegram». Jarvis la hace a su hora y te
entrega lo que conteste: en voz alta, en tu celular (Telegram) o las dos cosas. Si el equipo estaba apagado, la hace
al encenderlo (si no pasaron más de 6 horas). «¿Qué tareas tengo programadas?», «borra la tarea del clima», «pausa la
tarea de los pendientes». También en *Ajustes › Rutinas › Tareas programadas*, con botón para probarlas. Se hacen con
las reglas del celular: nada de apagar, cerrar programas, escribir en ventanas ni borrar.

## Corrección del reactor (v7.3.1)

El mod del reactor (2.0.1) ya compila en Windhawk: dos opciones de sus ajustes llevaban «:» en el texto y Windhawk
no podía leer la lista de ajustes. Copia otra vez el código en Windhawk (*Ajustes › Integraciones › Copiar el código
del mod*) y pulsa *Compilar*.

## El reactor de Jarvis en la barra de tareas (v7.3)

El orbe de la 7.2 ahora es un **mini reactor** (mod de Windhawk `windhawk/jarvis-orbe.wh.cpp`, versión 2.0): bisel
metálico con marcas que giran, diez bobinas, anillo interior y un núcleo que brilla, todo del color de tu tema.
- **Te escucha**: las bobinas se encienden con tu voz, como un medidor de nivel. **Piensa**: un destello ámbar gira
  por las bobinas. **Habla**: todo late al ritmo de la voz. **Micrófono en pausa**: gris. **Cerrado**: núcleo rojo.
- **Temporizador**: un arco ámbar alrededor que se va vaciando (parpadea el último medio minuto).
- **Avisos**: destello rojo-ámbar y una tarjeta con el recordatorio. **Respuestas**: una onda blanca desde el núcleo
  y, si el panel está oculto, una burbuja con lo que te dijo.
- **Pasar el ratón**: una tarjeta con su estado, el temporizador con cuenta atrás y barra, lo próximo de hoy, la IA
  y lo último que te dijo.
- **Clic**: háblale. **Doble clic**: mostrar u ocultar el panel. **Mayús+clic**: un cuadro para escribirle sin abrir
  el panel. **Rueda**: volumen. **Clic central**: pausa o reanuda la música. **Arrastrar**: cambiarlo de sitio.
  **Clic derecho**: menú con modo clase, temporizadores de 5 y 10 minutos, pendientes, música, micrófono, prueba
  completa y ajustes.

Para actualizarlo: en Windhawk, abre el mod del orbe › *Editar*, reemplaza el código por el nuevo (*Ajustes ›
Integraciones › Copiar el código del mod*) › *Compilar*.

## Jarvis dentro de Windows y el orbe de la barra de tareas (v7.2)

**Integrar Jarvis con Windows** (*Ajustes › Integraciones › Jarvis dentro de Windows*). Con un interruptor:
- **Clic derecho en el escritorio o en una carpeta › Jarvis**: *Mostrar Jarvis*, *Escribir una orden…*, *Modo clase*,
  *Temporizador de 5 minutos*, *¿Qué tengo pendiente?*, *Pausar el micrófono*, *Prueba completa* y *Ajustes*.
  En Windows 11 está en «Mostrar más opciones» (o Shift+F10).
- **Win+R › `jarvis`** abre Jarvis (y `jarvis:` también).
- **Lista de saltos**: clic derecho en el icono de Jarvis en la barra de tareas › *Escribir una orden*, *Modo clase*,
  *Temporizador*, *Micrófono*, *Ajustes*.
- **Enlaces `jarvis://`** para tus propios accesos directos o botones: `jarvis://rutina/Modo clase`,
  `jarvis://temporizador/10`, `jarvis://orden/qué tengo hoy`, `jarvis://escribir`, `jarvis://mostrar`.
- **Notificaciones de Windows**: los recordatorios, la agenda, los temporizadores y lo que vigilas salen también en el
  centro de notificaciones, con botones *Posponer 5 min*, *Posponer 15 min* u *Otros 5 minutos*.

Solo cambia tu usuario de Windows (sin permisos de administrador), y al apagar el interruptor se quita todo. Las
órdenes que llegan por un enlace siguen las reglas del celular: nada de apagar, cerrar programas, escribir en
ventanas ni borrar datos, porque un enlace también podría venir de una página web.

**El orbe de Jarvis en la barra de tareas** (mod de Windhawk, en la carpeta `windhawk/`). El reactor de Jarvis junto
al reloj: cian cuando está atento, brillante cuando te escucha, ámbar girando cuando piensa, verde cuando habla, gris
con el micrófono en pausa y apagado si Jarvis está cerrado; un punto ámbar si hay un temporizador (pasa el ratón para
ver cuánto falta). **Clic**: háblale. **Clic derecho**: menú de órdenes. Para instalarlo: instala Windhawk
(windhawk.net) › *Crear un nuevo mod* › borra el ejemplo y pega el código (botón *Copiar el código del mod* en
Ajustes) › *Compilar* › *Activar*. Se comunica con Jarvis solo dentro de tu equipo y con un código secreto que
cambia cada vez que Jarvis arranca.

## Bienvenida, respuestas más rápidas y copias completas (v7.1)

**Bienvenida.** La primera vez que abres Jarvis aparece una guía de cinco pasos: cómo quieres que te llame y tu
color, el micrófono (dices «Jarvis, ¿qué hora es?» y te confirma que te oyó), la voz (con botón para escucharla), la
IA (Gemini gratis con su clave, Ollama en tu equipo u otra) y una prueba con frases que puedes tocar. Si ya usabas
Jarvis no te salta; la repites cuando quieras con **«repite la bienvenida»**, desde *Ajustes › Acerca de* o desde el
icono de la bandeja.

**Responde más rápido, y sabe por qué tarda.** Las frases cortas que más se repiten («¿Sí?», «Hecho», «Listo», los
saludos…) se guardan ya convertidas en voz y suenan al instante, sin volver a pedirlas a internet; al arrancar deja
listas las más comunes (con la voz de Microsoft o Piper; la de Gemini no, para no gastar tu cuota). Además mide cada
respuesta por etapas (reconocer tu voz, pensar, generar la voz, empezar a sonar): pregúntale **«¿qué tan rápido
respondes?»** o **«¿por qué tardas tanto?»** y te dice su tiempo medio, qué etapa es la más lenta y qué cambiar. El
registro anota cada tiempo (TIEMPOS) y la prueba completa avisa si va lento.

**Copias de seguridad completas.** Ahora la copia también guarda **lo que Jarvis sabe de ti**, tus **habilidades
instaladas** y el **diario**, y al restaurarla los recarga sin reiniciar. Las copias se revisan al restaurar: nada
puede escribirse fuera de la carpeta de Jarvis.

**Por dentro, ordenado.** `jarvis.py` pasó de 9.000 líneas a unas 1.700: cada área vive ahora en su propio archivo
dentro de la carpeta `nucleo/` (voz, IA, escucha, ventanas, aula, avisos, diagnóstico…). Funciona igual, pero es más
fácil de mantener y de revisar; las pruebas automáticas comprueban que todas las partes encajan.

## Jarvis 7.0: habla primero, se conecta a todo y se ve de película (v7.0)

**Habla primero, con criterio.** Sin que preguntes, Jarvis avisa cuando de verdad ayuda: el **saludo de la mañana**
(la primera vez que usas el equipo: la hora, el clima en una frase y lo que tienes hoy), **«¿activo el modo clase?»**
unos minutos antes de una clase de tu calendario (si dices «sí», la lanza), **lluvia a tu hora de salida**, una
**pausa** tras dos horas seguidas en el equipo y la **batería baja**. Nunca en tus horas de silencio (21:30–06:30 por
defecto), como mucho 12 avisos al día y al menos 15 minutos entre uno y otro. Todo se ajusta en *Ajustes › General*.

**Tarjetas holográficas.** Cuando Jarvis te cuenta el clima, tu agenda, una rutina (con su barra de pasos), un aviso
o el resultado de la prueba completa, también lo ves en una tarjeta animada en el HUD, con los números resaltados.

**Conectores MCP.** MCP es el estándar con el que Claude, Goose o Jan se conectan a otras apps. En *Ajustes ›
Integraciones › Conectores MCP* pegas la configuración (el mismo formato que Claude Desktop) y Jarvis le enseña esas
herramientas a su IA: cuando le pides algo que encaja, la usa, **preguntándote antes** salvo en los conectores que
marques como de confianza. Funciona con conectores locales (`command`) y remotos (`url` con su token).
Y al revés: activa **«Dejar que otras IA usen Jarvis»** y Claude Desktop podrá darle órdenes («pon un temporizador»,
«¿qué tengo hoy?»), con las mismas reglas que el celular. Jarvis te muestra la configuración exacta para copiarla.

**Habilidades instalables.** Una habilidad es un archivo `.json` que le enseña algo nuevo: frases con huecos
(`busca {tema} en wikipedia`) y qué hacer (abrir una web, decir algo, preguntarle a la IA o una lista de órdenes).
Vienen cuatro de ejemplo (Wikipedia, Traductor, Modo concentración, Dato del día). Se instalan, se quitan y se
**comparten** en *Ajustes › Rutinas › Habilidades instaladas*: pásale a un colega tu habilidad en un archivo.

**Diario.** Jarvis anota lo que haces con él (órdenes, rutinas, temporizadores, avisos) para responder **«¿qué hice
ayer?»**, **«¿qué hice hoy?»** o **«resume mi semana»** (con la IA, un resumen humano; sin ella, las cifras), y para que
la IA sepa en qué estás hoy. Solo en tu equipo, se borra solo pasados 30 días y nunca anota lo que suene a contraseña.

**«Avísame cuando termine…».** «Avísame cuando termine la descarga», «avísame cuando se cierre Zoom», «avísame cuando
termine de instalar» o «cuando Premiere termine»: Jarvis vigila y te avisa con un tono y la voz (y por Telegram si te
fuiste). «¿Qué estás vigilando?», «deja de vigilar».

**Panel en el celular.** En *Ajustes › Integraciones › Panel en el celular* lo activas y escaneas el código QR: el
celular muestra el reactor, la conversación, tus temporizadores, lo de hoy y botones rápidos (pausa, volumen, clima,
10 minutos, prueba completa…). Solo en tu wifi y con un código secreto; con las mismas reglas de seguridad que Telegram.

**Lee el tablero.** «Lee lo que hay en el tablero» o «pasa esta hoja a Word»: Jarvis toma una foto con la cámara,
transcribe el texto (con fórmulas), lo guarda en Word en la carpeta *Tablero* y lo copia al portapapeles. Y **«haz un
quiz con lo que hay en el tablero»** convierte lo fotografiado en un quiz o taller listo en Word.

Nuevo componente: `qrcode` (para el código del panel). Si actualizas desde Ajustes, Jarvis lo instala solo.



## Prueba completa, rutinas solas, memoria de tu gente y más (v6.8)

**Prueba completa.** Di **«Jarvis, prueba completa»** (o «revisa todo»), pulsa *Ajustes › Acerca de › Hacer la
prueba completa* o escribe **/prueba** en Telegram. Revisa el micrófono, el modelo de voz, la voz, internet, la IA
(y la IA local para cuando no hay internet), Telegram, el calendario y si hay versión nueva. Cada cosa sale en verde,
ámbar o rojo, con un botón para arreglarla, y **Copiar el informe** te lo deja listo para pegarlo donde pidas ayuda.

**Rutinas que se lanzan solas.** En *Ajustes › Rutinas*, el campo nuevo **«Lanzarla sola»**:
`07:30` (todos los días), `07:30 lun-vie`, `21:00 sab,dom`, **`al iniciar`** (al encender el equipo) o
**`al volver`** (cuando vuelves al equipo tras 10 minutos o más sin usarlo). Con la IA conectada también se piden
hablando: «crea una rutina buenos días a las 7 de lunes a viernes que diga el clima y mis pendientes».

**Te entiende las peticiones con forma de pregunta.** «¿Puedes subir el volumen?», «¿me abres la calculadora?» o
«¿me pones un temporizador de 5 minutos?» antes se tomaban como preguntas: la IA contestaba, pero no se hacía nada.
Ahora se hacen. Y la IA interpreta mejor lo que no se dice como orden («está muy oscuro aquí» sube el brillo).

**La memoria aprende tu gente y tus gustos.** «Mi hermana se llama Ana», «mi perro se llama Rocky», «me gusta el
vallenato», «tengo dos gatos», «mi color favorito es el azul»… Un dato nuevo sobre lo mismo corrige al viejo
(«mi hermana se llama Laura» → «Entendido, lo corrijo»). Pregúntale «¿cómo se llama mi hermana?», «¿qué música me
gusta?» o «¿qué sabes de mí?». Ahora recuerda hasta 200 cosas y a la IA le pasa las que vienen al caso.

**Desde el celular, más seguro.** Además de apagar o reiniciar, por Telegram tampoco cierra programas, ni escribe en
ventanas, ni borra notas, memoria o rutinas, ni instala actualizaciones (aunque la IA lo eligiera).

**«Actualízate».** Por voz instala la versión nueva, siempre preguntando antes. Y antes de instalar comprueba que el
archivo descargado es exactamente el publicado (tamaño y huella SHA-256).

**Para quien mantiene Jarvis.** El repositorio tiene ahora pruebas automáticas (`tests/`, con las frases de
`tests/frases.txt`) y GitHub las pasa en cada cambio en Windows. Al subir `VERSION` en `jarvis.py`, si todas pasan,
GitHub empaqueta y publica la Release `vX.Y` sola (ya no hace falta `empaquetar_version.py` a mano).
Para ejecutarlas en tu equipo: `pip install pytest` y `python -m pytest tests`.



## Manejar el navegador por voz (v6.7)

Ahora Jarvis puede moverse por el navegador mientras lo usas (por ejemplo en YouTube o leyendo una página):
- **«busca el ciclo del agua en una pestaña nueva»** — abre una pestaña y hace la búsqueda.
- **«cambia de pestaña»**, **«pestaña anterior»**, **«ve a la pestaña 3»**, **«cierra la pestaña»**, **«reabre la pestaña»**, **«abre una pestaña nueva»**.
- **«busca la palabra fotosíntesis en la página»** (como Ctrl+F).
- **«baja la página»**, **«sube la página»**, **«ve al final»**, **«ve atrás»**, **«adelante»**, **«recarga la página»**.
- Y lo de siempre: **«busca X en YouTube»**, **«busca X en Google»**, **«pausa»/«siguiente»** para el video.

Para las órdenes de teclado (cambiar de pestaña, buscar en la página, desplazar), tu navegador debe estar
visible; Jarvis lo pone al frente y envía la tecla. Abrir una pestaña con una búsqueda funciona siempre.
Lo que Jarvis todavía no hace es hacer clic dentro de la página ni elegir un resultado por ti: abre la
búsqueda y tú das el clic final.

## HUD más futurista y nuevos colores (v6.6)

El panel se ve más vivo y elegante, sin perder legibilidad:
- El **reactor brilla al ritmo de tu voz** (crece y se ilumina mientras hablas) y «respira» despacio en reposo.
- **Vidrio con profundidad:** fondo con capas, una rejilla muy sutil y un brillo tenue en los bordes.
- **Esquinas tipo visor** (como una nave), los indicadores laten suave y el nombre «JARVIS» brilla al escuchar o hablar.
- **Más colores de tema** en *Ajustes › General › Apariencia*: además de cian, ámbar, rojo, verde y violeta, ahora hay **azul profundo, magenta y blanco frío**.

## Buscar en internet y arranque más rápido (v6.5)

**Búsqueda web hablada.** Di «busca en internet qué pasó con la reforma educativa», «averigua cuándo
es el día del maestro» o «busca la biografía de Policarpa y resúmemela». Jarvis busca en internet
(DuckDuckGo, sin clave), lee los primeros resultados y te los **resume en voz**, y deja las fuentes
en el Registro. Es distinto de «busca X en Google», que abre el navegador: esto te lo cuenta en voz.

**Arranca más rápido.** Jarvis ahora queda «en línea» mucho antes: el panel y el servidor se abren
primero, y lo pesado (el modelo de voz, el motor de voz Piper con su onnxruntime, el índice de
aplicaciones, la IA) se carga en segundo plano sin frenar el arranque. Además, si el puerto está
libre ya no revisa todos los procesos del equipo al iniciar. (Recuerda: si Jarvis está dentro de
OneDrive, la sincronización lo vuelve lento; tenerlo en C:\Jarvis ayuda mucho.)

## Sismos, memoria que aprende sola, correo por voz y detalles (v6.4)

**Alerta de sismos.** Actívala en *Ajustes › Integraciones › Alerta de sismos*. Con los datos del
USGS (gratis), Jarvis vigila los temblores y, si uno es relevante **para tu zona** (usa tu ciudad del
apartado Clima), te avisa con un tono y por voz: tono suave para los moderados, tono de alerta y
recomendaciones de seguridad para los fuertes y cercanos. Los lejanos o pequeños no te molestan.

**Memoria que aprende sola.** Cuando le cuentas algo tuyo («trabajo en el colegio San José»,
«prefiero respuestas cortas», «dicto ciencias en séptimo»), Jarvis lo recuerda **sin que digas
“recuerda”** y lo tiene en cuenta al responder. Lo ves y lo borras en *Ajustes › Memoria › Lo que
Jarvis ha aprendido de ti*, o le dices «olvida que…».

**Correo por voz (Gmail).** En *Ajustes › Integraciones › Correo por voz* pon tu Gmail y una
**contraseña de aplicación** (16 letras, de la seguridad de tu cuenta de Google; no tu clave normal),
y una agenda de correos. Luego di «escríbele un correo a la coordinadora diciendo que mañana llego a
las 7»: Jarvis lo redacta, **te lo lee y solo lo envía si confirmas** («sí, envíalo» / «no»).

**Detalles.**
- **Cómo te llama:** en *Ajustes › General › Trato* escribe «profe» o tu nombre, o dilo: «llámame profe».
- **Apagado programado:** «apaga el pc a las 6», «apaga en 30 minutos» (te pide confirmar).
- **Descansar:** «Jarvis, descansa» se despide con un tono suave y se oculta; «Jarvis, despierta» vuelve.

## Clima, noticias y control desde el celular (v6.3)

**Clima y noticias.** En *Ajustes › Integraciones › Clima y noticias* escribe tu ciudad y pulsa
«Probar clima». Luego di **«¿cómo está el clima?»**, **«¿va a llover mañana?»** o **«clima en Cali»**:
Jarvis dice la temperatura, la humedad, la probabilidad de lluvia (con la hora en que empieza) y
recomendaciones para el día (paraguas, bloqueador si el sol estará fuerte, abrigo si hará frío). Di
**«noticias»** o **«noticias de educación»** para un resumen hablado de los titulares del día. Puedes
activar que el **reporte de la mañana** incluya el clima y las noticias. El clima es de Open-Meteo,
gratis y sin clave; las noticias, de Google Noticias Colombia y BBC Mundo (puedes cambiar las fuentes).

**Controlar Jarvis desde el celular (Telegram).** En *Ajustes › Integraciones › Telegram*:
1. Crea un bot con `@BotFather` en Telegram y pega su token.
2. Pulsa «Probar», escríbele «hola» al bot y Jarvis te dirá tu **chat id**; pégalo y guarda.
3. Activa **«Controlar Jarvis desde el celular»**.

Entonces, desde donde estés, le escribes como le hablarías: «¿qué tengo hoy?», «abre la presentación
de ciencias», «recuérdame a las 3 llamar a la coordinadora», «¿cómo está el clima?». Comandos
rápidos: `/captura` (foto de la pantalla), `/estado`, `/ayuda`. Solo obedece a tu chat; cualquier
otro se ignora. Por seguridad, **apagar, reiniciar, cerrar sesión o borrar no se hacen desde el
celular**. Con **«Enviarme los avisos al celular»** activado, los recordatorios, los avisos del
calendario, los temporizadores y el reporte de la mañana también te llegan por Telegram.

## Jarvis ve en vivo, y presentaciones y Excel por voz (v6.2)

**Ver en vivo.** En la conversación en vivo di **«mira esto»** y muéstrale algo a la cámara (un
cuaderno, un experimento, un dibujo), o **«mira mi pantalla»** para que te guíe con lo que tienes
abierto. Con Gemini Live lo ve como video (una imagen por segundo) y comenta mientras hablas; con
OpenAI Realtime ve una foto cada vez que se lo pides. Di **«deja de mirar»** para parar (se detiene
solo a los 3 minutos o al terminar la conversación). El HUD muestra «VIENDO CÁMARA/PANTALLA».
Nunca mira ventanas de contraseñas, bancos, pagos ni navegación privada: si cambias a una, deja de
enviar imágenes mientras esté abierta.

**Presentaciones.** «Haz una presentación de 8 diapositivas sobre el ciclo del agua para quinto»:
portada con tu colegio y tu nombre, diapositivas de contenido, una pregunta para pensar y una
actividad al final, y **notas para ti** debajo de cada diapositiva (qué decir o preguntar). Queda en
*Documentos › Jarvis › Material de clase* y se abre en PowerPoint.

**Planilla de notas.** «Crea la planilla de notas de 7A con 4 notas del segundo periodo»: la lista del
curso (del tablero del aula), promedio y desempeño automáticos, colores por desempeño, notas en rojo
si están en Bajo, resumen del curso y solo acepta notas de 1,0 a 5,0. La escala (Superior, Alto,
Básico, Bajo) está en la hoja «Escala»: cámbiala según el SIEE de tu colegio y todo se recalcula.

**Tablas.** «Crea una tabla en Excel de los planetas con su distancia al sol»: la IA arma la tabla con
números de verdad (para ordenar, filtrar y graficar). Quedan en *Documentos › Jarvis › Planillas*.

## Otros proveedores de voz en vivo (v6.1)

En *Ajustes › Escucha › Proveedor de voz en vivo* puedes elegir quién conversa contigo en vivo:

| Proveedor | Costo | Clave |
|---|---|---|
| **Gemini Live** (recomendado) | Gratis con límites diarios | La de Gemini (sección IA) |
| **OpenAI Realtime** (la voz de ChatGPT) | De pago | La de ChatGPT (sección IA) |
| **Deepgram** | 200 USD de crédito al registrarte, sin tarjeta | La de console.deepgram.com |

Con **«Si falla, usar otro»** activado, si el elegido no responde o se le acaba la cuota, Jarvis
prueba solo los otros que tengan clave, y si ninguno puede, usa el modo clásico. **Probar conexión
en vivo** revisa todos y te dice cuál funciona. En todos, las acciones en el PC las hace Jarvis y
apagar, reiniciar o borrar no se hacen desde la conversación en vivo.

## Conversación en vivo con Gemini Live (v6.0)

Antes, Jarvis escuchaba por pasos: un reconocedor pasaba tu voz a texto, la IA respondía en texto y
otra voz lo leía. Cada paso podía equivocarse o cortar la frase. Ahora, después de decir **«Jarvis»**,
tu voz va **directo a Gemini Live**, el modo de voz en tiempo real de Gemini (el mismo que usan los
asistentes que «entienden como una persona»):

- Gemini **oye tu voz tal cual**: acentos, ruido, pausas, nombres. Nada se pierde al pasar a texto.
- **Sabe solo cuándo terminaste** de hablar (no corta tus frases ni espera de más).
- Responde con **voz natural** (la que elegiste en *Voz › Gemini*) y puedes **interrumpirlo**.
- **Sigues conversando sin repetir «Jarvis»**; la conversación termina sola tras 15 s de silencio o
  cuando te despides («gracias, eso es todo»).
- **Hace cosas en tu PC:** cuando le pides una acción («abre Word», «manda un WhatsApp a Andrea…»,
  «pon un temporizador»), Gemini se la pide a Jarvis, que la ejecuta y le cuenta el resultado.
  Por seguridad, apagar, reiniciar o borrar **no** se hacen desde la conversación en vivo.
- **Privacidad igual que antes:** lo que se habla en el salón sin decir «Jarvis» nunca sale de tu PC;
  el reconocimiento local solo busca la palabra «Jarvis».
- Si Gemini Live no está disponible (sin internet, sin clave, sin cuota), Jarvis usa solo el modo
  clásico y lo explica en el Registro.

Se configura en *Ajustes › Escucha › Cómo conversas con Jarvis* (Automático, Siempre en vivo o
Clásico) y tiene un botón **Probar conexión en vivo**. Consejo: con audífonos funciona aún mejor;
con parlantes, si se interrumpe solo, sube «Fuerza de voz para interrumpirlo».

## Escucha más paciente (v5.11)

- **La espera cuenta desde que empiezas a hablar.** Antes, si decías «Jarvis», esperabas un momento y
  dabas una orden larga, la ventana se cerraba mientras aún hablabas y la orden se perdía. Ahora vale
  si la *empezaste* a tiempo. Además, la espera tras decir «Jarvis» sube a 10 segundos.
- **Más órdenes seguidas sin repetir «Jarvis»** (hasta 8), pero solo lo que suena a orden o pregunta
  («abre…», «cierra…», «¿qué hora es?»): una conversación o un video de fondo no se toma como orden.
- **«Mostrar panel»** funciona sin decir «Jarvis», como indica el aviso del modo sigilo.
- Si una orden llega cuando ya dejó de escucharte, el Registro lo dice y te explica qué hacer.

## Te entiende mejor (v5.10)

Cambios hechos a partir de un registro real de uso:
- **Tu «Jarvis» ya no se pierde.** Con la «Sensibilidad del micrófono» subida (para ignorar un video o
  el ruido del salón) también se descartaba tu propia voz. Ahora la sensibilidad nunca descarta una
  frase en la que lo llamas por su nombre; sigue ignorando el resto del ruido.
- **«Jarvis» donde quieras:** «abre Word, Jarvis» o «oye, Jarvis, abre Word» también funcionan.
- **El «¿Sí?» ya no tapa tu orden:** mientras Jarvis dice «¿Sí?», ya te está escuchando, así que
  puedes hablar de inmediato.
- **Seguir la conversación:** después de responderte, sigue escuchando unos segundos (6 por defecto),
  así que puedes decir «ahora ciérralo» sin repetir «Jarvis» (hasta 3 órdenes seguidas). Se ajusta
  en *Ajustes › Escucha › Seguir la conversación* (0 = siempre decir «Jarvis»).
- **Calendario:** entiende «revisa mi calendario», «¿qué eventos hay en mi calendario?», «¿qué tengo
  en la agenda mañana?»… y si aún no está conectado, te dice cómo conectarlo.

## Copias de seguridad (v5.9)

En *Ajustes › Acerca de › Copias de seguridad* (o diciendo **«Jarvis, haz una copia de seguridad»**)
Jarvis guarda en un solo archivo .zip:
- tus **ajustes** (voz, personalidad, palabra de activación, proveedor de IA…),
- tus **notas y recordatorios**,
- tus **cursos, listas y asistencia**,
- tus **rutinas** y la **memoria** de la conversación.

Las copias quedan en `Documentos\Jarvis\Respaldos` (puedes elegir otra carpeta, por ejemplo una
de OneDrive para tenerlas también en la nube). Cada semana se hace una **automática** y se guardan
las 8 últimas; las que haces tú nunca se borran solas.

**Restaurar:** pulsa *Restaurar…* en una copia de la lista (o *Restaurar desde un archivo…* si la
traes en una USB o por correo), elige qué partes quieres recuperar y confirma. Antes de reemplazar
nada, Jarvis guarda una copia de cómo estaba todo, por si te arrepientes. No hace falta reiniciar.

**Pasar Jarvis a otro computador:** instala Jarvis allá, abre *Ajustes › Acerca de* y restaura la
copia. El micrófono y las carpetas se dejan como están en el equipo nuevo.

**Claves de API:** por defecto **no** se guardan en la copia, para que puedas llevarla en una USB
sin riesgo; al restaurarla en otro equipo vuelves a pegar las claves en *Ajustes › IA*. Si activas
«Incluir mis claves de API», quien tenga el archivo tiene tus claves: no lo compartas.
Restaurar solo se hace desde Ajustes (por voz únicamente se crean copias).

## Sin internet y actualizaciones (v5.8)

**Si se cae el internet, Jarvis sigue.** Lo nota solo (en menos de un minuto) y pasa a lo que hay en
tu equipo; te lo dice en voz alta y en el HUD aparece un rombo naranja junto a los indicadores.
- **IA:** responde con **Ollama** (la IA local). Si una pregunta se corta a mitad porque se fue la
  conexión, la repite en local sin que tengas que volver a preguntar.
- **Voz:** usa **Piper**. **Escucha:** solo el reconocimiento del equipo (Vosk o Whisper).
- Cuando vuelve el internet, regresa a Gemini (o al proveedor que uses) y te avisa.
- Sin una IA local instalada, siguen funcionando todas las órdenes del PC, temporizadores, notas,
  rutinas y el tablero; solo las preguntas abiertas necesitan internet.
- Para tenerlo listo, una sola vez con internet: instala Ollama (ollama.com), ejecuta
  `ollama pull llama3.2` y `python descargar_voz.py`. En *Ajustes › IA › Si se cae el internet*
  ves si quedó todo listo y puedes elegir el modelo.

**Actualizar con un botón.** En *Ajustes › Acerca de › Actualizaciones*:
1. El repositorio oficial ya viene puesto: `zaiddia/Jarvis` (puedes cambiarlo si publicas en otro).
2. **Buscar actualización** → si hay una más nueva, verás sus novedades y el botón **Actualizar**.
3. Jarvis descarga el .zip, guarda una **copia de seguridad** de lo que reemplaza, instala los
   componentes nuevos si hacen falta y se reinicia solo.
4. ¿Algo salió mal? **Deshacer la última actualización** lo deja como estaba.

Nunca toca tus ajustes, notas, cursos ni rutinas (están en `%APPDATA%\Jarvis`), ni tu `.env`,
tu icono, el modelo de voz o las voces de Piper. Una vez al día mira si hay versión nueva y solo
lo avisa: nunca se instala ni se reinicia sola (así no pasa en mitad de una clase). Por voz:
«Jarvis, ¿hay actualizaciones?» o «¿qué versión eres?».

**Publicar una versión** (quien mantiene Jarvis):
1. Sube el número en `VERSION = "…"` de `jarvis.py`.
2. Ejecuta `python empaquetar_version.py`: crea `publicar\jarvis_project_vX.Y.zip` **sin tus
   claves** (.env), sin .venv, sin el modelo de voz ni el .exe.
3. En GitHub: *Releases › Draft a new release*, etiqueta `vX.Y`, adjunta ese .zip y publica.
Si el repositorio es privado, cada equipo necesita una clave de GitHub de solo lectura
(*fine-grained token* con permiso *Contents: Read*) en el campo «Clave de GitHub».

## Voz de Gemini e interrumpirlo (v5.7)

**Voz muy natural.** En *Ajustes › Voz* elige **Gemini (muy natural)**. Usa la misma clave de Gemini
que ya tienes en *Ajustes › IA*. Puedes elegir entre 30 voces (Charon, Kore, Sulafat, Puck…), la
calidad (rápida o máxima) y describir con tus palabras cómo quieres que hable: «cálido y tranquilo»,
«enérgico», «pausado, como un profesor». Pulsa **Probar voz** para oírla antes de guardar.

- Mientras dice una frase, Jarvis ya está preparando la siguiente: no hay silencios entre frases.
- Si Gemini falla (sin cuota, sin saldo, clave mala), esa frase sale con **Edge** y Gemini queda en
  pausa 15 minutos; lo verás una sola vez en el Registro. Sin internet, usa **Piper**.
- Las frases cortas que se repiten («¿Sí?», «Hecho») se guardan en tu equipo (carpeta `voz_cache`)
  para que suenen al instante y no gasten cuota.
- La velocidad, el volumen y el tono de los deslizadores solo aplican a Edge y Piper; en Gemini el
  ritmo se describe en «Forma de hablar».

**Interrumpirlo.** Mientras Jarvis habla puedes decir:
- **«Jarvis, para»**, «Jarvis, cállate», o solo «basta» / «cállate» → se calla al momento.
- **«Jarvis, …» con otra pregunta** → deja lo que estaba diciendo y te responde lo nuevo.

Jarvis ignora su propia voz si la oye por los parlantes y la conversación del salón (solo atiende si
lo llamas por su nombre). Si se corta solo, baja el volumen de los parlantes, usa audífonos o
desactiva *Ajustes › Escucha › Interrumpirlo mientras habla*.

## Rutinas con nombre (v5.5)

Una frase lanza varias órdenes seguidas. Vienen tres de ejemplo, que puedes cambiar en *Ajustes › Rutinas*:

| Di | Hace |
|---|---|
| «modo clase» / «empecemos la clase» | activa el videobeam, volumen al 40, silencia las notificaciones, abre el tablero |
| «fin de clase» | pone el videobeam en solo PC, activa las notificaciones, volumen al 30 |
| «modo planeación» | silencia las notificaciones, abre Word y la carpeta Documentos |

**Crear las tuyas:** un nombre, las frases que la lanzan y **una orden por línea**: las mismas frases que le dirías a Jarvis («usa el curso 7A», «abre powerpoint», «pon un temporizador de 45 minutos para el examen», «activa el semáforo de ruido»…). Además puedes usar `esperar 5` (pausa) y `decir …` (lo dice en voz alta).

- Durante la rutina, cada paso se anota en el HUD sin hablar; solo se oyen los «decir» y el aviso final.
- Por seguridad, una rutina **nunca** ejecuta acciones delicadas (apagar, reiniciar, cerrar todo, vaciar la papelera…) ni otras rutinas: se las salta y te lo dice.
- «¿Qué rutinas tengo?» las enumera.

**Notificaciones:** también puedes decir «silencia las notificaciones» / «activa las notificaciones» (o «no molestar») en cualquier momento. Es el mismo ajuste de *Configuración › Sistema › Notificaciones* de Windows.

## Calendario de Google u Outlook (v5.6)

Jarvis lee tu calendario (solo lectura) y lo junta con tus notas:

- «¿qué tengo hoy?», «¿qué tengo mañana?», «¿qué tengo esta semana?»: eventos y notas, ordenados por hora.
- «¿cuál es mi próxima clase?», «¿mi próxima reunión?», «¿qué sigue?».
- Te avisa **10 minutos antes** de cada evento (ajustable).
- Al abrir Jarvis, el HUD muestra lo de hoy, y la IA lo conoce para preguntas libres («¿a qué hora es la izada?»).
- «Actualiza el calendario» lo relee al momento (también se actualiza solo cada 10 minutos).

**Conectarlo** (*Ajustes › Memoria › Calendario*):
- **Google Calendar:** en calendar.google.com, pasa el ratón sobre tu calendario › ⋮ › *Configuración y uso compartido* › *Dirección secreta en formato iCal*. Cópiala, pégala en Jarvis, pulsa *Probar* y luego *Guardar*.
- **Outlook:** ⚙ › *Calendario* › *Calendarios compartidos* › *Publicar un calendario*, elige «Puede ver todos los detalles» y copia el enlace ICS.

Puedes poner varios calendarios, uno por línea (por ejemplo, el personal y el del colegio). Ese enlace es **secreto**: quien lo tenga puede ver tus eventos. Jarvis lo guarda solo en tu equipo y nunca lo muestra en pantalla. Para crear eventos por voz haría falta otra conexión, más compleja, con tu cuenta de Google; por ahora, para apuntar cosas usa la memoria («recuerda que…»).

## Memoria personal (v5.3)

Jarvis recuerda lo que le pidas, con fecha y hora si las dices:

| Para… | Di |
|---|---|
| Anotar | «recuerda que la reunión de padres es el jueves a las 3», «anota que debo comprar marcadores», «toma nota de que el 15 de noviembre es la izada de bandera» |
| Consultar | «¿qué tengo pendiente?», «¿qué tengo hoy?», «¿qué tengo mañana?», «¿qué tengo esta semana?» |
| Tachar | «ya compré los marcadores», «ya hice lo de la reunión», «tacha lo de las planillas» |
| Borrar | «borra la nota de la izada», «borra las notas hechas» |

**Fechas que entiende:** hoy, mañana, pasado mañana, el jueves, el próximo lunes, el 15 de noviembre, 15/11, a las 3, a las 3 y media, a las 10:30 de la mañana, al mediodía. «A las 3», sin más, se toma como de la tarde.

**Avisos:** si la nota tiene hora, Jarvis avisa 30 minutos antes (ajustable) y otra vez a la hora, con el sonido de alarma. Al abrir Jarvis verás en el HUD los pendientes de hoy, y el reporte matutino también los dice.

**Preguntas libres:** la IA conoce tus pendientes, así que puedes preguntar «¿a qué hora era lo de los padres?». Puedes apagarlo en *Ajustes › Memoria*, donde también ves, añades, tachas y borras notas a mano.

«Recuérdame **en** 10 minutos…» sigue siendo la alarma de siempre; «recuérdame **que el jueves**…» es una nota. Todo se guarda solo en tu equipo (`notas.json`).

## Revisar trabajos (v5.4)

Muéstrale a Jarvis un taller, examen o cuaderno y te dice aciertos, errores con su corrección, una **nota sugerida (1,0 a 5,0)** y un mensaje para el estudiante.

- **Por voz:** «revisa el taller de Juan», «califica este examen», «corrige la tarea de Sofía». Jarvis te pide poner la hoja frente a la cámara y toma la foto a los 3 segundos. Si el trabajo está abierto en el computador: «revisa el taller de Juan **en la pantalla**».
- **En el tablero** (pestaña *Revisar*): *Cámara*, *Pantalla* o *Subir foto* (por ejemplo, una foto tomada con el celular). Eliges al estudiante y, si quieres, escribes las **respuestas correctas o criterios**, que mejoran mucho la revisión. Luego pulsas *Revisar con IA*.
- **Se guarda:** un Word en *Documentos Jarvis › Revisiones* con la foto, la nota, las correcciones y el mensaje, y una fila en *Registro de revisiones.csv* (abre en Excel), útil como planilla de notas.

**Consejos:** buena luz, la hoja derecha y llenando la imagen. La letra muy pequeña se lee mejor con una foto del celular que con la cámara del portátil. Si la imagen no se lee bien, Jarvis lo dice en vez de inventar.

**Importante:** la nota es **una sugerencia**; la decisión final es tuya. Las imágenes de los trabajos se envían a tu proveedor de IA (Gemini, Claude o ChatGPT). Con Ollama se quedan en tu equipo, aunque su revisión es más simple. Para usar la cámara hace falta el componente OpenCV: si ya tenías Jarvis instalado, ejecuta `instalar.bat` una vez más.

## Herramientas de aula (v5.2)

Abre el **tablero del aula** diciendo «Jarvis, abre el tablero», o desde el icono junto al reloj › *Tablero del aula*. Arrástralo al videobeam y ponlo en pantalla completa con el botón de la esquina o con F11.

**1. Crea tus cursos** (pestaña *Cursos*): ponle nombre (7A, 8B…) y pega la lista de estudiantes, un nombre por línea. Puedes copiar la columna de nombres directamente desde Excel: Jarvis quita numeraciones y columnas sobrantes.

| Qué | Por voz | En el tablero |
|---|---|---|
| Cambiar de curso | «usa el curso 7A», «cambia al grado séptimo A» | Selector *Curso* |
| Sortear un estudiante | «escoge un estudiante», «¿quién pasa al tablero?», «otro» | *Ruleta* › Sortear (o barra espaciadora) |
| Nueva ronda | «reinicia la ruleta» | *Nueva ronda* |
| Grupos | «haz grupos de 4», «forma 5 grupos», «haz parejas» | *Grupos* |
| Asistencia | «llama a lista», «falta Juan», «faltan Sofía y Carlos», «llegó Juan», «guarda la asistencia» | *Asistencia*: toca a quien falte |
| Semáforo de ruido | «activa el semáforo de ruido» | *Semáforo* |

- **Sorteo justo:** nadie repite hasta que hayan pasado todos, y se salta a quien faltó hoy.
- **Grupos equilibrados:** sin los ausentes del día; los tamaños difieren como mucho en 1.
- **Asistencia:** se guarda en *Documentos Jarvis › Asistencia* como un archivo que abre Excel (una fila por estudiante, con Presente/Ausente).
- **Semáforo de ruido:** usa el micrófono de Jarvis (no graba nada). Verde está bien, amarillo es un aviso y rojo pide silencio. La *Tolerancia* ajusta lo exigente que es según tu salón.

**2. Material de clase en Word.** Dilo así:
- «crea un quiz de 10 preguntas sobre fracciones para séptimo»
- «hazme un taller de ecuaciones para grado 8»
- «prepara una rúbrica para exposiciones orales»
- «haz un plan de clase sobre el ciclo del agua»

También puedes usar la pestaña *Material*. Jarvis lo redacta con tu IA y lo guarda en *Documentos Jarvis › Material de clase*, con el encabezado de tu institución, tu nombre como docente y una línea para el nombre del estudiante. Las evaluaciones y talleres incluyen al final la **clave de respuestas** para ti. Las rúbricas usan la escala **Superior, Alto, Básico y Bajo** y salen en horizontal. Tus datos para el encabezado se ponen una vez en la pestaña *Material*.

La IA puede equivocarse: **revisa siempre el material antes de usarlo en clase**.

## Ayuda con lo que tienes en pantalla (v5.1)

**A demanda.** Di, por ejemplo:
- «Jarvis, ayúdame con esto» o «¿qué me sugieres?»
- «revisa lo que estoy haciendo» o «¿cómo mejoro esto?»

Jarvis captura la pantalla (ocultando el HUD un instante), ve en qué estás trabajando y te da dos o tres sugerencias concretas en voz alta. Recuerda lo que vio, así que puedes seguir con «¿y cómo hago eso?». «¿Qué hay en la pantalla?» sigue funcionando para una simple descripción.

**Copiloto.** Di «activa el copiloto» (o «copiloto cada 10 minutos»), o actívalo en *Ajustes › IA › Copiloto de pantalla*. Mientras trabajas mira tu pantalla cada pocos minutos y, **solo si tiene algo útil**, te deja una sugerencia en el HUD; puedes pedir que también la diga en voz alta. Mientras está activo, el HUD muestra un **punto naranja**. «Desactiva el copiloto» lo para.

En *¿En qué trabajas?* puedes contarle tu contexto (por ejemplo, «soy docente de matemáticas») y las sugerencias serán mucho más útiles.

**Cuidados incluidos:**
- No mira si estás ausente (más de 2 minutos sin tocar teclado ni ratón) ni si la pantalla no cambió.
- **Nunca captura ventanas privadas**: contraseñas, inicio de sesión, bancos, pagos o navegación privada.
- No repite sugerencias.
- Las capturas se reducen a 1280 px para gastar menos cuota.

**A tener en cuenta:** las capturas se envían a tu proveedor de IA (Gemini, Claude o ChatGPT; con Ollama se quedan en tu equipo). Si tu IA no ve imágenes, por ejemplo DeepSeek, se usa tu clave de Gemini. Cada mirada del copiloto es una consulta, así que con la cuota gratuita conviene un intervalo de 5 minutos o más.

## Que Jarvis te entienda bien (v5.0): escucha en dos etapas

Si Jarvis responde cosas raras, casi siempre es porque **oyó mal**, no porque la IA piense mal. Mira el *Registro* del HUD: ahí aparece lo que entendió.

Desde la v5.0 la escucha funciona en dos etapas:

1. **Vosk escucha siempre en tu equipo**, gratis y sin enviar nada, pero solo para saber si le estás hablando a Jarvis.
2. **Si la frase es para Jarvis**, ese mismo audio se transcribe con un reconocedor preciso: **Gemini** (con tu clave) o **Whisper** (en tu equipo). Se le pasan las palabras que suelen aparecer: tus contactos, las aplicaciones y las órdenes de Jarvis.

Lo que se habla en el ambiente **nunca sale de tu PC**. Se configura en *Ajustes › Escucha › Entender mejor lo que le dices* (por defecto, automático). En el *Registro* verás líneas como `Entendido con Gemini en 0.9 s (el reconocimiento local había oído: «…»)`.

Además, Jarvis reconoce su nombre aunque llegue deformado («yarvis», «jarvi») o con una muletilla delante («hola Jarvis», «ya Jarvis»), y la IA sabe que el texto viene de la voz y puede traer errores.

**Consejos que también ayudan:** micrófono a menos de un metro, *Sensibilidad* en 0 (*Ajustes › Escucha*), y decir «Jarvis» y la orden seguidos, sin pausa larga.

## Proveedores de IA (v4.9)

En *Ajustes › IA › Proveedor de IA* eliges con qué IA habla Jarvis. Cada proveedor guarda su propia clave y su propio modelo, así que puedes cambiar de uno a otro sin volver a pegar nada.

| Proveedor | Dónde se saca la clave | Modelo recomendado | Ve la pantalla |
|---|---|---|---|
| **Ollama** (en tu equipo) | No necesita | `llama3.2` | Sí, con `moondream` |
| **Google Gemini** | aistudio.google.com/apikey | `gemini-3.5-flash-lite` | Sí |
| **Claude** (Anthropic) | console.anthropic.com | `claude-haiku-5-5` | Sí |
| **ChatGPT** (OpenAI) | platform.openai.com/api-keys | se elige solo | Sí |
| **DeepSeek** | platform.deepseek.com | `deepseek-flash` | No |
| **Kimi** (Moonshot AI) | platform.moonshot.ai | `kimi-k3` | No |
| **Grok** (xAI) | console.x.ai | se elige solo | No |
| **Agnes AI** | platform.agnes-ai.com | `agnes-3.0-flash` | No |
| **Mistral AI** | console.mistral.ai | `mistral-small-latest` | No |
| **Groq** | console.groq.com | se elige solo | No |
| **OpenRouter** | openrouter.ai/keys | `openrouter/auto` | No |
| **Personalizado** | la de tu servicio | el que pongas | No |

Pasos: elige el proveedor, pega la clave, pulsa **Probar** y luego **Guardar**. El enlace de cada proveedor abre directamente su página de claves.

**«Probar» hace una prueba real:** no solo abre la lista de modelos, también pide una respuesta. Si la clave abre la lista pero el modelo no contesta, lo dice y elige otro que sí funcione.

**Si algo falla, Jarvis dice el motivo real** en voz alta y en el registro: clave inválida, sin saldo, cuota agotada, modelo no disponible, región no admitida o sin internet.

**Modelos que dejan de existir:** si el modelo elegido ya no está disponible para tu cuenta, Jarvis cambia solo al mejor disponible, lo guarda y lo anota en el registro. Es lo que pasaba con `gemini-2.5-flash`: Google ya no lo da a claves nuevas, así que la lista abría pero cada pregunta fallaba.

Ten en cuenta: los proveedores de la nube **necesitan internet**, y lo que dices (y la pantalla, cuando lo pides) se envía a esa empresa. Para privacidad total, usa Ollama.

## Integraciones nuevas (v4.3)

En *Ajustes › Integraciones*:

- **Visión de pantalla.** Di «¿qué hay en la pantalla?», «describe la pantalla» o «qué ves». Jarvis toma una captura y te la describe con un modelo de visión local. Descárgalo una vez: `ollama pull moondream` (ligero) o `ollama pull llava` (más detallado), y ponlo en Ajustes.
- **Música en Spotify.** «Reproduce Despacito en Spotify», «pausa Spotify», «siguiente en Spotify». Sin configurar, abre la búsqueda; si pones tus credenciales de Spotify (developer.spotify.com, con Premium), reproduce la canción automáticamente.
- **WhatsApp por voz.** Guarda contactos (`Nombre = +57300…`) y di «manda un whatsapp a Juan que llego tarde». Necesita WhatsApp Web con la sesión iniciada.
- **Telegram.** Con un bot de `@BotFather`, di «manda un telegram diciendo…».

Con tu portátil (16 GB, gráfica integrada) la IA corre en CPU. Recomendado: **qwen2.5:7b** para conversar y **moondream** para visión (rápidos y livianos).

## Conversación más natural

Para que Jarvis hable más natural (menos «robot»), dos cosas ayudan:

1. **Un modelo de IA más grande.** `llama3.2` (3B) es rápido pero básico. Si tu PC lo aguanta, prueba uno más capaz y notarás un salto grande en naturalidad:
   - `ollama pull llama3.1:8b`  (muy buen equilibrio, ~8 GB de RAM)
   - `ollama pull qwen2.5:7b`  (excelente en español)
   - `ollama pull gemma2:9b`  (muy natural, algo más pesado)

   Luego ponlo en *Ajustes › IA › Modelo*.
2. **La personalidad.** Jarvis ya trae una personalidad cálida y conversacional por defecto. Puedes ajustarla a tu gusto en *Ajustes › IA › Personalidad*.

Nota: un asistente en la nube (como los de Google Gemini) siempre sonará más natural que uno local pequeño, porque usa un modelo enorme. Con un modelo de 7-8B te acercas bastante, manteniendo todo **en tu equipo y gratis**.

## Más control del PC

- **Abrir/cerrar apps, ventanas:** «abre Word», «cierra esto», «cambia a Spotify», «minimiza todo», «maximiza esta ventana», **«pantalla completa»**.
- **Leer en voz alta:** selecciona un texto en cualquier programa y di **«lee esto»**; Jarvis lo lee frase por frase. Útil para leerle a la clase o revisar un documento.

## Novedades de la versión 4.0

**Voz sin internet (Piper).** En *Ajustes › Voz › Motor de voz* puedes elegir **Piper (offline)**: Jarvis habla aunque no haya conexión. La primera vez descarga una voz con `descargar_voz.py` (ver abajo) y queda guardada para siempre. Deja **Edge (online)** si prefieres sus voces y tienes internet.

**Reconocimiento más preciso (Whisper).** En *Ajustes › Escucha › Motor de reconocimiento* puedes cambiar de **Vosk** (ligero, instantáneo) a **Whisper** (bastante más preciso con acentos y ruido, pero usa más memoria). Los dos funcionan sin internet. Whisper descarga su modelo la primera vez.

**Matemáticas al instante (sin IA).** «Jarvis, cuánto es el 15 por ciento de 240», «resuelve dos equis más tres igual a siete», «deriva x al cuadrado», «factoriza x al cuadrado menos 4». Resultados exactos, al momento.

**Temporizadores de clase.** «Jarvis, pon un temporizador de 15 minutos para el examen». Aparece una cuenta regresiva en el HUD y, al terminar, suena la sirena y Jarvis avisa. Puedes tener varios: «cuánto queda», «cancela el temporizador de lectura», «cancela todos los temporizadores».

### Instalar los motores offline

`instalar.bat` ya intenta instalar Piper y Whisper. Para la voz de Piper, descarga una voz una vez (con internet):

```
.venv\Scripts\python descargar_voz.py        (España)
.venv\Scripts\python descargar_voz.py mx     (México)
.venv\Scripts\python descargar_voz.py --lista
```

Si no instalas estos extras, Jarvis sigue funcionando con Edge (voz) y Vosk (reconocimiento).

## Que no escuche el ambiente

Jarvis ya exige decir «Jarvis» antes de cada orden, así que ignora las conversaciones de fondo. Si quieres reforzarlo (aulas, oficinas), en *Ajustes › Escucha*:

- **Sensibilidad del micrófono:** súbela para que ignore los sonidos lejanos o flojos (otras personas en el salón, el pasillo). Si Jarvis empieza a no oírte a ti, bájala un poco. En 0 no filtra nada.
- **Palabra de activación** (ya activa): Jarvis solo actúa si la frase empieza por «Jarvis». Déjala encendida.
- **Solo escuchar al pulsar un atajo:** el micrófono queda en silencio total hasta que pulsas Ctrl+Alt+Espacio; entonces escucha tu siguiente frase y vuelve a callarse. Es la garantía más fuerte contra el ambiente, ideal si trabajas rodeado de gente.

Además, Jarvis descarta las transcripciones demasiado cortas (ruidos o sílabas sueltas) y nunca se escucha a sí mismo mientras habla.

Recuerda: el reconocimiento de voz (Vosk) es **local**; el audio no sale de tu equipo.

## Notas

- El HUD usa el motor de Edge (WebView2), que ya viene en Windows 10 y 11.
- **Edge-TTS necesita internet:** el texto de las respuestas se envía al servicio de voz de Microsoft. El reconocimiento de voz y la IA local no salen de tu equipo.
- Mientras Jarvis habla, ignora el micrófono para no escucharse a sí mismo.
- Si «Jarvis» no reacciona a tu voz, mira en *Registro* (HUD expandido) cómo lo transcribe Vosk y añade esa palabra en *Ajustes › Escucha*.
