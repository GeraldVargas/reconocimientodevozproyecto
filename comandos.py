"""Extrae los datos de una orden. No abre programas ni envía mensajes."""

import re
import unicodedata


def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(texto.split()).strip(" ¿?¡!.,")


NUMEROS = {
    "cero": 0,
    "uno": 1, "un": 1, "primero": 1, "primer": 1,
    "dos": 2, "segundo": 2, "tres": 3, "tercero": 3,
    "cuatro": 4, "cuarto": 4, "cinco": 5, "quinto": 5,
    "seis": 6, "sexto": 6, "siete": 7, "septimo": 7,
    "ocho": 8, "octavo": 8, "nueve": 9, "noveno": 9,
    "diez": 10, "decimo": 10, "veinte": 20,
}


def extraer_numero(texto, defecto=None):
    for palabra in normalizar(texto).split():
        if palabra.isdigit():
            return int(palabra)
        if palabra in NUMEROS:
            return NUMEROS[palabra]
    return defecto


def nombre_archivo(texto):
    """Traduce el dictado del nombre, sin eliminar rutas que deban rechazarse."""
    texto = re.sub(r"\s+punto\s+", ".", texto.strip(), flags=re.I)
    for hablado, extension in {
        "ce pe pe": "cpp", "c plus plus": "cpp", "c mas mas": "cpp",
        "c++": "cpp", "yava": "java", "piton": "py", "python": "py",
        "texto": "txt", "te equis te": "txt",
    }.items():
        if normalizar(texto).endswith("." + hablado):
            texto = texto[:texto.rfind(".") + 1] + extension
            break
    return texto


def interpretar(texto):
    """Comandos explícitos para probar sin entrenar y validar los datos de la red."""
    original = texto.strip()
    limpio = normalizar(original)
    limpio = re.sub(r"^(por favor |puedes |podrias )+", "", limpio)
    original = re.sub(r"^(?:por favor |puedes |podrías )+", "", original, flags=re.I)
    if limpio in {"ayuda", "que puedes hacer", "muestra los comandos"}:
        return {"intencion": "ayuda"}

    if re.match(r"^(abre|abri|abrir|inicia|iniciar|ejecuta|ejecutar|lanza)\b", limpio):
        nombre = re.sub(r"^\S+\s*", "", limpio)
        nombre = re.sub(r"^(?:la |el )?(?:aplicacion |programa |editor )", "", nombre)
        nombre = re.sub(r"^(?:la |el )", "", nombre)
        nombre = re.sub(r"\s+por favor$", "", nombre)
        return {"intencion": "abrir_aplicacion", "nombre": nombre}

    if re.match(r"^(crea|crear|creame|genera|generar)\b", limpio):
        nombre = re.sub(r"^\S+\s*(?:(?:un|el)\s+)?(?:archivo\s+)?(?:llamado\s+)?", "", original, flags=re.I)
        plantilla = bool(re.search(r"\s+con plantilla\s*$", nombre, re.I))
        nombre = re.sub(r"\s+(con plantilla|vacio|vacío)\s*$", "", nombre, flags=re.I)
        return {"intencion": "crear_archivo", "nombre": nombre_archivo(nombre), "plantilla": plantilla}

    if re.match(r"^(responde|responder|contesta|contestar)\b", limpio):
        # El texto dictado conserva mayúsculas, acentos y puntuación.
        partes = re.split(r"\s+(?:diciendo|con el mensaje|que)\s+|:\s*", original, maxsplit=1, flags=re.I)
        return {
            "intencion": "responder_correo",
            "numero": extraer_numero(partes[0]),
            "texto": partes[1].strip() if len(partes) == 2 else "",
        }

    tiene_numero = any(p.isdigit() or (p in NUMEROS and p != "un") for p in limpio.split())
    if re.match(r"^(lee|leer|leeme|lectura)\b", limpio) and (tiene_numero or re.search(r"\b(correo|mensaje)\b", limpio)):
        return {"intencion": "leer_correo", "numero": extraer_numero(limpio, 1)}

    if re.match(r"^(muestra|muestrame|mostrar|consulta|consultar|lista|listar|revisa|revisar|dime|ver)\b", limpio) and re.search(r"\b(correos|mensajes|gmail|bandeja)\b", limpio):
        return {
            "intencion": "consultar_correos",
            "cantidad": max(1, min(extraer_numero(limpio, 5), 20)),
            "no_leidos": "no leidos" in limpio or "sin leer" in limpio,
        }
    return {"intencion": "desconocido"}
