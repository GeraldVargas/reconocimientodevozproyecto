"""Coordina los módulos y recuerda el correo seleccionado y la respuesta pendiente."""

from aplicaciones import abrir_aplicacion, descubrir_aplicaciones
from archivos import crear_archivo
from comandos import interpretar, normalizar
from correo import Gmail, preparar_respuesta

AYUDA = (
    "Puedes decir: muéstrame mis últimos cinco correos; lee el primero; "
    "responde al primero diciendo mañana enviaré el documento; abre Sublime Text; "
    "crea el archivo template punto cpp con plantilla. "
    "Para enviar una respuesta di confirmar envío. Para descartarla di cancelar."
)


class Asistente:
    def __init__(self, gmail=None, catalogo=None):
        self.gmail = gmail if gmail is not None else Gmail()
        self.catalogo = catalogo if catalogo is not None else descubrir_aplicaciones()
        self.editor = "sublime text" if "sublime text" in self.catalogo else "bloc de notas"
        self.correos = []
        self.seleccionado = None
        self.pendiente = None
        self.esperando_dictado = False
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

    def procesar(self, texto):
        limpio = normalizar(texto)
        self.ultimo_analisis = {}
        if not limpio:
            return "No escuché una orden. Intenta de nuevo o escríbela."
        if limpio in {"cancelar", "cancela", "cancelar envio", "cancelar respuesta"}:
            self.pendiente = None
            self.esperando_dictado = False
            return "Operación cancelada."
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

        orden = interpretar(texto)
        intencion = orden["intencion"]
        if intencion == "ayuda":
            return AYUDA
        if self.clasificador is not None:
            prediccion, confianza = self.clasificador.predecir(texto)
            self.ultimo_analisis = {"modelo": self.clasificador.tipo, "intencion": prediccion, "confianza": round(confianza, 3)}
            if confianza < 0.60 or prediccion != intencion:
                return "No identifiqué la orden con suficiente seguridad. Repite usando un ejemplo de la guía."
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
            ruta = crear_archivo(orden["nombre"], orden["plantilla"])
            try:
                abrir_aplicacion(self.editor, self.catalogo, archivo=ruta)
            except (OSError, ValueError) as error:
                return f"Archivo creado en {ruta}. No pude abrir el editor: {error}"
            return f"Archivo creado en {ruta} y enviado a {self.editor}."
        return "No reconozco esa orden. " + AYUDA
