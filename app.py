from html import escape
import json
import streamlit as st

from aplicaciones import descubrir_aplicaciones, registrar_aplicacion
from archivos import EXTENSIONES_PLANTILLA, carpeta_de_archivos, guardar_carpeta_archivos, guardar_plantilla, leer_plantilla
from asistente import Asistente
from configuracion import BASE, CARPETA_MODELOS

st.set_page_config(page_title="Asistente de voz", page_icon="🎙️", layout="wide")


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
:root{--p:#6D5BF0;--p2:#8B5CF6;--p3:#4F46E5;--soft:#EFEBFF;--borde:#E3DDFB;--texto:#1B1840;--suave:#5E5A7E;--azul-titulo:#1754A5;}
html,body,[class*="css"],.stApp{font-family:"Inter","Segoe UI",system-ui,sans-serif;color:var(--texto);}
.stApp{background:linear-gradient(135deg,#F6F3FF 0%,#FFFFFF 55%,#F3F0FF 100%);}
#MainMenu,footer{visibility:hidden;}
header[data-testid="stHeader"]{background:transparent;}
.block-container{padding-top:2rem;max-width:1180px;}
.block-container:has(.st-key-hero){max-width:1480px;padding-inline:clamp(1rem,3vw,3rem);}

/* ---- barra lateral ---- */
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#F8F6FF,#FFFFFF);border-right:1px solid var(--borde);}
.marca{font-weight:800;font-size:1.25rem;margin:.2rem 0 1.4rem;color:var(--azul-titulo);}
section[data-testid="stSidebar"] div[role="radiogroup"]{gap:.25rem;}
section[data-testid="stSidebar"] div[role="radiogroup"] label{padding:.65rem .9rem;border-radius:12px;width:100%;cursor:pointer;transition:background .15s;}
section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child{display:none;}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:var(--soft);}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){background:linear-gradient(90deg,#DDD5FF,#EDE8FF);color:var(--p3);font-weight:700;}
.gmail-ok{display:flex;align-items:center;gap:.7rem;background:#fff;border:1px solid var(--borde);border-radius:16px;padding:.8rem;margin-top:1.5rem;box-shadow:0 6px 18px rgba(109,91,240,.08);}
.gmail-ok b{color:#16803C;display:block;font-size:.95rem;}
.gmail-ok span{font-size:.75rem;color:var(--suave);word-break:break-all;}

/* ---- encabezado ---- */
.cab{margin-bottom:1rem;}
.cab h1{font-size:2.6rem;font-weight:800;margin:0;letter-spacing:-.02em;}
.cab.inicio h1{color:var(--azul-titulo);}
.cab p{color:var(--suave);margin:.2rem 0 0;font-size:1.05rem;}

/* ---- tarjeta principal del micrófono ---- */
.st-key-hero{width:100%;background:linear-gradient(180deg,#FFFFFF,#FBF9FF);border:1.5px solid #D9D0FA;border-radius:26px;padding:2rem 1rem 1.5rem;box-shadow:0 14px 40px rgba(109,91,240,.14);}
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
.estado-microfono{text-align:center;margin:1rem 0 0;color:var(--texto);font-size:1.2rem;font-weight:700;}
.estado-microfono.grabando{color:#A61B29;}

/* ---- tarjetas de texto y ejemplos ---- */
.st-key-card_texto,.st-key-card_ejemplos,.st-key-card_conversacion{background:#fff;border:1px solid var(--borde);border-radius:20px;padding:1.2rem 1.3rem;box-shadow:0 8px 22px rgba(109,91,240,.08);}
.titulo-card{font-weight:700;font-size:1.1rem;margin-bottom:.8rem;color:var(--texto);}
.st-key-card_texto [data-testid="stForm"]{border:none;padding:0;}
.st-key-card_texto input{border-radius:12px;}
.st-key-card_texto button[kind="primaryFormSubmit"],.st-key-card_texto button[kind="secondaryFormSubmit"]{background:linear-gradient(135deg,var(--p2),var(--p3));color:#fff;border:none;border-radius:12px;height:2.7rem;}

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
    "Correos": "Consulta, lee y responde tus correos de Gmail.",
    "Aplicaciones": "Abre aplicaciones por su nombre y registra las que falten.",
    "Archivos": "Crea carpetas y elige dónde guardar tus archivos.",
    "Plantillas": "Guarda tu código inicial para cada tipo de archivo.",
    "Guía de uso": "Órdenes de ejemplo y cómo funciona el asistente.",
    "Configuración": "Micrófono, voz, Gmail y modelo de intenciones.",
}

EJEMPLOS = """
**Abrir aplicaciones**

- «Abre Sublime Text».
- «Abre la calculadora».

**Crear archivos**

- «Crea un archivo de Python llamado tarea».
- «Crea un archivo de Java llamado Demo con plantilla».

**Crear carpetas y guardar archivos en ellas**

- En dos órdenes: «Crea una carpeta llamada Proyectos». Luego, «Crea un archivo de Python llamado práctica en la carpeta Proyectos».
- En una orden: «Crea una carpeta llamada Laboratorio y dentro crea un archivo de Python llamado notas».

**Consultar y responder correos**

- «Muéstrame mis correos no leídos».
- «Lee el primero».
- «Responde al primero diciendo gracias, recibí el documento».
"""

if "asistente" not in st.session_state:
    st.session_state.asistente = Asistente()
    st.session_state.historial = []
    st.session_state.ultima_orden = ""
st.session_state.setdefault("pagina", "Inicio")

asistente = st.session_state.asistente
grabadora = grabadora_de_sesion()
grabando = grabadora.grabando


def ajuste(clave, defecto):
    return st.session_state.setdefault("cfg_" + clave, defecto)


def guardar_ajuste(clave):
    st.session_state["cfg_" + clave] = st.session_state["w_" + clave]


def conectar_gmail(clave):
    if st.button("Conectar Gmail", type="primary", key=clave, icon=":material/link:"):
        try:
            with st.spinner("Completa la autorización en el navegador…"):
                asistente.gmail.conectar()
            st.rerun()
        except Exception as error:
            st.error(f"No pude conectar Gmail: {error}")


# ---------- ajustes globales (se editan en Configuración) ----------
sonido = ajuste("sonido", True)
dispositivos = [{"indice": None, "nombre": "Micrófono predeterminado"}] + st.session_state.get("microfonos", [])
elegido = ajuste("micro", dispositivos[0])
if elegido not in dispositivos:
    elegido = st.session_state["cfg_micro"] = dispositivos[0]

disponibles = [tipo.upper() for tipo in ("lstm", "rnn") if (CARPETA_MODELOS / f"{tipo}.pt").exists()]
opciones_modelo = disponibles + ["Comandos directos"]
modo = ajuste("modo", opciones_modelo[0])
if modo not in opciones_modelo:
    modo = st.session_state["cfg_modo"] = opciones_modelo[0]
asistente.clasificador = None
aviso_modelo = None
if modo != "Comandos directos":
    try:
        asistente.clasificador = modelo_intenciones(modo.lower())
    except Exception as error:
        aviso_modelo = f"Modelo no disponible: {error}. Se usarán comandos directos."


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


# ---------- barra lateral ----------
with st.sidebar:
    st.markdown('<div class="marca">Asistente de voz</div>', unsafe_allow_html=True)
    st.radio("Navegación", list(PAGINAS), key="pagina", format_func=PAGINAS.get,
             label_visibility="collapsed", disabled=grabando)
    if asistente.gmail.cuenta:
        st.markdown(
            f'<div class="gmail-ok"><div style="font-size:1.6rem">✉️</div>'
            f'<div><b>Gmail conectado</b><span>{escape(asistente.gmail.cuenta)}</span></div></div>',
            unsafe_allow_html=True,
        )
    else:
        st.write("")
        conectar_gmail("side_conectar")

pagina = st.session_state.pagina
titulo = "Asistente de voz" if pagina == "Inicio" else pagina
clase_cabecera = "cab inicio" if pagina == "Inicio" else "cab"
subtitulo = f"<p>{SUBTITULOS[pagina]}</p>" if pagina != "Inicio" else ""
st.markdown(
    f'<div class="{clase_cabecera}"><h1>{titulo}</h1>{subtitulo}</div>',
    unsafe_allow_html=True,
)

# ---------- audio grabado: se procesa antes de pintar la página ----------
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


def ondas(activo):
    alturas = [14, 26, 44, 60, 46, 30, 16]
    barras = "".join(f'<i style="height:{h}px;animation-delay:{i * 0.12:.2f}s"></i>' for i, h in enumerate(alturas))
    return f'<div class="ondas {"activo" if activo else ""}">{barras}</div>'


def flujos_pendientes():
    archivo = asistente.archivo_pendiente
    if archivo and archivo.get("falta_carpeta"):
        with st.container(border=True):
            st.subheader("¿Dónde quieres guardar el archivo?")
            carpetas = archivo["carpetas"]
            nombres = list(carpetas)
            elegida = st.selectbox("Elige la carpeta de destino", nombres, index=None,
                                  placeholder="Selecciona una carpeta", disabled=grabando)
            if elegida is not None:
                st.caption(str(carpetas[elegida]))
            guardar, cancelar = st.columns(2)
            if guardar.button("Guardar en esta carpeta", type="primary", disabled=grabando or elegida is None):
                ejecutar(f"opción {nombres.index(elegida) + 1}")
                st.rerun()
            if cancelar.button("Cancelar creación", disabled=grabando):
                ejecutar("cancelar")
                st.rerun()
    elif archivo and archivo.get("falta_lenguaje"):
        st.subheader("¿De qué lenguaje es el archivo?")
        for columna, lenguaje in zip(st.columns(5), ("C", "C++", "Java", "Python", "Cancelar")):
            if columna.button(lenguaje, key=f"elegir_lenguaje_{lenguaje}", disabled=grabando):
                ejecutar(lenguaje)
                st.rerun()
    elif archivo and archivo["nombre"] is None:
        st.info(f"¿Qué nombre le damos al archivo {archivo['extension']}? Puedes decirlo o escribirlo en Inicio.")
        if st.button("Cancelar creación", disabled=grabando):
            ejecutar("cancelar")
            st.rerun()
    elif archivo:
        st.subheader(f"¿Usar tu plantilla en {archivo['nombre']}?")
        usar, vacio, cancelar_archivo = st.columns(3)
        if usar.button("Sí, usar plantilla", type="primary", disabled=grabando):
            ejecutar("sí")
            st.rerun()
        if vacio.button("No, crear vacío", disabled=grabando):
            ejecutar("no")
            st.rerun()
        if cancelar_archivo.button("Cancelar creación", disabled=grabando):
            ejecutar("cancelar")
            st.rerun()
    elif asistente.esperando_nombre_carpeta:
        st.info("¿Cómo se llamará la carpeta? Puedes decir o escribir el nombre en Inicio.")
        if st.button("Cancelar carpeta", disabled=grabando):
            ejecutar("cancelar")
            st.rerun()
    if asistente.esperando_dictado:
        st.info("Dicta o escribe tu respuesta en Inicio. Puedes decir «cancelar» para salir.")
    if asistente.pendiente:
        st.subheader("Revisa tu respuesta antes de enviarla")
        st.text(f"Para: {asistente.pendiente['destinatario']}\nAsunto: {asistente.pendiente['asunto']}")
        st.text(asistente.pendiente["texto"])
        enviar, cancelar = st.columns(2)
        if enviar.button("Confirmar envío", type="primary", disabled=grabando):
            ejecutar("confirmar envío")
            st.rerun()
        if cancelar.button("Cancelar respuesta", disabled=grabando):
            ejecutar("cancelar")
            st.rerun()


def historial():
    if not st.session_state.historial:
        st.info("Prueba con «crea una carpeta llamada Proyectos» o «muéstrame mis últimos cinco correos».")
    for mensaje in reversed(st.session_state.historial):
        if mensaje["orden"].strip():
            with st.container(border=True):
                st.caption("Tú")
                st.text(mensaje["orden"])
        with st.container(border=True):
            st.caption("Asistente")
            st.text(mensaje["respuesta"])
    if asistente.ultimo_analisis:
        with st.expander("Cómo se interpretó la última orden"):
            st.json(asistente.ultimo_analisis)


flujos_pendientes()

# =====================================================================
# INICIO
# =====================================================================
if pagina == "Inicio":
    with st.container(key="hero"):
        izq, centro, der = st.columns([2, 1.2, 2], vertical_alignment="center")
        izq.markdown(ondas(grabando), unsafe_allow_html=True)
        with centro:
            if grabando:
                st.button(":material/stop:", key="mic_stop", on_click=cambiar_microfono, args=(False,),
                          help="Apagar micrófono y procesar")
            else:
                st.button(":material/mic:", key="mic", on_click=cambiar_microfono,
                          args=(True, elegido["indice"]), help="Encender micrófono")
        der.markdown(ondas(grabando), unsafe_allow_html=True)
        estado = "Grabando… habla ahora" if grabando else "Toca para hablar"
        clase_estado = "estado-microfono grabando" if grabando else "estado-microfono"
        st.markdown(f'<p class="{clase_estado}" role="status">{estado}</p>', unsafe_allow_html=True)

    st.write("")
    col_ordenes, col_conversacion = st.columns([1, 1.2], gap="medium")
    with col_ordenes:
        with st.container(key="card_texto"):
            st.markdown('<div class="titulo-card">Enviar orden por texto</div>', unsafe_allow_html=True)
            with st.form("orden_escrita", clear_on_submit=True, border=False):
                campo, boton = st.columns([5, 1], vertical_alignment="bottom")
                texto = campo.text_input("Orden", placeholder="Escribe aquí una orden…", label_visibility="collapsed")
                ejecutar_texto = boton.form_submit_button("Enviar", type="primary",
                                                         width="stretch", disabled=grabando)
            st.caption("También puedes corregir aquí lo que dictaste.")
        with st.container(key="card_ejemplos"):
            st.markdown('<div class="titulo-card">Órdenes de ejemplo</div>', unsafe_allow_html=True)
            st.markdown(EJEMPLOS)

    if ejecutar_texto and texto.strip():
        ejecutar(texto)
        st.rerun()

    with col_conversacion:
        with st.container(key="card_conversacion"):
            st.markdown('<div class="titulo-card">Conversación</div>', unsafe_allow_html=True)
            historial()

# =====================================================================
# CORREOS
# =====================================================================
elif pagina == "Correos":
    if st.button("Consultar últimos cinco correos", type="primary", icon=":material/refresh:"):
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
    st.markdown('<div class="subtitulo">Conversación</div>', unsafe_allow_html=True)
    historial()

# =====================================================================
# APLICACIONES
# =====================================================================
elif pagina == "Aplicaciones":
    st.caption("Puedes abrir las aplicaciones detectadas por su nombre. Registra cualquier aplicación que falte.")
    if st.button("Actualizar aplicaciones", icon=":material/refresh:"):
        asistente.catalogo = descubrir_aplicaciones()
        st.rerun()
    opciones = list(asistente.catalogo)
    if opciones:
        editor = st.selectbox("Editor donde se abrirán los archivos", opciones, index=opciones.index(asistente.editor) if asistente.editor in opciones else 0)
        asistente.editor = editor
        st.dataframe([{"Di «abre…»": n, "Ruta": r} for n, r in asistente.catalogo.items()], hide_index=True, width="stretch", height=240)
    st.markdown('<div class="subtitulo">Registrar una aplicación</div>', unsafe_allow_html=True)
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

# =====================================================================
# ARCHIVOS
# =====================================================================
elif pagina == "Archivos":
    st.subheader("Crear carpeta")
    st.caption("También puedes decir «crea una carpeta llamada Proyectos» desde Inicio.")
    with st.form("crear_carpeta", clear_on_submit=True):
        nombre = st.text_input("Nombre de la carpeta", placeholder="Proyectos")
        hay_orden_pendiente = bool(
            asistente.archivo_pendiente or asistente.esperando_nombre_carpeta
            or asistente.pendiente or asistente.esperando_dictado
        )
        if st.form_submit_button("Crear carpeta", icon=":material/create_new_folder:",
                                 disabled=hay_orden_pendiente):
            if not nombre.strip():
                st.warning("Escribe el nombre de la carpeta.")
            else:
                st.text(ejecutar(f'crea una carpeta llamada "{nombre.strip()}"'))

    try:
        destino = carpeta_de_archivos()
    except (OSError, ValueError) as error:
        destino = None
        st.error(f"No pude leer la carpeta guardada. {error}")
    st.markdown('<div class="subtitulo" style="margin-top:0">Carpeta de archivos</div>', unsafe_allow_html=True)
    with st.form("destino_archivos"):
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
    st.subheader("Carpetas y archivos")
    st.caption("Di «crea un archivo de Python llamado tarea en la carpeta Proyectos» desde Inicio.")
    try:
        carpetas = asistente.carpetas_disponibles()
        if carpetas:
            st.dataframe([{"Carpeta": nombre, "Ruta": str(ruta)} for nombre, ruta in carpetas.items()],
                         hide_index=True, width="stretch")
        elegida = st.selectbox("Ver archivos de", [None, *carpetas],
                               format_func=lambda nombre: "Carpeta predeterminada" if nombre is None else nombre)
        carpeta_visible = destino if elegida is None else carpetas[elegida]
        archivos = []
        if carpeta_visible and carpeta_visible.is_dir():
            archivos = [{"Archivo": ruta.name} for ruta in sorted(carpeta_visible.iterdir()) if ruta.is_file()]
        if carpeta_visible:
            st.caption(str(carpeta_visible))
        if archivos:
            st.dataframe(archivos, hide_index=True, width="stretch")
        else:
            st.caption("Todavía no hay archivos en esta carpeta.")
    except (OSError, ValueError) as error:
        st.warning(f"No pude mostrar las carpetas y los archivos. {error}")

# =====================================================================
# PLANTILLAS
# =====================================================================
elif pagina == "Plantillas":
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
    st.markdown(EJEMPLOS)
    st.subheader("Conectar Gmail")
    st.markdown("""
1. **Proyecto de Google Cloud.** Si tu equipo ya tiene un proyecto, selecciónalo en la barra superior. Si necesitas uno nuevo, pulsa **Crear proyecto**, ponle un nombre y pulsa **Crear**. Selecciona ese mismo proyecto en los pasos siguientes. [Administrar proyectos](https://console.cloud.google.com/cloud-resource-manager)
2. **Gmail API.** Abre la ficha de Gmail API y pulsa **Habilitar**. Si ves **Administrar**, ya está habilitada. [Abrir Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com)
3. **Consentimiento.** En **Google Auth Platform**, pulsa **Comenzar** si es la primera vez. Escribe el nombre del asistente y el correo de soporte, y pulsa **Siguiente**. Para Gmail personal, elige **Externo**, indica un correo de contacto y completa el asistente con **Crear**. En **Público**, deja la app **En pruebas** y pulsa **Usuarios de prueba → Agregar usuarios**. Escribe tu Gmail y pulsa **Guardar**. [Abrir Información de la marca](https://console.cloud.google.com/auth/branding) · [Guía de consentimiento](https://developers.google.com/workspace/guides/configure-oauth-consent?hl=es-419)
4. **Permisos.** En **Acceso a los datos → Agregar o quitar permisos**, selecciona `https://www.googleapis.com/auth/gmail.readonly` para leer y `https://www.googleapis.com/auth/gmail.send` para enviar. Guarda los cambios. [Abrir Acceso a los datos](https://console.cloud.google.com/auth/scopes)
5. **Credenciales.** En **Clientes → Crear cliente**, selecciona **Aplicación de escritorio**, asigna un nombre y pulsa **Crear**. Descarga el JSON y renómbralo a `credentials.json`. Ponlo dentro de la carpeta `.credentials`, al lado de `app.py` en la estructura del proyecto. [Abrir Clientes](https://console.cloud.google.com/auth/clients)
6. **Conectar y probar.** Pulsa **Conectar Gmail** en el menú lateral del asistente. Selecciona la cuenta que agregaste como usuaria de prueba y concede el acceso en el navegador. Cuando veas **Gmail conectado**, entra en **Correos → Consultar últimos cinco correos**.

El asistente guarda la autorización en `.credentials/token.json`. Cuando abras una nueva sesión, pulsa **Conectar Gmail** para reutilizarla mientras siga vigente. Si ves `access_denied`, comprueba que elegiste la misma cuenta que agregaste en **Usuarios de prueba**.
""")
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
