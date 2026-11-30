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
| Crea el archivo demo punto cpp | Ofrece la plantilla que guardaste para C++. Si todavía no guardaste una, crea el archivo vacío. |
| Crea el archivo MiClase.java con plantilla | Usa tu plantilla de Java o, si todavía no guardaste una, el ejemplo incluido. |
| Ayuda | Lee ejemplos de órdenes. |

Pulsa **Escuchar una orden**, espera el aviso **Habla ahora** y habla durante los segundos configurados. Puedes usar el campo escrito cuando el dictado no reconozca un nombre. La primera carga de Vosk tarda más que las siguientes.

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

El catálogo busca accesos directos del menú Inicio del usuario y del sistema. También detecta Sublime Text y varias aplicaciones de Windows. En **Aplicaciones y archivos**, puedes registrar cualquier programa que falte indicando un nombre y la ruta de su `.exe` o `.lnk`. Esa configuración se guarda localmente en `aplicaciones_locales.json`.

Se abren las aplicaciones detectadas o registradas. Los nombres desconocidos no se convierten en comandos de terminal. Una aplicación desinstalada, que requiera permisos especiales o que no tenga un acceso registrado puede necesitar configuración adicional.

Elige el editor en esa misma pestaña. Al decir «abre Sublime Text», también se selecciona para los archivos siguientes. El archivo se crea directamente con Python y se abre en el editor: no se simulan clics ni pulsaciones del teclado. [Sublime admite recibir rutas de archivos por línea de comandos](https://www.sublimetext.com/docs/command_line.html).

Los archivos se guardan en `archivos_creados/`. Se admiten `.cpp`, `.java`, `.py`, `.txt` y `.md`, sin rutas, espacios ni nombres reservados de Windows. No se sobrescriben archivos existentes.

En la pestaña **Plantillas**, elige `.cpp`, `.java` o `.py`, pega tu código y pulsa **Guardar plantilla**. Cada extensión conserva su plantilla al cerrar el asistente. Para quitarla, borra su contenido y vuelve a guardar.

Al pedir «crea el archivo demo punto cpp», el asistente pregunta si quieres usar tu plantilla de C++ solo si guardaste una. Contesta «sí» para copiar tu código tal como lo guardaste, «no» para crear el archivo vacío o «cancelar» para descartar la creación. También puedes pulsar los botones en pantalla. El archivo se abre en el editor después de elegir. Puedes indicar tu elección desde el principio con «sin plantilla» o «con plantilla». Si pides expresamente «con plantilla» y todavía no guardaste una para ese lenguaje, se usa el ejemplo incluido.

`subprocess`, `os`, `pathlib`, `re` y los demás módulos auxiliares utilizados vienen con Python. No se añade una biblioteca externa de automatización. `subprocess` y `os` amplían los módulos de la biblioteca estándar nombrados en la exposición, como se aclaró al definir el alcance.

## Código para explicar en la exposición

```text
Micrófono → SoundDevice → NumPy → Vosk → texto
Texto → RNN o LSTM → intención
Texto → extracción de nombre, número o respuesta
Intención + datos → acción Python → resultado → pyttsx3
```

| Archivo | Responsabilidad |
| --- | --- |
| [app.py](./app.py) | Botones, formularios y estado de la interfaz Streamlit. |
| [audio.py](./audio.py) | Enumera micrófonos y captura audio mono a 16 kHz. |
| [preprocesamiento.py](./preprocesamiento.py) | Analiza la señal y la convierte de float32 a PCM int16. |
| [reconocimiento.py](./reconocimiento.py) | Carga Vosk y convierte el audio en texto. |
| [modelo.py](./modelo.py) | Embedding, RNN/LSTM, capa de salida y predicción. |
| [entrenar.py](./entrenar.py) | Entrena ambas redes y calcula exactitud y matrices de confusión. |
| [datos/comandos.json](./datos/comandos.json) | Frases etiquetadas; entrenamiento y prueba separados. |
| [comandos.py](./comandos.py) | Extrae nombres, cantidades, números de correo y dictado. |
| [asistente.py](./asistente.py) | Une los módulos y recuerda el correo y el borrador pendientes. |
| [correo.py](./correo.py) | OAuth, consulta, lectura MIME y respuesta con Gmail API. |
| [aplicaciones.py](./aplicaciones.py) | Detecta, registra y abre aplicaciones. |
| [archivos.py](./archivos.py) | Valida nombres y crea archivos y plantillas. |
| [voz.py](./voz.py) | Lee las respuestas con pyttsx3 y una voz española disponible. |
| [configuracion.py](./configuracion.py) | Centraliza las rutas del proyecto. |

Una explicación sencilla de RNN/LSTM: las palabras se convierten en números; Embedding produce vectores; la capa recurrente resume la frase; Linear calcula una puntuación por intención. Se ignora el relleno de frases cortas. La intención con mayor probabilidad se acepta si supera 0.60 y coincide con una orden soportada. Ese valor es un umbral práctico, no una garantía de exactitud.

La RNN y la LSTM se entrenan con las mismas frases y se prueban con otras. Se guardan en `models/intenciones/`, junto con `evaluacion.json`. Los resultados se muestran en **Guía y exposición**. Es un conjunto académico pequeño y escrito: no evalúa acentos, ruido, el reconocimiento de Vosk ni comprensión general. Puedes ampliar las frases y reentrenar; reinicia la interfaz después para cargar los nuevos modelos.

En **Modelo de intenciones** puedes comparar LSTM y RNN o elegir **Comandos directos** para probar las acciones sin una red entrenada. Ese modo utiliza reglas explícitas, y la interfaz lo identifica. Las órdenes Confirmar envío y Cancelar siempre se reconocen de forma explícita. La red no decide enviar por su cuenta y el cuerpo de los correos nunca se interpreta como una orden.

La memoria de la conversación está en `Asistente`: correo seleccionado, dictado y borrador pendiente. No se confunde con la memoria interna de la LSTM, que procesa una frase a la vez.

## Demostración sugerida

1. «Abre Sublime Text».
2. «Crea el archivo demo punto cpp con plantilla».
3. Conectar Gmail y decir «Muéstrame mis últimos tres correos».
4. «Lee el primero».
5. «Responde al primero diciendo gracias, recibí el documento».
6. Mostrar la vista previa y elegir Confirmar envío o Cancelar.
7. Mostrar las matrices de confusión y explicar una orden desde Vosk hasta la acción.

Usa otro nombre de archivo al repetir la demostración. Si el modelo español no entiende «Sublime Text», registra un alias sencillo para el mismo ejecutable. Si no hay una voz española disponible, instala una desde la configuración de idiomas de Windows.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s pruebas -v
```

Las pruebas verifican archivos, rutas, comandos, MIME, hilos, confirmaciones, cancelación, errores de envío y el recorrido de Gmail en la interfaz con una cuenta simulada. No abren aplicaciones reales ni envían mensajes. El micrófono real, la reproducción por parlantes y una cuenta Gmail autorizada se comprueban manualmente en el equipo de la demostración.

Se conserva el programa original de captura para explicar las etapas por separado:

```powershell
.\.venv\Scripts\python.exe main.py --microfonos
.\.venv\Scripts\python.exe main.py --analizar
.\.venv\Scripts\python.exe main.py --reconocer --duracion 8
```

No se incluye Calendar porque las funciones solicitadas para esta versión son Gmail, aplicaciones y archivos.
