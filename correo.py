"""Acceso a Gmail: autorización, consulta, lectura y respuesta en el mismo hilo."""

import base64
from email import policy
from email.parser import BytesParser
from email.message import EmailMessage
from email.utils import parseaddr
from html.parser import HTMLParser

from configuracion import CARPETA_CREDENCIALES

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]


class TextoHTML(HTMLParser):
    """Recupera texto de correos HTML sin mostrar HTML ni cargar recursos externos."""

    def __init__(self):
        super().__init__()
        self.partes = []
        self.ignorar = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.ignorar += 1
        if tag in {"br", "p", "div", "li", "tr"}:
            self.partes.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.ignorar = max(0, self.ignorar - 1)

    def handle_data(self, data):
        if not self.ignorar:
            self.partes.append(data)


def decodificar_mensaje(recurso):
    datos = base64.urlsafe_b64decode(recurso["raw"] + "===")
    mensaje = BytesParser(policy=policy.default).parsebytes(datos)
    parte = mensaje.get_body(preferencelist=("plain", "html"))
    cuerpo = "(Este correo no contiene un cuerpo de texto legible.)"
    if parte:
        try:
            cuerpo = parte.get_content()
        except (LookupError, UnicodeError):
            cuerpo = parte.get_payload(decode=True).decode("utf-8", errors="replace")
        if parte.get_content_type() == "text/html":
            parser = TextoHTML()
            parser.feed(cuerpo)
            cuerpo = "".join(parser.partes).strip()
    return {
        "id": recurso["id"], "hilo": recurso["threadId"],
        "remitente": str(mensaje.get("From", "")),
        "responder_a": str(mensaje.get("Reply-To", mensaje.get("From", ""))),
        "asunto": str(mensaje.get("Subject", "")),
        "fecha": str(mensaje.get("Date", "")),
        "message_id": str(mensaje.get("Message-ID", "")),
        "referencias": str(mensaje.get("References", "")),
        "cuerpo": cuerpo,
    }


def preparar_respuesta(correo, texto, remitente):
    """Construye el mensaje, pero NO lo envía."""
    destinatario = parseaddr(correo["responder_a"])[1]
    if not texto.strip() or "@" not in destinatario:
        raise ValueError("La respuesta necesita texto y un destinatario válido.")
    mensaje = EmailMessage()
    mensaje["From"] = remitente
    mensaje["To"] = destinatario
    asunto = correo["asunto"]
    mensaje["Subject"] = asunto if asunto.lower().startswith("re:") else "Re: " + asunto
    if correo["message_id"]:
        mensaje["In-Reply-To"] = correo["message_id"]
        mensaje["References"] = (correo["referencias"] + " " + correo["message_id"]).strip()
    mensaje.set_content(texto.strip())
    return {
        "destinatario": destinatario,
        "asunto": str(mensaje["Subject"]),
        "texto": texto.strip(),
        "recurso": {
            "threadId": correo["hilo"],
            "raw": base64.urlsafe_b64encode(mensaje.as_bytes()).decode("ascii"),
        },
    }


class Gmail:
    def __init__(self):
        self.servicio = None
        self.cuenta = ""

    def conectar(self):
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build

        CARPETA_CREDENCIALES.mkdir(exist_ok=True)
        token = CARPETA_CREDENCIALES / "token.json"
        archivo = CARPETA_CREDENCIALES / "credentials.json"
        credenciales = Credentials.from_authorized_user_file(str(token)) if token.exists() else None
        if credenciales and not credenciales.has_scopes(SCOPES):
            credenciales = None
        if credenciales and credenciales.expired and credenciales.refresh_token:
            try:
                credenciales.refresh(Request())
            except Exception:
                credenciales = None
        if not credenciales or not credenciales.valid:
            if not archivo.exists():
                raise FileNotFoundError(
                    "Falta .credentials/credentials.json. Descarga las credenciales OAuth de tipo "
                    "Aplicación de escritorio desde Google Cloud. Los pasos están en README.md."
                )
            flujo = InstalledAppFlow.from_client_secrets_file(str(archivo), SCOPES)
            credenciales = flujo.run_local_server(port=0, timeout_seconds=120, access_type="offline", prompt="consent")
        servicio = build("gmail", "v1", credentials=credenciales, cache_discovery=False)
        cuenta = servicio.users().getProfile(userId="me").execute()["emailAddress"]
        token.write_text(credenciales.to_json(), encoding="utf-8")
        self.servicio, self.cuenta = servicio, cuenta

    def verificar_conexion(self):
        if self.servicio is None:
            raise ValueError("Primero pulsa Conectar Gmail en la barra lateral.")

    def listar(self, cantidad=5, no_leidos=False):
        self.verificar_conexion()
        mensajes = self.servicio.users().messages()
        consulta = "in:inbox" + (" is:unread" if no_leidos else "")
        respuesta = mensajes.list(userId="me", q=consulta, maxResults=cantidad).execute()
        correos = []
        for elemento in respuesta.get("messages", []):
            dato = mensajes.get(userId="me", id=elemento["id"], format="metadata", metadataHeaders=["From", "Subject", "Date"]).execute()
            cabeceras = {h["name"].lower(): h["value"] for h in dato.get("payload", {}).get("headers", [])}
            correos.append({
                "id": dato["id"], "remitente": cabeceras.get("from", ""),
                "asunto": cabeceras.get("subject", "(Sin asunto)"),
                "fecha": cabeceras.get("date", ""), "orden": int(dato.get("internalDate", 0)),
            })
        return sorted(correos, key=lambda c: c["orden"], reverse=True)

    def leer(self, identificador):
        self.verificar_conexion()
        recurso = self.servicio.users().messages().get(userId="me", id=identificador, format="raw").execute()
        return decodificar_mensaje(recurso)

    def enviar(self, respuesta):
        self.verificar_conexion()
        # No reintentar automáticamente: un fallo de red puede ocurrir después del envío.
        return self.servicio.users().messages().send(userId="me", body=respuesta["recurso"]).execute(num_retries=0)
