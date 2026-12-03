from collections import Counter

from aplicaciones import abrir_aplicacion, descubrir_aplicaciones
from archivos import (
    EXTENSIONES_PLANTILLA, carpeta_de_archivos, carpetas_creadas, crear_archivo,
    crear_carpeta, leer_plantilla, localizar_carpeta, ruta_archivo_nuevo, validar_nombre_carpeta,
)
from comandos import (
    NUMEROS, extension_lenguaje, interpretar, nombre_carpeta, nombre_con_extension,
    nombre_con_numero_final, normalizar, orden_por_lenguaje,
)
from correo import Gmail, preparar_respuesta

AYUDA = (
    "Puedes decir: muéstrame mis últimos cinco correos; lee el primero; "
    "responde al primero diciendo mañana enviaré el documento; abre Sublime Text; "
    "crea una carpeta llamada Proyectos, o crea un archivo de Python llamado demo en la carpeta Proyectos. "
    "Para crear varias, di crea las carpetas hola y prueba y prueba dos. "
    "Si tienes una plantilla guardada, puedes elegir si usarla. "
    "Para enviar una respuesta di confirmar envío. Para descartarla di cancelar."
)
PREGUNTA_LENGUAJE = "¿De qué lenguaje es el archivo? Puedes decir ce, ce más más, Java o Python."
ORDEN_NO_RECONOCIDA = "No reconocí la orden. Puedes repetirla o escribirla."
PREGUNTA_CARPETA = "¿Dónde quieres guardar el archivo? Di el nombre de la carpeta o elige una opción en pantalla."
PREGUNTA_NOMBRE_CARPETA = "¿Qué nombre le damos a la carpeta? Puedes decirlo o escribirlo."
DESTINO_PREDETERMINADO = "Destino predeterminado"


class Asistente:
    def __init__(self, gmail=None, catalogo=None):
        self.gmail = gmail if gmail is not None else Gmail()
        self.catalogo = catalogo if catalogo is not None else descubrir_aplicaciones()
        self.editor = "sublime text" if "sublime text" in self.catalogo else "bloc de notas"
        self.correos = []
        self.seleccionado = None
        self.pendiente = None
        self.esperando_dictado = False
        self.archivo_pendiente = None
        self.carpeta_pendiente = None
        self.clasificador = None
        self.ultimo_analisis = {}

    def seleccionar_correo(self, numero=None):
        if numero is None and self.seleccionado:
            return self.seleccionado
        numero = 1 if numero is None else numero
        if not self.correos:
            raise ValueError("Primero pide que consulte tus correos.")
        if not 1 <= numero <= len(self.correos):
            raise ValueError(f"Elige un correo entre 1 y {len(self.correos)}.")
        correo = self.gmail.leer(self.correos[numero - 1]["id"])
        self.seleccionado = correo
        return correo

    def preparar(self, texto):
        self.pendiente = preparar_respuesta(self.seleccionado, texto, self.gmail.cuenta)
        self.esperando_dictado = False
        return (
            f"Respuesta para {self.pendiente['destinatario']}: {texto}. "
            "Revisa el borrador y di confirmar envío o cancelar."
        )

    def abrir_archivo_creado(self, ruta):
        try:
            abrir_aplicacion(self.editor, self.catalogo, archivo=ruta)
        except (OSError, ValueError) as error:
            return f"Archivo creado en {ruta}. No pude abrir el editor: {error}"
        return f"Archivo creado en {ruta} y enviado a {self.editor}."

    def carpetas_disponibles(self):
        rutas = sorted(carpetas_creadas(), key=lambda ruta: (normalizar(ruta.name), str(ruta)))
        cantidades = Counter(normalizar(ruta.name) for ruta in rutas)
        return {
            f"{ruta.name} ({ruta.parent})"
            if cantidades[normalizar(ruta.name)] > 1 or normalizar(ruta.name) == normalizar(DESTINO_PREDETERMINADO)
            else ruta.name: ruta
            for ruta in rutas
        }

    @property
    def esperando_nombre_carpeta(self):
        return self.carpeta_pendiente is not None

    def iniciar_carpeta(self, nombre, archivo=None):
        if not nombre:
            self.carpeta_pendiente = {"archivo": archivo}
            return PREGUNTA_NOMBRE_CARPETA
        if archivo is None:
            ruta = crear_carpeta(nombre)
            self.carpeta_pendiente = None
            return f"Carpeta creada en {ruta}."
        pedido = archivo.get("carpeta")
        if pedido and normalizar(pedido) != normalizar(nombre):
            return f"La orden menciona dos carpetas. Si quieres usar {nombre}, di «y dentro crea un archivo» sin repetir el destino."
        ruta = crear_carpeta(nombre, reutilizar=True)
        self.carpeta_pendiente = None
        return f"Carpeta lista en {ruta}. {self.iniciar_archivo(archivo, ruta)}"

    def crear_varias_carpetas(self, nombres):
        if len(nombres) < 2 or not all(nombres):
            return "Indica los nombres de las carpetas. Por ejemplo, crea las carpetas hola y prueba y prueba dos."
        nombres = dict.fromkeys(validar_nombre_carpeta(nombre) for nombre in nombres)
        base = carpeta_de_archivos().resolve()
        creadas = []
        avisos = []
        for nombre in nombres:
            try:
                creadas.append(crear_carpeta(nombre, base=base).name)
            except (OSError, ValueError) as error:
                avisos.append(f"No se pudo crear {nombre}. {error}")
        mensajes = [f"Carpetas creadas en {base}. {', '.join(creadas)}."] if creadas else []
        return " ".join(mensajes + avisos)

    def resolver_destino(self, orden):
        base = carpeta_de_archivos().resolve()
        carpetas = {nombre: ruta for nombre, ruta in self.carpetas_disponibles().items() if ruta != base}
        pedido = orden.get("carpeta")
        if pedido is None and not carpetas:
            return base
        opciones = {DESTINO_PREDETERMINADO: base, **carpetas}
        ruta = self.buscar_carpeta(pedido or "", opciones)
        if ruta is None:
            self.archivo_pendiente = {
                "nombre": orden["nombre"], "orden": orden, "falta_carpeta": True, "carpetas": opciones,
            }
        return ruta

    def buscar_carpeta(self, texto, opciones):
        nombre = normalizar(texto)
        if not nombre:
            return None
        if nombre.startswith("opcion "):
            numero = nombre.removeprefix("opcion ")
            indice = int(numero) if numero.isdecimal() and len(numero) < 10 else NUMEROS.get(numero)
            if indice is not None and 1 <= indice <= len(opciones):
                ruta = list(opciones.values())[indice - 1]
                return ruta if indice == 1 or ruta.is_dir() else None
        coincidencias = {ruta for etiqueta, ruta in opciones.items() if nombre in {normalizar(etiqueta), normalizar(ruta.name)}}
        if coincidencias:
            if len(coincidencias) != 1:
                return None
            ruta = coincidencias.pop()
            return ruta if ruta == opciones[DESTINO_PREDETERMINADO] or ruta.is_dir() else None
        ruta = localizar_carpeta(texto, opciones[DESTINO_PREDETERMINADO])
        if ruta is not None:
            return ruta
        nombre_numerado = nombre_con_numero_final(nombre)
        if nombre_numerado != nombre:
            coincidencias = {ruta for ruta in opciones.values() if normalizar(ruta.name) == nombre_numerado and ruta.is_dir()}
            if len(coincidencias) == 1:
                return coincidencias.pop()
        return None

    def preguntar_carpeta(self):
        etiquetas = list(self.archivo_pendiente["carpetas"])
        eleccion = ", ".join(etiqueta.split(" (", 1)[0] for etiqueta in etiquetas[:4])
        return f"{PREGUNTA_CARPETA} Opciones: {eleccion}."

    def iniciar_archivo(self, orden, carpeta=None):
        nombre = orden["nombre"]
        if carpeta is None:
            carpeta = self.resolver_destino(orden)
            if carpeta is None:
                return self.preguntar_carpeta()
        if orden.get("falta_lenguaje"):
            self.archivo_pendiente = {**orden, "carpeta": carpeta}
            return PREGUNTA_LENGUAJE
        if not nombre and orden.get("extension"):
            self.archivo_pendiente = {
                "nombre": None, "extension": orden["extension"], "plantilla": orden["plantilla"], "carpeta": carpeta,
            }
            return f"¿Qué nombre le damos al archivo {orden['extension']}? Di un nombre como tarea, o di cancelar."
        if orden["plantilla"] is None:
            ruta = ruta_archivo_nuevo(nombre, carpeta)
            extension = ruta.suffix.lower()
            contenido = leer_plantilla(extension) if extension in EXTENSIONES_PLANTILLA else ""
            if contenido:
                self.archivo_pendiente = {"nombre": nombre, "contenido": contenido, "carpeta": ruta.parent}
                return f"¿Quieres usar tu plantilla de {extension} en {nombre}? Di sí, no o cancelar."
        ruta = crear_archivo(nombre, bool(orden["plantilla"]), carpeta)
        self.archivo_pendiente = None
        return self.abrir_archivo_creado(ruta)

    def responder_archivo(self, texto):
        pendiente = self.archivo_pendiente
        nombre = pendiente["nombre"]
        respuesta = normalizar(texto).replace(",", "")
        if respuesta in {"cancelar", "cancela", "cancelar creacion"}:
            self.archivo_pendiente = None
            return "Creación de archivo cancelada."
        if pendiente.get("falta_carpeta") or pendiente.get("falta_lenguaje") or nombre is None:
            nueva_orden = interpretar(texto)
            if nueva_orden["intencion"] in {"crear_archivo", "crear_carpeta", "crear_carpetas"}:
                self.archivo_pendiente = None
                return self.procesar_orden(nueva_orden, texto)
        if pendiente.get("falta_carpeta"):
            carpeta = self.buscar_carpeta(texto, pendiente["carpetas"])
            if carpeta is None:
                carpeta = self.buscar_carpeta(nombre_carpeta(texto), pendiente["carpetas"])
            if carpeta is None:
                return self.preguntar_carpeta()
            return self.iniciar_archivo(pendiente["orden"], carpeta)
        if pendiente.get("falta_lenguaje"):
            extension = extension_lenguaje(texto)
            if extension is None:
                return PREGUNTA_LENGUAJE
            orden = orden_por_lenguaje(nombre, extension, pendiente["plantilla"])
            return self.procesar_orden(orden, texto, pendiente["carpeta"])
        if nombre is None:
            nombre = nombre_con_extension(texto, pendiente["extension"])
            return self.iniciar_archivo({**pendiente, "nombre": nombre}, pendiente["carpeta"])
        if respuesta in {"si", "si por favor", "con plantilla", "usa la plantilla"}:
            contenido = pendiente["contenido"]
        elif respuesta in {"no", "no gracias", "sin plantilla", "vacio"}:
            contenido = ""
        else:
            return f"Di sí para usar tu plantilla en {nombre}, no para crearlo vacío o cancelar para salir."
        self.archivo_pendiente = None
        ruta = crear_archivo(nombre, carpeta=pendiente.get("carpeta"), contenido=contenido)
        return self.abrir_archivo_creado(ruta)

    def procesar(self, texto):
        limpio = normalizar(texto)
        self.ultimo_analisis = {}
        if not limpio:
            if self.archivo_pendiente and self.archivo_pendiente.get("falta_carpeta"):
                return self.preguntar_carpeta()
            return "No escuché una orden. Intenta de nuevo o escríbela."
        if self.archivo_pendiente:
            return self.responder_archivo(texto)
        if limpio in {"cancelar", "cancela", "cancelar envio", "cancelar respuesta"}:
            self.pendiente = None
            self.esperando_dictado = False
            self.carpeta_pendiente = None
            return "Operación cancelada."
        if self.esperando_nombre_carpeta:
            nueva_orden = interpretar(texto)
            if nueva_orden["intencion"] in {"crear_archivo", "crear_carpeta", "crear_carpetas"}:
                self.carpeta_pendiente = None
                return self.procesar_orden(nueva_orden, texto)
            return self.iniciar_carpeta(nombre_carpeta(texto), self.carpeta_pendiente["archivo"])
        if limpio in {"confirmar envio", "confirmo el envio", "enviar respuesta"}:
            if not self.pendiente:
                return "No hay una respuesta pendiente de envío."
            respuesta = self.pendiente
            self.pendiente = None
            try:
                self.gmail.enviar(respuesta)
            except Exception:
                return (
                    "No pude confirmar el resultado del envío. Revisa Enviados en Gmail antes de "
                    "preparar otra respuesta: el servidor podría haber recibido el mensaje. "
                    "No lo volveré a enviar automáticamente."
                )
            return "Respuesta enviada correctamente."
        if self.pendiente:
            return "Hay una respuesta pendiente. Di confirmar envío o cancelar antes de continuar."
        if self.esperando_dictado:
            return self.preparar(texto)

        return self.procesar_orden(interpretar(texto), texto)

    def procesar_orden(self, orden, texto, carpeta=None):
        intencion = orden["intencion"]
        if intencion == "ayuda":
            return AYUDA
        if intencion == "crear_carpeta":
            self.ultimo_analisis = {"modelo": "Comandos directos", "intencion": intencion}
            return self.iniciar_carpeta(orden["nombre"], orden.get("archivo"))
        if intencion == "crear_carpetas":
            self.ultimo_analisis = {"modelo": "Comandos directos", "intencion": intencion}
            return self.crear_varias_carpetas(orden["nombres"])
        if orden.get("falta_lenguaje"):
            return self.iniciar_archivo(orden, carpeta)
        if self.clasificador is not None:
            prediccion, confianza = self.clasificador.predecir(orden.get("texto_modelo", texto))
            self.ultimo_analisis = {"modelo": self.clasificador.tipo, "intencion": prediccion, "confianza": round(confianza, 3)}
            if confianza < 0.60 or prediccion != intencion:
                return ORDEN_NO_RECONOCIDA
        else:
            self.ultimo_analisis = {"modelo": "Comandos directos", "intencion": intencion}

        if intencion == "consultar_correos":
            self.correos = self.gmail.listar(orden["cantidad"], orden["no_leidos"])
            self.seleccionado = None
            if not self.correos:
                return "No encontré correos con ese filtro."
            lista = [f"{i}. De {c['remitente']}. Asunto: {c['asunto']}." for i, c in enumerate(self.correos, 1)]
            return "Estos son tus correos más recientes:\n" + "\n".join(lista)
        if intencion == "leer_correo":
            correo = self.seleccionar_correo(orden["numero"])
            texto_leido = correo["cuerpo"][:6000]
            aviso = "\nEl correo es largo; puedes ver el contenido completo en la pestaña Correos." if len(correo["cuerpo"]) > 6000 else ""
            return f"De {correo['remitente']}. Asunto: {correo['asunto']}.\n{texto_leido}{aviso}"
        if intencion == "responder_correo":
            self.seleccionar_correo(orden["numero"])
            if orden["texto"]:
                return self.preparar(orden["texto"])
            self.esperando_dictado = True
            return "Dicta o escribe el texto de tu respuesta. Puedes decir cancelar."
        if intencion == "abrir_aplicacion":
            abrir_aplicacion(orden["nombre"], self.catalogo)
            if orden["nombre"] in {"sublime", "sublime text", "sublain text", "bloc de notas", "notepad", "visual studio code"}:
                self.editor = orden["nombre"]
            return f"Solicité abrir {orden['nombre']}."
        if intencion == "crear_archivo":
            return self.iniciar_archivo(orden, carpeta)
        return ORDEN_NO_RECONOCIDA
