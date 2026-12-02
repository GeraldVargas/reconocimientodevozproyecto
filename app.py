import json
import streamlit as st

from aplicaciones import descubrir_aplicaciones, registrar_aplicacion
from archivos import EXTENSIONES_PLANTILLA, carpeta_de_archivos, guardar_carpeta_archivos, guardar_plantilla, leer_plantilla
from asistente import Asistente
from configuracion import BASE, CARPETA_MODELOS

st.set_page_config(page_title="Asistente de voz", page_icon=":material/mic:", layout="wide")


@st.cache_resource
def modelo_voz():
    from reconocimiento import cargar_modelo
    return cargar_modelo()


@st.cache_resource(scope="session", on_release=lambda grabadora: grabadora.detener(descartar=True))
def grabadora_de_sesion():
    from audio import Grabadora
    return Grabadora()


def cambiar_microfono(encender, dispositivo=None):
    try:
        grabadora = grabadora_de_sesion()
        if encender:
            grabadora.iniciar(dispositivo)
        else:
            st.session_state.audio_detenido = grabadora.detener()
    except Exception as error:
        st.session_state.error_microfono = str(error)


@st.cache_resource
def modelo_intenciones(tipo):
    from modelo import Clasificador
    return Clasificador(tipo)


if "asistente" not in st.session_state:
    st.session_state.asistente = Asistente()
    st.session_state.historial = []
    st.session_state.ultima_orden = ""

asistente = st.session_state.asistente
grabadora = grabadora_de_sesion()
grabando = grabadora.grabando

st.title("Asistente de voz")
st.write("Habla o escribe una orden para usar tu correo, abrir aplicaciones y organizar tus archivos.")

with st.sidebar:
    st.header("Configuración")
    st.subheader("Audio")
    sonido = st.toggle("Responder en voz alta", value=True)
    dispositivos = [{"indice": None, "nombre": "Micrófono predeterminado"}]
    if st.button("Buscar micrófonos", disabled=grabando):
        try:
            from audio import listar_microfonos
            st.session_state.microfonos = listar_microfonos()
        except Exception as error:
            st.error(f"No pude consultar los micrófonos: {error}")
    dispositivos += st.session_state.get("microfonos", [])
    elegido = st.selectbox("Micrófono", dispositivos, format_func=lambda d: d["nombre"], disabled=grabando)

    st.divider()
    st.subheader("Gmail")
    if asistente.gmail.cuenta:
        st.success(f"Conectado: {asistente.gmail.cuenta}")
        if st.button("Desconectar sesión"):
            from correo import Gmail
            asistente.gmail = Gmail()
            asistente.correos = []
            asistente.seleccionado = None
            asistente.pendiente = None
            asistente.esperando_dictado = False
            st.session_state.historial = []
            st.rerun()
    else:
        st.caption("Autoriza tu cuenta de Google para consultar y responder correos.")
        if st.button("Conectar Gmail", type="primary"):
            try:
                with st.spinner("Completa la autorización en el navegador…"):
                    asistente.gmail.conectar()
                st.rerun()
            except Exception as error:
                st.error(f"No pude conectar Gmail: {error}")
    st.caption("El botón desconecta esta sesión; el permiso de Google se conserva en este equipo.")

    st.divider()
    with st.expander("Modelo de intenciones"):
        disponibles = [tipo.upper() for tipo in ("lstm", "rnn") if (CARPETA_MODELOS / f"{tipo}.pt").exists()]
        modo = st.selectbox("Interpretar órdenes con", disponibles + ["Comandos directos"])
        asistente.clasificador = None
        if modo != "Comandos directos":
            try:
                asistente.clasificador = modelo_intenciones(modo.lower())
            except Exception as error:
                st.warning(f"Modelo no disponible: {error}. Se usarán comandos directos.")
        st.caption("RNN y LSTM clasifican la intención. Los comandos directos permiten probar sin entrenamiento.")


def ejecutar(texto):
    st.session_state.ultima_orden = texto
    try:
        with st.spinner("Procesando instrucción…"):
            respuesta = asistente.procesar(texto)
    except Exception as error:
        respuesta = f"No pude completar la operación: {error}"
    st.session_state.historial.append({"orden": texto, "respuesta": respuesta})
    st.session_state.historial = st.session_state.historial[-20:]
    if sonido and not grabadora.grabando:
        try:
            from voz import hablar
            with st.spinner("Leyendo respuesta…"):
                hablar(respuesta)
        except Exception:
            st.warning("No pude reproducir la voz. La respuesta está disponible en pantalla.")
    return respuesta


with st.container(border=True):
    col_voz, col_texto = st.columns([2, 5], gap="medium")
    with col_voz:
        st.markdown("**Micrófono**")
        if grabando:
            st.button("Apagar micrófono y procesar", type="primary", width="stretch",
                      icon=":material/stop:", on_click=cambiar_microfono, args=(False,))
            st.caption("🔴 Grabando. Habla ahora.")
        else:
            st.button("Encender micrófono", type="primary", width="stretch",
                      icon=":material/mic:", on_click=cambiar_microfono, args=(True, elegido["indice"]))
            st.caption("Enciéndelo para hablar y apágalo al terminar.")
    with col_texto:
        with st.form("orden_escrita", clear_on_submit=True, border=False):
            texto = st.text_input("Escribe una orden o corrige el dictado", placeholder="Crea una carpeta llamada Proyectos")
            ejecutar_texto = st.form_submit_button("Ejecutar orden", icon=":material/arrow_forward:")

if ejecutar_texto and texto.strip():
    ejecutar(texto)
if error_microfono := st.session_state.pop("error_microfono", None):
    st.error(f"No pude grabar la orden. {error_microfono}")
audio = st.session_state.pop("audio_detenido", None)
if audio is not None:
    try:
        from preprocesamiento import preparar_audio_para_reconocimiento
        from reconocimiento import reconocer_voz
        with st.spinner("Transcribiendo…"):
            transcripcion = reconocer_voz(preparar_audio_para_reconocimiento(audio), modelo_voz())
        ejecutar(transcripcion)
    except Exception as error:
        st.error(f"No pude escuchar: {error}")

archivo_pendiente = asistente.archivo_pendiente
if archivo_pendiente and archivo_pendiente.get("falta_carpeta"):
    with st.container(border=True):
        st.subheader("¿Dónde quieres guardar el archivo?")
        carpetas = archivo_pendiente["carpetas"]
        nombres_carpetas = list(carpetas)
        eleccion = st.selectbox("Elige la carpeta de destino", nombres_carpetas, index=None, placeholder="Selecciona una carpeta")
        if eleccion is not None:
            st.caption(str(carpetas[eleccion]))
        guardar, cancelar_archivo = st.columns(2)
        if guardar.button("Guardar en esta carpeta", type="primary", disabled=eleccion is None):
            ejecutar(f"opción {nombres_carpetas.index(eleccion) + 1}")
            st.rerun()
        if cancelar_archivo.button("Cancelar creación"):
            ejecutar("cancelar")
            st.rerun()
elif archivo_pendiente and archivo_pendiente.get("falta_lenguaje"):
    st.subheader("¿De qué lenguaje es el archivo?")
    for columna, lenguaje in zip(st.columns(5), ("C", "C++", "Java", "Python", "Cancelar")):
        if columna.button(lenguaje, key=f"elegir_lenguaje_{lenguaje}"):
            ejecutar(lenguaje)
            st.rerun()
elif archivo_pendiente and archivo_pendiente["nombre"] is None:
    st.info(f"¿Qué nombre le damos al archivo {archivo_pendiente['extension']}? Puedes decirlo o escribirlo.")
    if st.button("Cancelar creación"):
        ejecutar("cancelar")
        st.rerun()
elif archivo_pendiente:
    st.subheader(f"¿Usar tu plantilla en {archivo_pendiente['nombre']}?")
    usar, vacio, cancelar_archivo = st.columns(3)
    if usar.button("Sí, usar plantilla", type="primary"):
        ejecutar("sí")
        st.rerun()
    if vacio.button("No, crear vacío"):
        ejecutar("no")
        st.rerun()
    if cancelar_archivo.button("Cancelar creación"):
        ejecutar("cancelar")
        st.rerun()
elif asistente.esperando_nombre_carpeta:
    st.info("¿Cómo se llamará la carpeta? Puedes decir el nombre o escribirlo.")
    if st.button("Cancelar carpeta"):
        ejecutar("cancelar")
        st.rerun()
if asistente.esperando_dictado:
    st.info("Dicta tu respuesta con el micrófono o escríbela arriba. Di cancelar para salir.")
if asistente.pendiente:
    st.subheader("Revisa tu respuesta antes de enviarla")
    st.text(f"Para: {asistente.pendiente['destinatario']}\nAsunto: {asistente.pendiente['asunto']}")
    st.text(asistente.pendiente["texto"])
    enviar, cancelar = st.columns(2)
    if enviar.button("Confirmar envío", type="primary"):
        ejecutar("confirmar envío")
        st.rerun()
    if cancelar.button("Cancelar respuesta"):
        ejecutar("cancelar")
        st.rerun()

conversacion, correos, aplicaciones, plantillas, guia = st.tabs(
    ["Conversación", "Correos", "Aplicaciones y archivos", "Plantillas", "Guía y exposición"]
)

with conversacion:
    if not st.session_state.historial:
        st.info("Prueba con «crea una carpeta llamada Proyectos» o «muéstrame mis últimos cinco correos».")
    for mensaje in reversed(st.session_state.historial):
        if mensaje["orden"].strip():
            with st.chat_message("user"):
                st.caption("Tú")
                st.text(mensaje["orden"])
        with st.chat_message("assistant", avatar=":material/mic:"):
            st.caption("Asistente")
            st.text(mensaje["respuesta"])
    if asistente.ultimo_analisis:
        with st.expander("Cómo se interpretó la última orden"):
            st.json(asistente.ultimo_analisis)

with correos:
    st.subheader("Bandeja de entrada")
    if not asistente.gmail.cuenta:
        st.info("Pulsa «Conectar Gmail» en Configuración para consultar tus correos.")
    if st.button("Consultar últimos cinco correos", icon=":material/inbox:", disabled=not asistente.gmail.cuenta):
        ejecutar("muéstrame mis últimos cinco correos")
        st.rerun()
    if asistente.correos:
        filas = [{"Número": i, "Remitente": c["remitente"], "Asunto": c["asunto"], "Fecha": c["fecha"]} for i, c in enumerate(asistente.correos, 1)]
        st.dataframe(filas, hide_index=True, width="stretch")
        numero = st.selectbox("Correo que quieres leer", list(range(1, len(filas) + 1)))
        if st.button("Leer correo seleccionado"):
            ejecutar(f"lee el correo {numero}")
            st.rerun()
    if asistente.seleccionado:
        st.text(f"De: {asistente.seleccionado['remitente']}\nAsunto: {asistente.seleccionado['asunto']}")
        st.text(asistente.seleccionado["cuerpo"])
        if st.button("Dictar respuesta a este correo", disabled=bool(asistente.pendiente)):
            ejecutar("responde al correo seleccionado")
            st.rerun()
    st.caption("Leer aquí no cambia el estado de leído en Gmail. Las respuestas se envían solo después de confirmarlas.")

with aplicaciones:
    panel_archivos, panel_aplicaciones = st.columns([3, 2], gap="large")
    with panel_archivos:
        st.subheader("Carpetas y archivos")
        st.caption("Di «crea una carpeta llamada Proyectos» o escribe el nombre abajo.")
        with st.form("crear_carpeta", clear_on_submit=True):
            nombre_carpeta = st.text_input("Nombre de la carpeta", placeholder="Proyectos")
            hay_orden_pendiente = bool(
                asistente.archivo_pendiente or asistente.esperando_nombre_carpeta
                or asistente.pendiente or asistente.esperando_dictado
            )
            crear_carpeta = st.form_submit_button("Crear carpeta", icon=":material/create_new_folder:",
                                                  disabled=grabando or hay_orden_pendiente)
            if crear_carpeta:
                if nombre_carpeta.strip():
                    st.write(ejecutar(f"crea una carpeta llamada {nombre_carpeta.strip()}"))
                else:
                    st.warning("Escribe el nombre de la carpeta.")

        with st.expander("Cambiar la carpeta predeterminada"):
            try:
                destino = carpeta_de_archivos()
            except (OSError, ValueError) as error:
                destino = None
                st.error(f"No pude leer la carpeta guardada. {error}")
            with st.form("destino_archivos", border=False):
                ruta_destino = st.text_input(
                    "Carpeta de destino", value=str(destino) if destino else "",
                    help="Pega una ruta o indica una carpeta relativa al proyecto. Se creará si hace falta. "
                         "Deja el campo vacío para volver a archivos_creados.",
                )
                if st.form_submit_button("Guardar carpeta"):
                    try:
                        destino = guardar_carpeta_archivos(ruta_destino)
                        st.success(f"Carpeta predeterminada guardada: {destino}")
                    except (OSError, ValueError, RuntimeError) as error:
                        st.error(f"No pude guardar la carpeta. {error}")

        try:
            carpetas_guardadas = asistente.carpetas_disponibles()
            if carpetas_guardadas:
                st.markdown("**Carpetas creadas**")
                st.dataframe(
                    [{"Nombre": nombre, "Ruta": str(ruta)} for nombre, ruta in carpetas_guardadas.items()],
                    hide_index=True, width="stretch",
                )
            elegida = st.selectbox(
                "Ver archivos de", [None, *carpetas_guardadas],
                format_func=lambda nombre: "Carpeta predeterminada" if nombre is None else nombre,
            )
            carpeta_visible = destino if elegida is None else carpetas_guardadas[elegida]
            archivos_visibles = []
            if carpeta_visible and carpeta_visible.is_dir():
                archivos_visibles = [{"Archivo": ruta.name} for ruta in sorted(carpeta_visible.iterdir()) if ruta.is_file()]
            if carpeta_visible:
                st.caption(str(carpeta_visible))
            if archivos_visibles:
                st.dataframe(archivos_visibles, hide_index=True, width="stretch")
            else:
                st.caption("Todavía no hay archivos en esta carpeta.")
        except (OSError, ValueError) as error:
            st.warning(f"No pude mostrar las carpetas y los archivos. {error}")

    with panel_aplicaciones:
        st.subheader("Aplicaciones")
        if st.button("Actualizar aplicaciones"):
            asistente.catalogo = descubrir_aplicaciones()
            st.rerun()
        opciones = list(asistente.catalogo)
        if opciones:
            editor = st.selectbox("Editor donde se abrirán los archivos", opciones,
                                  index=opciones.index(asistente.editor) if asistente.editor in opciones else 0)
            asistente.editor = editor
            st.dataframe([{"Di «abre…»": n, "Ruta": r} for n, r in asistente.catalogo.items()],
                         hide_index=True, width="stretch", height=240)
        with st.expander("Añadir una aplicación"):
            with st.form("registrar_aplicacion", clear_on_submit=True, border=False):
                nombre_app = st.text_input("Nombre para decirlo por voz", placeholder="Mi editor")
                ruta_app = st.text_input("Ruta del ejecutable o acceso directo", placeholder="C:\\Program Files\\Mi editor\\editor.exe")
                if st.form_submit_button("Registrar aplicación"):
                    try:
                        registrar_aplicacion(nombre_app, ruta_app)
                        asistente.catalogo = descubrir_aplicaciones()
                        st.rerun()
                    except (ValueError, OSError) as error:
                        st.error(str(error))

with plantillas:
    st.subheader("Plantillas de código")
    extension = st.selectbox("Extensión de la plantilla", EXTENSIONES_PLANTILLA)
    st.caption("Si guardas una plantilla, el asistente te ofrecerá usarla al crear un archivo de esta extensión.")
    try:
        guardada = leer_plantilla(extension)
        with st.form(f"plantilla_{extension}"):
            codigo = st.text_area(
                "Código de la plantilla", value=guardada, key=f"codigo_{extension}", height=240,
                placeholder="Pega aquí tu código.",
                help="Para quitar la plantilla de esta extensión, borra el contenido y guarda.",
            )
            if st.form_submit_button("Guardar plantilla"):
                guardar_plantilla(extension, codigo)
                if codigo.strip():
                    st.success(f"Plantilla guardada para {extension}.")
                else:
                    st.success(f"Plantilla eliminada para {extension}.")
    except (OSError, ValueError) as error:
        st.error(f"No pude acceder a la plantilla de {extension}. {error}")

with guia:
    st.subheader("Órdenes de ejemplo")
    st.code("""Muéstrame mis últimos cinco correos
Muéstrame mis correos no leídos
Lee el primero
Responde al primero diciendo mañana enviaré el documento
Confirmar envío
Cancelar
Abre Sublime Text
Abre la calculadora
Crea una carpeta llamada Proyectos
Crea un archivo de Python llamado tarea en la carpeta Proyectos
Crea un archivo de ce más más llamado demo
Crea un archivo de ce llamado suma
Crea un archivo de Java llamado MiClase con plantilla
Crea un archivo de Python llamado tarea
Crea el archivo notas punto txt""", language=None)
    st.subheader("Cómo funciona")
    st.write("SoundDevice captura el micrófono → NumPy prepara el audio → Vosk lo transcribe → RNN/LSTM clasifica la intención → Python realiza la acción → una voz del sistema lee la respuesta.")
    st.write("Los nombres de aplicaciones, archivos y el contenido de las respuestas se extraen de la orden. La red clasifica la acción; no escribe código ni redacta mensajes por sí sola.")
    evaluacion = CARPETA_MODELOS / "evaluacion.json"
    if evaluacion.exists():
        resultados = json.loads(evaluacion.read_text(encoding="utf-8"))
        st.subheader("Comparación de redes")
        st.dataframe([{"Modelo": k.upper(), "Exactitud": f"{v['exactitud']:.1%}", "Frases de prueba": v["ejemplos_prueba"]} for k, v in resultados.items()], hide_index=True)
        st.caption("Conjunto pequeño de frases escritas reservadas para prueba. Estos resultados no representan precisión de voz ni garantizan comprensión general.")
        for tipo, resultado in resultados.items():
            with st.expander(f"Matriz de confusión · {tipo.upper()}"):
                st.caption("Filas: intención real. Columnas: intención predicha.")
                st.dataframe([{"Real": etiqueta, **dict(zip(resultado["intenciones"], fila))} for etiqueta, fila in zip(resultado["intenciones"], resultado["matriz_confusion"])], hide_index=True)
    st.caption(f"Instalación y pasos para conectar Gmail: {BASE / 'README.md'}")
