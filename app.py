import json
import streamlit as st

from aplicaciones import descubrir_aplicaciones, registrar_aplicacion
from archivos import EXTENSIONES_PLANTILLA, carpeta_de_archivos, guardar_carpeta_archivos, guardar_plantilla, leer_plantilla
from asistente import Asistente
from configuracion import BASE, CARPETA_MODELOS

st.set_page_config(page_title="Asistente de voz", layout="wide")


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


ESTILO = """
<style>
:root{--p:#6D5BF0;--p2:#8B5CF6;--p3:#4F46E5;--soft:#EFEBFF;--borde:#E3DDFB;--texto:#1B1840;--suave:#5E5A7E;}
html,body,[class*="css"],.stApp{font-family:"Inter","Segoe UI",system-ui,sans-serif;color:var(--texto);}
.stApp{background:linear-gradient(135deg,#F6F3FF 0%,#FFFFFF 55%,#F3F0FF 100%);}
#MainMenu,footer{visibility:hidden;}
header[data-testid="stHeader"]{background:transparent;}
.block-container{padding-top:2rem;max-width:1180px;}

/* ---- barra lateral ---- */
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#F8F6FF,#FFFFFF);border-right:1px solid var(--borde);}
.marca{display:flex;align-items:center;gap:.7rem;font-weight:800;font-size:1.25rem;margin:.2rem 0 1.4rem;}
.marca .logo{width:40px;height:40px;border-radius:50%;background:linear-gradient(135deg,var(--p2),var(--p3));display:flex;align-items:center;justify-content:center;color:#fff;font-size:1.1rem;}
section[data-testid="stSidebar"] div[role="radiogroup"]{gap:.25rem;}
section[data-testid="stSidebar"] div[role="radiogroup"] label{padding:.65rem .9rem;border-radius:12px;width:100%;cursor:pointer;transition:background .15s;}
section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child{display:none;}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:var(--soft);}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){background:linear-gradient(90deg,#DDD5FF,#EDE8FF);color:var(--p3);font-weight:700;}
.gmail-ok{display:flex;align-items:center;gap:.7rem;background:#fff;border:1px solid var(--borde);border-radius:16px;padding:.8rem;margin-top:1.5rem;box-shadow:0 6px 18px rgba(109,91,240,.08);}
.gmail-ok b{color:#16803C;display:block;font-size:.95rem;}
.gmail-ok span{font-size:.75rem;color:var(--suave);word-break:break-all;}

/* ---- encabezado ---- */
.cab{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:1rem;}
.cab h1{font-size:2.6rem;font-weight:800;margin:0;letter-spacing:-.02em;}
.cab p{color:var(--suave);margin:.2rem 0 0;font-size:1.05rem;}
.avatar{width:44px;height:44px;border-radius:50%;background:linear-gradient(135deg,var(--p2),var(--p3));color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;}

/* ---- tarjeta principal del micrófono ---- */
.st-key-hero{background:linear-gradient(180deg,#FFFFFF,#FBF9FF);border:1.5px solid #D9D0FA;border-radius:26px;padding:1.6rem 1rem 1.2rem;box-shadow:0 14px 40px rgba(109,91,240,.14);}
.st-key-hero [data-testid="stHorizontalBlock"]{align-items:center;}
[class*="st-key-mic"]{display:flex;justify-content:center;}
[class*="st-key-mic"] button{width:124px;height:124px;border-radius:50%;border:none;background:radial-gradient(circle at 30% 25%,#A78BFA,#5B3FE0 70%);box-shadow:0 0 0 14px rgba(139,92,246,.12),0 0 0 28px rgba(139,92,246,.07),0 14px 30px rgba(91,63,224,.45);color:#fff;transition:transform .15s;}
[class*="st-key-mic"] button:hover{transform:scale(1.05);border:none;color:#fff;}
[class*="st-key-mic"] button span,[class*="st-key-mic"] button p{font-size:3.4rem;line-height:1;color:#fff;}
.st-key-mic_stop button{background:radial-gradient(circle at 30% 25%,#FCA5A5,#DC2626 70%);box-shadow:0 0 0 14px rgba(220,38,38,.12),0 0 0 28px rgba(220,38,38,.07),0 14px 30px rgba(220,38,38,.45);animation:latido 1.4s ease-in-out infinite;}
@keyframes latido{0%,100%{transform:scale(1)}50%{transform:scale(1.06)}}
.ondas{display:flex;align-items:center;justify-content:center;gap:7px;height:80px;}
.ondas i{display:block;width:6px;border-radius:4px;background:linear-gradient(180deg,#C4B5FD,#8B5CF6);opacity:.75;}
.ondas.activo i{animation:onda 1s ease-in-out infinite;}
@keyframes onda{0%,100%{transform:scaleY(.45)}50%{transform:scaleY(1.1)}}
.centro{text-align:center;margin-top:1.2rem;}
.centro h3{margin:0;font-size:1.5rem;font-weight:800;}
.centro p{margin:.25rem 0 .6rem;color:var(--suave);}
.pildora{display:inline-block;background:var(--soft);color:var(--texto);padding:.45rem 1.4rem;border-radius:999px;font-size:1.05rem;}

/* ---- accesos rápidos ---- */
[class*="st-key-acc_"] button{height:96px;justify-content:flex-start;text-align:left;gap:.8rem;padding:0 1.2rem;background:#fff;border:1px solid var(--borde);border-radius:18px;box-shadow:0 8px 22px rgba(109,91,240,.08);color:var(--texto);}
[class*="st-key-acc_"] button:hover{border-color:var(--p2);box-shadow:0 10px 26px rgba(109,91,240,.18);color:var(--texto);}
[class*="st-key-acc_"] button p{margin:0;line-height:1.35;font-size:.9rem;color:var(--suave);}
[class*="st-key-acc_"] button p strong{font-size:1.05rem;color:var(--texto);}
[class*="st-key-acc_"] button span[data-testid="stIconMaterial"]{font-size:2rem;color:var(--p);}

/* ---- tarjetas de texto y ejemplos ---- */
.st-key-card_texto,.st-key-card_ejemplos{background:#fff;border:1px solid var(--borde);border-radius:20px;padding:1.2rem 1.3rem;box-shadow:0 8px 22px rgba(109,91,240,.08);}
.titulo-card{font-weight:700;font-size:1.1rem;margin-bottom:.8rem;color:var(--texto);}
.titulo-card b{color:var(--p);margin-right:.5rem;}
.st-key-card_texto [data-testid="stForm"]{border:none;padding:0;}
.st-key-card_texto input{border-radius:12px;}
.st-key-card_texto button[kind="primaryFormSubmit"],.st-key-card_texto button[kind="secondaryFormSubmit"]{background:linear-gradient(135deg,var(--p2),var(--p3));color:#fff;border:none;border-radius:12px;height:2.7rem;}
[class*="st-key-ej_"] button{justify-content:flex-start;background:#F6F3FF;border:none;border-radius:10px;color:var(--texto);padding:.3rem .8rem;min-height:2.3rem;}
[class*="st-key-ej_"] button:hover{background:#E9E3FF;color:var(--p3);}
[class*="st-key-ej_"] button span[data-testid="stIconMaterial"]{color:var(--p);}

/* ---- botones, pestañas, contenedores generales ---- */
.stButton button[kind="primary"]{background:linear-gradient(135deg,var(--p2),var(--p3));border:none;border-radius:12px;}
.stButton button{border-radius:12px;}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px;}
.subtitulo{font-size:1.4rem;font-weight:700;margin:1.4rem 0 .6rem;}
</style>
"""
st.markdown(ESTILO, unsafe_allow_html=True)

PAGINAS = {
    "Inicio": ":material/home: Inicio",
    "Correos": ":material/mail: Correos",
    "Aplicaciones": ":material/apps: Aplicaciones",
    "Archivos": ":material/folder: Archivos",
    "Plantillas": ":material/description: Plantillas",
    "Guía de uso": ":material/help: Guía de uso",
    "Configuración": ":material/settings: Configuración",
}
SUBTITULOS = {
    "Inicio": "Controla tu correo, aplicaciones y archivos con tu voz o texto.",
    "Correos": "Consulta, lee y responde tus correos de Gmail.",
    "Aplicaciones": "Abre aplicaciones por su nombre y registra las que falten.",
    "Archivos": "Elige la carpeta donde se crean tus archivos.",
    "Plantillas": "Guarda tu código inicial para cada tipo de archivo.",
    "Guía de uso": "Órdenes de ejemplo y cómo funciona el asistente.",
    "Configuración": "Micrófono, voz, Gmail y modelo de intenciones.",
}

if "asistente" not in st.session_state:
    st.session_state.asistente = Asistente()
    st.session_state.historial = []
    st.session_state.ultima_orden = ""
st.session_state.setdefault("pagina", "Inicio")

asistente = st.session_state.asistente
grabadora = grabadora_de_sesion()
grabando = grabadora.grabando

st.title("Asistente de voz")
st.caption("Tu correo, tus aplicaciones y tus archivos. Habla o escribe una instrucción.")

with st.sidebar:
    st.header("Configuración")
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


col_voz, col_texto = st.columns([1, 3])
with col_voz:
    if grabando:
        st.button("Apagar micrófono y procesar", type="primary", width="stretch",
                  on_click=cambiar_microfono, args=(False,))
        st.info("Grabando. Habla ahora.")
    else:
        st.button("Encender micrófono", type="primary", width="stretch",
                  on_click=cambiar_microfono, args=(True, elegido["indice"]))
        st.caption("Enciéndelo para hablar y apágalo al terminar.")
with col_texto:
    with st.form("orden_escrita", clear_on_submit=True):
        texto = st.text_input("Escribe una orden o corrige el dictado", placeholder="Abre Sublime Text")
        ejecutar_texto = st.form_submit_button("Ejecutar orden")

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

if asistente.archivo_pendiente and asistente.archivo_pendiente.get("falta_lenguaje"):
    st.subheader("¿De qué lenguaje es el archivo?")
    for columna, lenguaje in zip(st.columns(5), ("C", "C++", "Java", "Python", "Cancelar")):
        if columna.button(lenguaje, key=f"elegir_lenguaje_{lenguaje}"):
            ejecutar(lenguaje)
            st.rerun()
elif asistente.archivo_pendiente and asistente.archivo_pendiente["nombre"] is None:
    st.info(f"¿Qué nombre le damos al archivo {asistente.archivo_pendiente['extension']}? Puedes decirlo o escribirlo.")
    if st.button("Cancelar creación"):
        ejecutar("cancelar")
        st.rerun()
elif asistente.archivo_pendiente:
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


def historial():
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
        with st.container(border=True):
            st.text(f"De: {asistente.seleccionado['remitente']}\nAsunto: {asistente.seleccionado['asunto']}")
            st.text(asistente.seleccionado["cuerpo"])
        if st.button("Dictar respuesta a este correo", disabled=bool(asistente.pendiente)):
            ejecutar("responde al correo seleccionado")
            st.rerun()
    st.caption("Leer aquí no cambia el estado de leído en Gmail. Las respuestas se envían solo después de confirmarlas.")

with aplicaciones:
    st.subheader("Carpeta de archivos")
    try:
        destino = carpeta_de_archivos()
    except (OSError, ValueError) as error:
        destino = None
        st.error(f"No pude leer la carpeta guardada. {error}")
    with st.form("destino_archivos"):
        ruta_destino = st.text_input(
            "Carpeta de destino", value=str(destino) if destino else "",
            help="Pega una ruta o indica una carpeta relativa al proyecto. Se creará si hace falta. "
                 "Deja el campo vacío para volver a archivos_creados.",
        )
        if st.form_submit_button("Guardar carpeta"):
            try:
                destino = guardar_carpeta_archivos(ruta_destino)
                st.success(f"Los próximos archivos se guardarán en {destino}.")
            except (OSError, ValueError, RuntimeError) as error:
                st.error(f"No pude guardar la carpeta. {error}")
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
    st.subheader("Archivos en la carpeta de destino")
    st.caption("Puedes crear archivos .c, .cpp, .java, .py, .txt y .md. Guarda tu código inicial en la pestaña Plantillas.")
    try:
        if destino and destino.is_dir():
            st.dataframe([{"Archivo": p.name} for p in sorted(destino.iterdir()) if p.is_file()], hide_index=True)
    except OSError as error:
        st.warning(f"No pude mostrar los archivos de {destino}. {error}")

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

# =====================================================================
# GUÍA DE USO
# =====================================================================
elif pagina == "Guía de uso":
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

# =====================================================================
# CONFIGURACIÓN
# =====================================================================
elif pagina == "Configuración":
    st.toggle("Responder en voz alta", value=sonido, key="w_sonido", on_change=guardar_ajuste, args=("sonido",))

    st.markdown('<div class="subtitulo">Micrófono</div>', unsafe_allow_html=True)
    if st.button("Buscar micrófonos", disabled=grabando, icon=":material/search:"):
        try:
            from audio import listar_microfonos
            st.session_state.microfonos = listar_microfonos()
            st.rerun()
        except Exception as error:
            st.error(f"No pude consultar los micrófonos: {error}")
    st.selectbox("Micrófono", dispositivos, index=dispositivos.index(elegido), format_func=lambda d: d["nombre"],
                 disabled=grabando, key="w_micro", on_change=guardar_ajuste, args=("micro",))

    st.markdown('<div class="subtitulo">Gmail</div>', unsafe_allow_html=True)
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
        conectar_gmail("cfg_conectar")
    st.caption("El botón desconecta esta sesión; el permiso de Google se conserva en este equipo.")

    st.markdown('<div class="subtitulo">Modelo de intenciones</div>', unsafe_allow_html=True)
    st.selectbox("Interpretar órdenes con", opciones_modelo, index=opciones_modelo.index(modo),
                 key="w_modo", on_change=guardar_ajuste, args=("modo",))
    if aviso_modelo:
        st.warning(aviso_modelo)
    st.caption("RNN y LSTM clasifican la intención. Los comandos directos permiten probar sin entrenamiento.")
