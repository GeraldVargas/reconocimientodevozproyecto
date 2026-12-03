import re
import unicodedata


def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(texto.split()).strip(" ¿?¡!.,")


CARDINALES = {
    "cero": 0, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
    "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "veinte": 20,
}
NUMEROS = {
    **CARDINALES, "un": 1, "primero": 1, "primer": 1,
    "segundo": 2, "tercero": 3, "cuarto": 4, "quinto": 5,
    "sexto": 6, "septimo": 7, "octavo": 8, "noveno": 9, "decimo": 10,
}


def extraer_numero(texto, defecto=None):
    for palabra in normalizar(texto).split():
        if palabra.isdigit():
            return int(palabra)
        if palabra in NUMEROS:
            return NUMEROS[palabra]
    return defecto


LENGUAJES = {
    "c": ".c", "c++": ".cpp", "cpp": ".cpp", "c mas mas": ".cpp",
    "c plus plus": ".cpp", "c pe pe": ".cpp", "c pepe": ".cpp", "mas mas": ".cpp", "plus plus": ".cpp",
    "ser mas mas": ".cpp",
    "java": ".java", "yava": ".java", "jaba": ".java", "yaba": ".java",
    "python": ".py", "piton": ".py", "paiton": ".py", "payton": ".py", "py": ".py",
}
MARCA_NOMBRE = r"(?:llamad[oa]|que se llam[ea]|con (?:el )?nombre(?: de)?)"
INTRO_NOMBRE = re.compile(rf"^{MARCA_NOMBRE}(?:\s+|$)", re.I)
INTRO_ARCHIVO = re.compile(r"^(?:(?:un|el)\s+)?archivo(?:\s+|$)", re.I)
VERBOS_CREACION = r"(?:crea|crear|crear[aá]|cr[eé]ame|cree|creé|genera|generar|haz)"
PEDIDO_ARCHIVO = rf"{VERBOS_CREACION}\s+(?:(?:un|el)\s+)?archivo\b"
VERBO_CREAR = re.compile(r"^(?:crea|crear|creara|creame|genera|generar|(?:cree|haz)(?=\s+(?:(?:un|el)\s+)?archivo\b))\b")
INTRO_CREAR_CARPETA = re.compile(
    rf"^{VERBOS_CREACION}\s+"
    r"(?:(?:una|la|otra)\s+)?(?:nueva\s+)?carpeta(?:\s+|$)", re.I,
)
INTRO_CREAR_CARPETAS = re.compile(
    rf"^{VERBOS_CREACION}\s+(?:(?:las|unas|otras|varias)\s+)?(?:nuevas\s+)?carpetas(?:\s+|$)", re.I,
)
INTRO_NOMBRES = re.compile(r"^(?:llamadas|con los nombres(?: de)?)(?:\s+|$)", re.I)
# Las comas y la «y» separan nombres fuera de comillas.
SEPARADOR_CARPETAS = re.compile(r'(?:,(?:\s*y(?=\s|$))?|(?<!\S)y(?!\S))(?=(?:[^"]*"[^"]*")*[^"]*$)', re.I)
CARPETA_DESTINO = r"(?:(?:la|mi|una)\s+)?carpeta(?:\s+de(?=\s|$))?"
INTRO_CARPETA = re.compile(rf"^{CARPETA_DESTINO}(?:\s+|$)", re.I)
INDICACION_GUARDAR = r"(?:(?:y\s+)?gu[aá]rdal[oa]\s+)?"
DESTINO_ARCHIVO = re.compile(
    rf"\s+{INDICACION_GUARDAR}"
    rf"(?:en\s+{CARPETA_DESTINO}|dentro\s+de(?:\s+{CARPETA_DESTINO})?)(?:\s+|$)", re.I,
)
DESTINO_ANTES = re.compile(
    rf'^(?:en|dentro\s+de)\s+{CARPETA_DESTINO}\s+(?P<carpeta>"[^"]+"|[^"]+?)'
    rf'[,\s]+(?P<pedido>{PEDIDO_ARCHIVO}.*)$', re.I,
)
ARCHIVO_EN_CARPETA_NUEVA = re.compile(
    rf"(?:\s*,\s*|\s+|^)y\s+(?:luego\s+)?"
    rf"(?:(?:adentro|dentro)(?:\s+de\s+ella)?(?:,?\s+|$)|(?={PEDIDO_ARCHIVO}))", re.I,
)
OPCION_PLANTILLA = re.compile(r"\s+(?:(con|sin) (?:mi |la |el )?(?:plantilla|template)|vac[ií]o)\s*$", re.I)


def sin_comillas(texto):
    texto = texto.strip()
    if len(texto) >= 2 and texto[0] == texto[-1] == '"':
        return texto[1:-1].strip()
    return texto


def nombre_con_numero_final(nombre):
    base, espacio, ultimo = nombre.rpartition(" ")
    numero = CARDINALES.get(normalizar(ultimo))
    return f"{base} {numero}" if espacio and numero is not None else nombre


def nombres_carpetas(descripcion):
    nombres = []
    for parte in SEPARADOR_CARPETAS.split(INTRO_NOMBRES.sub("", descripcion)):
        parte = parte.strip()
        nombre = sin_comillas(parte)
        nombres.append(nombre_con_numero_final(nombre) if nombre == parte else nombre)
    return nombres


def nombre_carpeta(texto):
    texto = re.sub(rf"^{INDICACION_GUARDAR}(?:en|dentro\s+de)(?:\s+|$)", "", texto.strip(), flags=re.I)
    texto = INTRO_CARPETA.sub("", texto)
    return sin_comillas(INTRO_NOMBRE.sub("", texto))


def extension_lenguaje(texto):
    lenguaje = re.sub(r"^(?:(?:de|en) )?(?:lenguaje )?", "", normalizar(texto))
    lenguaje = re.sub(r"^(?:ce|se)(?=[ +]|$)", "c", lenguaje)
    lenguaje = re.sub(r"\s*\+\s*\+", "++", lenguaje)
    return LENGUAJES.get(lenguaje)


def nombre_archivo(texto):
    texto = re.sub(r"\s+puntos?\s+", ".", texto.strip(), flags=re.I)
    base, punto, sufijo = texto.rpartition(".")
    if punto:
        extension = extension_lenguaje(sufijo)
        if extension is None and normalizar(sufijo) in {"texto", "te equis te"}:
            extension = ".txt"
        if extension and "." + sufijo.lower() != extension:
            return base + extension
    return texto


def nombre_con_extension(texto, extension):
    nombre = nombre_archivo(INTRO_NOMBRE.sub("", texto.strip()))
    if not nombre or nombre.lower().endswith(extension):
        return nombre
    if "." in nombre:
        raise ValueError(f"Para este lenguaje usa un nombre sin extensión o que termine en {extension}.")
    return nombre + extension


def archivo_por_lenguaje(descripcion, con_encabezado=False):
    descripcion = re.sub(r"^de(?:java|jaba)(?=\s|$)", "de java", descripcion, flags=re.I)
    inicio = re.match(r"^(?:de|en)(?:\s+|$)(?:lenguaje\s+)?", descripcion, re.I)
    if inicio or con_encabezado:
        resto = descripcion[inicio.end():] if inicio else descripcion
        palabras = resto.split()
        # Las formas más largas, como «ce más más», se prueban antes de «ce».
        for cantidad in range(min(3, len(palabras)), 0, -1):
            lenguaje = " ".join(palabras[:cantidad])
            extension = extension_lenguaje(lenguaje)
            if con_encabezado and inicio and normalizar(lenguaje) == "patton":
                extension = ".py"
            if extension:
                nombre = " ".join(palabras[cantidad:])
                # «De amado» es un dictado defectuoso de «llamado». Pide el nombre de nuevo.
                if re.match(r"^de amad[oa]\b", nombre, re.I):
                    nombre = ""
                return nombre, extension
        # Ante un lenguaje incierto, conserva el nombre dictado después de «llamado».
        marca = re.search(rf"(?<!\S){MARCA_NOMBRE}(?:\s+|$)(.*)$", resto, re.I)
        if inicio or marca:
            return (marca.group(1) if marca else ""), None
    final = re.fullmatch(r"(.+?)\s+(?:de|en)\s+(.+)", descripcion, re.I)
    if final:
        extension = extension_lenguaje(final.group(2))
        if extension:
            return final.group(1), extension
    return None


def orden_por_lenguaje(nombre, extension, plantilla):
    orden = {"intencion": "crear_archivo", "nombre": nombre, "extension": extension, "plantilla": plantilla}
    if extension is None:
        orden["falta_lenguaje"] = True
        return orden
    nombre = nombre_con_extension(nombre, extension)
    accion = f"crea el archivo {nombre[:-len(extension)]}" if nombre else "crea un archivo"
    orden["nombre"] = nombre
    orden["texto_modelo"] = f"{accion} punto {extension[1:]}" + (" con plantilla" if plantilla else "")
    return orden


def descripcion_archivo(texto, solo_archivo):
    descripcion = texto if solo_archivo else re.sub(r"^\S+\s*", "", texto)
    encabezado = INTRO_ARCHIVO.match(descripcion)
    if encabezado:
        descripcion = descripcion[encabezado.end():]
    else:
        descripcion = re.sub(r"^(?:un|el)\s+", "", descripcion, flags=re.I)
    lenguaje_al_inicio = bool(encabezado) and not INTRO_NOMBRE.match(descripcion)
    return INTRO_NOMBRE.sub("", descripcion), lenguaje_al_inicio


def separar_destino(texto, solo_archivo):
    destino = DESTINO_ARCHIVO.search(texto)
    if destino:
        return texto[:destino.start()], sin_comillas(texto[destino.end():])

    # «En Java» indica un lenguaje. Solo toma un destino sin la palabra «carpeta»
    # cuando el lenguaje o la extensión ya está explícito en la parte anterior.
    for destino in re.finditer(rf"\s+{INDICACION_GUARDAR}en\s+", texto, re.I):
        carpeta = texto[destino.end():]
        if extension_lenguaje(carpeta):
            continue
        pedido = texto[:destino.start()]
        descripcion, lenguaje_al_inicio = descripcion_archivo(pedido, solo_archivo)
        descripcion = OPCION_PLANTILLA.sub("", descripcion)
        por_lenguaje = archivo_por_lenguaje(descripcion, lenguaje_al_inicio)
        extension = nombre_archivo(descripcion).rpartition(".")[2].lower()
        if (por_lenguaje and por_lenguaje[1]) or extension in {"c", "cpp", "java", "py", "txt", "md"}:
            return pedido, sin_comillas(carpeta)
    return texto, None


def separar_plantilla(texto):
    opcion = OPCION_PLANTILLA.search(texto)
    if opcion is None:
        return texto, None
    return texto[:opcion.start()], (opcion.group(1) or "").lower() == "con"


def orden_crear_archivo(texto, solo_archivo):
    texto = texto.rstrip(".!?").rstrip()
    pedido, plantilla = separar_plantilla(texto)
    pedido, carpeta = separar_destino(pedido, solo_archivo)
    if plantilla is None and carpeta is not None:
        pedido, plantilla = separar_plantilla(pedido)
    descripcion, lenguaje_al_inicio = descripcion_archivo(pedido, solo_archivo)
    por_lenguaje = archivo_por_lenguaje(descripcion, lenguaje_al_inicio)
    if por_lenguaje is not None:
        nombre, extension = por_lenguaje
        return {**orden_por_lenguaje(nombre, extension, plantilla), "carpeta": carpeta}
    if solo_archivo and carpeta is None:
        return {"intencion": "desconocido"}
    nombre = nombre_archivo(descripcion)
    if nombre != descripcion:
        extension = extension_lenguaje(nombre.rpartition(".")[2])
        if extension:
            return {**orden_por_lenguaje(nombre, extension, plantilla), "carpeta": carpeta}
    if not nombre or re.fullmatch(r"[^\W\d][\w-]{0,63}", unicodedata.normalize("NFC", nombre)):
        return {**orden_por_lenguaje(nombre, None, plantilla), "carpeta": carpeta}
    texto_modelo = pedido + (" con plantilla" if plantilla else "")
    if solo_archivo:
        texto_modelo = "crea el archivo " + nombre + (" con plantilla" if plantilla else "")
    return {
        "intencion": "crear_archivo", "nombre": nombre, "carpeta": carpeta,
        "plantilla": plantilla, "texto_modelo": texto_modelo,
    }


def orden_crear_carpeta(descripcion):
    descripcion = re.sub(rf"^nueva(?:\s+(?={MARCA_NOMBRE}\b)|$)", "", descripcion, flags=re.I)
    nombre = INTRO_NOMBRE.sub("", descripcion)
    # Las comillas permiten que el nombre contenga palabras como «y adentro».
    literal = re.match(r'^"[^"]*"', nombre)
    enlace = ARCHIVO_EN_CARPETA_NUEVA.search(nombre, literal.end() if literal else 0)
    pedido = nombre[enlace.end():].strip() if enlace else ""
    if enlace:
        nombre = nombre[:enlace.start()]
    orden = {"intencion": "crear_carpeta", "nombre": sin_comillas(nombre)}
    if re.match(rf"^{PEDIDO_ARCHIVO}", pedido, re.I):
        orden["archivo"] = orden_crear_archivo(pedido, False)
    elif INTRO_ARCHIVO.match(pedido):
        orden["archivo"] = orden_crear_archivo(f"crea {pedido}", False)
    return orden


def interpretar(texto):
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

    frase_carpeta = original.strip("¡!¿?").rstrip().removesuffix(".").rstrip()
    crear_varias = INTRO_CREAR_CARPETAS.match(frase_carpeta)
    if crear_varias:
        return {"intencion": "crear_carpetas", "nombres": nombres_carpetas(frase_carpeta[crear_varias.end():])}
    crear_carpeta = INTRO_CREAR_CARPETA.match(frase_carpeta)
    if crear_carpeta:
        return orden_crear_carpeta(frase_carpeta[crear_carpeta.end():])

    delante = DESTINO_ANTES.match(frase_carpeta)
    if delante:
        carpeta = sin_comillas(delante["carpeta"])
        orden = orden_crear_archivo(delante["pedido"], False)
        if orden["carpeta"] is not None and normalizar(orden["carpeta"]) != normalizar(carpeta):
            carpeta = ""
        return {**orden, "carpeta": carpeta}

    solo_archivo = bool(INTRO_ARCHIVO.match(limpio))
    if solo_archivo or VERBO_CREAR.match(limpio):
        return orden_crear_archivo(original, solo_archivo)

    if re.match(r"^(responde|responder|contesta|contestar)\b", limpio):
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
