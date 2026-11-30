import json
import streamlit as st

from aplicaciones import descubrir_aplicaciones, registrar_aplicacion
from archivos import EXTENSIONES_PLANTILLA, guardar_plantilla, leer_plantilla
from asistente import Asistente
from configuracion import BASE, CARPETA_ARCHIVOS, CARPETA_MODELOS

st.set_page_config(page_title="Asistente de voz", layout="wide")


@st.cache_resource
def modelo_voz():
    from reconocimiento import cargar_modelo
    return cargar_modelo()


@st.cache_resource
def modelo_intenciones(tipo):
    from modelo import Clasificador
    return Clasificador(tipo)


if "asistente" not in st.session_state:
    st.session_state.asistente = Asistente()
    st.session_state.historial = []
    st.session_state.ultima_orden = ""

asistente = st.session_state.asistente

st.title("Asistente de voz")
st.caption("Tu correo, tus aplicaciones y tus archivos. Habla o escribe una instrucción.")

with st.sidebar:
    st.header("Configuración")
    sonido = st.toggle("Responder en voz alta", value=True)
    duracion = st.slider("Segundos de grabación", 3, 30, 7)
    dispositivos = [{"indice": None, "nombre": "Micrófono predeterminado"}]
    if st.button("Buscar micrófonos"):
        try:
            from audio import listar_microfonos
            st.session_state.microfonos = listar_microfonos()
        except Exception as error:
            st.error(f"No pude consultar los micrófonos: {error}")
    dispositivos += st.session_state.get("microfonos", [])
    elegido = st.selectbox("Micrófono", dispositivos, format_func=lambda d: d["nombre"])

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
    if sonido:
        try:
            from voz import hablar
            with st.spinner("Leyendo respuesta…"):
                hablar(respuesta)
        except Exception:
            st.warning("No pude reproducir la voz. La respuesta está disponible en pantalla.")


col_voz, col_texto = st.columns([1, 3])
with col_voz:
    escuchar = st.button("Escuchar una orden", type="primary", width="stretch")
    st.caption("Pulsa y espera a que aparezca «Habla ahora».")
with col_texto:
    with st.form("orden_escrita", clear_on_submit=True):
        texto = st.text_input("Escribe una orden o corrige el dictado", placeholder="Abre Sublime Text")
        ejecutar_texto = st.form_submit_button("Ejecutar orden")

if ejecutar_texto and texto.strip():
    ejecutar(texto)
if escuchar:
    try:
        from audio import capturar_audio
        from preprocesamiento import preprocesar_audio
        from reconocimiento import reconocer_voz
        with st.spinner("Preparando reconocimiento de voz…"):
            modelo = modelo_voz()
        with st.spinner(f"Habla ahora. Estoy escuchando durante {duracion} segundos…"):
            audio = capturar_audio(duracion, dispositivo=elegido["indice"])
        with st.spinner("Transcribiendo…"):
            transcripcion = reconocer_voz(preprocesar_audio(audio), modelo)
        ejecutar(transcripcion)
    except Exception as error:
        st.error(f"No pude escuchar: {error}")

if asistente.archivo_pendiente:
    st.subheader(f"¿Usar tu plantilla en {asistente.archivo_pendiente['nombre']}?")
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
if asistente.esperando_dictado:
    st.info("Esperando el texto de tu respuesta. Pulsa Escuchar o escríbelo arriba. Di cancelar para salir.")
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
        st.info("Empieza con «abre Sublime Text» o «crea el archivo demo punto cpp».")
    for mensaje in reversed(st.session_state.historial):
        with st.container(border=True):
            st.caption("Tú")
            st.text(mensaje["orden"])
        with st.container(border=True):
            st.caption("Asistente")
            st.text(mensaje["respuesta"])
    if asistente.ultimo_analisis:
        with st.expander("Cómo se interpretó la última orden"):
            st.json(asistente.ultimo_analisis)

with correos:
    if st.button("Consultar últimos cinco correos"):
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
    st.subheader("Aplicaciones disponibles")
    st.caption("Puedes abrir las aplicaciones detectadas por su nombre. Registra cualquier aplicación que falte.")
    if st.button("Actualizar aplicaciones"):
        asistente.catalogo = descubrir_aplicaciones()
        st.rerun()
    opciones = list(asistente.catalogo)
    if opciones:
        editor = st.selectbox("Editor donde se abrirán los archivos", opciones, index=opciones.index(asistente.editor) if asistente.editor in opciones else 0)
        asistente.editor = editor
        st.dataframe([{"Di «abre…»": n, "Ruta": r} for n, r in asistente.catalogo.items()], hide_index=True, width="stretch", height=240)
    with st.form("registrar_aplicacion", clear_on_submit=True):
        nombre_app = st.text_input("Nombre para decirlo por voz", placeholder="mi editor")
        ruta_app = st.text_input("Ruta del ejecutable o acceso directo", placeholder="C:\\Program Files\\Mi editor\\editor.exe")
        if st.form_submit_button("Registrar aplicación"):
            try:
                registrar_aplicacion(nombre_app, ruta_app)
                asistente.catalogo = descubrir_aplicaciones()
                st.rerun()
            except (ValueError, OSError) as error:
                st.error(str(error))
    st.subheader("Archivos creados")
    st.code(str(CARPETA_ARCHIVOS), language=None)
    st.caption("Puedes crear archivos .cpp, .java, .py, .txt y .md. Guarda tu código inicial en la pestaña Plantillas.")
    if CARPETA_ARCHIVOS.exists():
        st.dataframe([{"Archivo": p.name} for p in sorted(CARPETA_ARCHIVOS.iterdir()) if p.is_file()], hide_index=True)

with plantillas:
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
Crea el archivo demo punto cpp
Crea el archivo MiClase.java con plantilla
Crea el archivo notas punto txt""", language=None)
    st.subheader("Cómo funciona")
    st.write("SoundDevice captura el micrófono → NumPy prepara el audio → Vosk lo transcribe → RNN/LSTM clasifica la intención → Python realiza la acción → pyttsx3 lee la respuesta.")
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
