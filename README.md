# Asistente de voz para Windows

Proyecto académico en Python: consulta y lee Gmail, prepara respuestas dictadas, abre aplicaciones y crea archivos en un editor. La interfaz es local y está hecha con Streamlit.

## Inicio rápido

Recomendado: **Windows y Python 3.11 de 64 bits**. Desde esta carpeta, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe descargar_modelo.py
.\.venv\Scripts\python.exe entrenar.py
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abre <http://127.0.0.1:8501>. No hace falta activar el entorno virtual. Si ya están instaladas las dependencias y los modelos, solo ejecuta la última línea. También puedes usar la tarea **Iniciar asistente** de VS Code cuando esté disponible.

La descarga de Vosk se hace una vez. Voz, aplicaciones y archivos funcionan localmente; Gmail necesita internet. El micrófono y las aplicaciones pertenecen a la computadora donde ejecutas Python. No se debe alojar este asistente en un servidor remoto para controlar tu PC.

## Qué puedes pedir

| Orden | Resultado |
| --- | --- |
| Muéstrame mis últimos cinco correos | Consulta la bandeja de entrada y enumera remitentes y asuntos. |
| Muéstrame mis correos no leídos | Filtra por mensajes sin leer. |
| Lee el primero | Lee el cuerpo del correo de la lista actual. |
| Responde al primero diciendo mañana enviaré el documento | Prepara la respuesta, sin enviarla todavía. |
| Responde al correo seleccionado | Espera una segunda grabación con el texto de la respuesta. |
| Confirmar envío | Envía la respuesta mostrada una sola vez. |
| Cancelar | Descarta el borrador, termina el dictado o cancela la creación del archivo pendiente. |
| Abre Sublime Text | Inicia el editor instalado. |
| Abre la calculadora | Inicia la aplicación detectada. |
| Crea una carpeta llamada Proyectos | Crea y recuerda la carpeta `Proyectos` dentro de la carpeta predeterminada. |
| Crea las carpetas hola y prueba y prueba 2 | Crea `hola`, `prueba` y `prueba 2` dentro de la carpeta predeterminada. Por voz puedes decir «prueba dos». |
| Crea un archivo de Python llamado tarea en la carpeta Proyectos | Crea `tarea.py` en `Proyectos`. |
| Crea un archivo de ce más más llamado demo | Crea `demo.cpp` y ofrece tu plantilla de C++ si guardaste una. |
| Crea un archivo de ce llamado suma | Crea `suma.c`. |
| Crea un archivo de Java llamado MiClase con plantilla | Crea `MiClase.java` con tu plantilla o el ejemplo incluido. |
| Crea un archivo de Python llamado tarea | Crea `tarea.py`. |
| Archivo de Python | Pregunta cómo se llamará el archivo. Puedes contestar «tarea». |
| Ayuda | Lee ejemplos de órdenes. |

Pulsa **Encender micrófono**, habla cuando veas **Grabando** y pulsa **Apagar micrófono y procesar** al terminar. Entonces Vosk transcribe la grabación y el asistente interpreta la orden. Repite estos dos pasos para cada respuesta por voz. También puedes escribirla. La primera carga de Vosk tarda más que las siguientes.

Antes de transcribir, se atenúa el ruido grave y se ajusta el volumen de la señal. Si una grabación llega sin una señal utilizable, la interfaz te pide comprobar el micrófono.

## Conectar Gmail

1. En [Google Cloud Console](https://console.cloud.google.com/), crea o selecciona un proyecto.
2. Habilita **Gmail API**.
3. Configura la pantalla de consentimiento OAuth (Google Auth Platform). Para una demostración con una cuenta personal, utiliza el modo de prueba y agrega tu cuenta como usuario de prueba.
4. Crea un cliente OAuth de tipo **Aplicación de escritorio**, descarga su JSON y guárdalo como `.credentials/credentials.json` dentro del proyecto. Crea esa carpeta si todavía no existe.
5. Inicia el asistente y pulsa **Conectar Gmail**. Inicia sesión en tu cuenta y concede los permisos de lectura y envío.

La app guarda la autorización en `.credentials/token.json`. Ambos archivos están excluidos de Git: no los compartas ni los muestres en la exposición. No necesitas proporcionar tu contraseña al código. Los pasos oficiales se encuentran en la [guía de Gmail para Python](https://developers.google.com/workspace/gmail/api/quickstart/python).

Si Google indica `access_denied`, comprueba los usuarios de prueba y la cuenta utilizada. Si la autorización vence, vuelve a pulsar Conectar Gmail. Si necesitas cambiar de cuenta, cierra el asistente, elimina únicamente el archivo local `.credentials/token.json` y vuelve a conectarte. El botón Desconectar sesión limpia la conexión y los mensajes de esa sesión; no revoca el permiso concedido en Google.

La lectura no marca correos como leídos: se solicita `gmail.readonly`. El envío usa `gmail.send`. La respuesta respeta `Reply-To`, conserva el hilo y sus cabeceras de respuesta; véase la [documentación de conversaciones de Gmail](https://developers.google.com/workspace/gmail/api/guides/threads). Nunca se envía automáticamente al dictar. Si ocurre un fallo al enviar, revisa Enviados antes de intentarlo de nuevo, pues podría haberse enviado aunque la conexión fallara.

## Aplicaciones y archivos

El catálogo busca accesos directos del menú Inicio del usuario y del sistema. También detecta Sublime Text y varias aplicaciones de Windows. En **Aplicaciones**, puedes registrar cualquier programa que falte indicando un nombre y la ruta de su `.exe` o `.lnk`. Esa configuración se guarda localmente en `aplicaciones_locales.json`.

Se abren las aplicaciones detectadas o registradas. Los nombres desconocidos no se convierten en comandos de terminal. Una aplicación desinstalada, que requiera permisos especiales o que no tenga un acceso registrado puede necesitar configuración adicional.

Elige el editor en esa misma pestaña. Al decir «abre Sublime Text», también se selecciona para los archivos siguientes. El archivo se crea directamente con Python y se abre en el editor: no se simulan clics ni pulsaciones del teclado. [Sublime admite recibir rutas de archivos por línea de comandos](https://www.sublimetext.com/docs/command_line.html).

En **Archivos**, escribe la **Carpeta de destino** y pulsa **Guardar carpeta**. Puedes pegar una ruta completa de Windows o indicar una carpeta relativa al proyecto. Para volver a `archivos_creados/`, guarda el campo vacío.

Las carpetas que creas por voz desde **Inicio** o con **Crear carpeta** aparecen en **Archivos** incluso después de reiniciar. Se crean dentro de la carpeta predeterminada. Para elegir dónde guardar un archivo, añade «en la carpeta Proyectos» al final de la orden. Si omites el destino y hay carpetas registradas, o si el nombre dictado no coincide, el asistente muestra las opciones. Puedes elegir con el selector, dictar el nombre o decir «opción dos». La plantilla se decide después de elegir el destino.

También puedes decir «Crea una carpeta llamada Laboratorio y dentro crea un archivo de Python llamado notas». Si esa carpeta ya existe en el destino predeterminado, el asistente la usa para el archivo. Puedes escribir «Crea un archivo llamado práctica.py en la carpeta Proyectos» si prefieres indicar la extensión directamente.

Se admiten `.c`, `.cpp`, `.java`, `.py`, `.txt` y `.md`, sin rutas, espacios ni nombres reservados de Windows en el nombre del archivo. No se sobrescriben archivos existentes. Puedes decir el lenguaje y el nombre en una sola orden, o decir «archivo de Java» y contestar con el nombre cuando se te pregunte. También se reconoce «punto se pe pe» como `.cpp`. Si en una orden por lenguaje Vosk omite el lenguaje, el asistente conserva el nombre que oyó y te deja indicar el lenguaje por voz o con los botones.

En la pestaña **Plantillas**, elige `.c`, `.cpp`, `.java` o `.py`, pega tu código y pulsa **Guardar plantilla**. Cada extensión conserva su plantilla al cerrar el asistente. Para quitarla, borra su contenido y vuelve a guardar.

Al pedir «crea el archivo demo punto cpp», el asistente pregunta si quieres usar tu plantilla de C++ solo si guardaste una. Contesta «sí» para copiar tu código tal como lo guardaste, «no» para crear el archivo vacío o «cancelar» para descartar la creación. También puedes pulsar los botones en pantalla. El archivo se abre en el editor después de elegir. Puedes indicar tu elección desde el principio con «sin plantilla» o «con plantilla». Si pides expresamente «con plantilla» y todavía no guardaste una para ese lenguaje, se usa el ejemplo incluido.

`subprocess`, `os`, `pathlib`, `re` y los demás módulos auxiliares utilizados vienen con Python. No se añade una biblioteca externa de automatización. `subprocess` y `os` amplían los módulos de la biblioteca estándar nombrados en la exposición, como se aclaró al definir el alcance.

## Código para explicar en la exposición

```text
Micrófono → SoundDevice → NumPy → Vosk → texto
Texto → RNN o LSTM → intención
Texto → extracción de nombre, número o respuesta
Intención + datos → acción Python → resultado → voz de Windows
```

| Archivo | Responsabilidad |
| --- | --- |
| [app.py](./app.py) | Botones, formularios y estado de la interfaz Streamlit. |
| [audio.py](./audio.py) | Enumera micrófonos y captura audio mono a 16 kHz. |
| [preprocesamiento.py](./preprocesamiento.py) | Analiza la señal, atenúa los graves, ajusta el volumen y convierte a PCM int16. |
| [reconocimiento.py](./reconocimiento.py) | Carga Vosk y convierte el audio en texto. |
| [modelo.py](./modelo.py) | Embedding, RNN/LSTM, capa de salida y predicción. |
| [entrenar.py](./entrenar.py) | Entrena ambas redes y calcula exactitud y matrices de confusión. |
| [datos/comandos.json](./datos/comandos.json) | Frases etiquetadas; entrenamiento y prueba separados. |
| [comandos.py](./comandos.py) | Extrae nombres, cantidades, números de correo y dictado. |
| [asistente.py](./asistente.py) | Une los módulos y recuerda el correo y el borrador pendientes. |
| [correo.py](./correo.py) | OAuth, consulta, lectura MIME y respuesta con Gmail API. |
| [aplicaciones.py](./aplicaciones.py) | Detecta, registra y abre aplicaciones. |
| [archivos.py](./archivos.py) | Valida nombres, crea y recuerda carpetas, y guarda archivos y plantillas. |
| [voz.py](./voz.py) | Lee cada respuesta con una voz de Windows y selecciona español si está disponible. |
| [configuracion.py](./configuracion.py) | Centraliza las rutas del proyecto. |

Una explicación sencilla de RNN/LSTM: las palabras se convierten en números; Embedding produce vectores; la capa recurrente resume la frase; Linear calcula una puntuación por intención. Se ignora el relleno de frases cortas. La intención con mayor probabilidad se acepta si supera 0.60 y coincide con una orden soportada. Ese valor es un umbral práctico, no una garantía de exactitud.

La RNN y la LSTM se entrenan con las mismas frases y se prueban con otras. Se guardan en `models/intenciones/`, junto con `evaluacion.json`. Los resultados se muestran en **Guía de uso**. El conjunto de evaluación contiene frases escritas. Puedes ampliar las frases y reentrenar el modelo. Después, reinicia la interfaz para cargar los nuevos modelos.

En **Modelo de intenciones** puedes comparar LSTM y RNN o elegir **Comandos directos** para probar las acciones sin una red entrenada. Ese modo utiliza reglas explícitas, y la interfaz lo identifica. Las órdenes Confirmar envío y Cancelar siempre se reconocen de forma explícita. La red no decide enviar por su cuenta y el cuerpo de los correos nunca se interpreta como una orden.

La memoria de la conversación está en `Asistente`: correo seleccionado, dictado y borrador pendiente. No se confunde con la memoria interna de la LSTM, que procesa una frase a la vez.

## Demostración sugerida

1. «Abre Sublime Text».
2. «Crea una carpeta llamada Proyectos».
3. «Crea un archivo de ce más más llamado demo en la carpeta Proyectos con plantilla».
4. Conectar Gmail y decir «Muéstrame mis últimos tres correos».
5. «Lee el primero».
6. «Responde al primero diciendo gracias, recibí el documento».
7. Mostrar la vista previa y elegir Confirmar envío o Cancelar.
8. Mostrar las matrices de confusión y explicar una orden desde Vosk hasta la acción.

Usa otro nombre de archivo al repetir la demostración. Si el modelo español no entiende «Sublime Text», registra un alias sencillo para el mismo ejecutable. Si no hay una voz española disponible, instala una desde la configuración de idiomas de Windows.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s pruebas -v
```

Las pruebas verifican el preprocesamiento, el registro de carpetas, la selección de destino, los archivos, las plantillas y el flujo de Gmail con una cuenta simulada. El micrófono real, la reproducción por parlantes y una cuenta Gmail autorizada se comprueban manualmente en el equipo de la demostración.

Se conserva el programa original de captura para explicar las etapas por separado:

```powershell
.\.venv\Scripts\python.exe main.py --microfonos
.\.venv\Scripts\python.exe main.py --analizar
.\.venv\Scripts\python.exe main.py --reconocer
.\.venv\Scripts\python.exe main.py --reconocer --duracion 8
```

No se incluye Calendar porque las funciones solicitadas para esta versión son Gmail, aplicaciones y archivos.
