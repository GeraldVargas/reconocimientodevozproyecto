import json
from pathlib import Path, PureWindowsPath
import re
from tempfile import NamedTemporaryFile
from threading import Lock
import unicodedata

from configuracion import BASE, CARPETA_ARCHIVOS, CARPETA_PLANTILLAS, PREFERENCIA_CARPETA, REGISTRO_CARPETAS

EXTENSIONES_PLANTILLA = (".cpp", ".java", ".py", ".c")
NOMBRES_RESERVADOS = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(10)), *(f"LPT{i}" for i in range(10))}
_registro_lock = Lock()


def _ruta_plantilla(extension):
    if extension not in EXTENSIONES_PLANTILLA:
        raise ValueError("Elige una plantilla de C++, C, Java o Python.")
    return CARPETA_PLANTILLAS / f"{extension[1:]}.txt"


def leer_plantilla(extension):
    ruta = _ruta_plantilla(extension)
    try:
        contenido = ruta.read_bytes().decode("utf-8")
    except FileNotFoundError:
        return ""
    return contenido if contenido.strip() else ""


def guardar_plantilla(extension, contenido):
    destino = _ruta_plantilla(extension)
    if not contenido.strip():
        destino.unlink(missing_ok=True)
        return
    _guardar_texto(destino, contenido)


def _guardar_texto(destino, contenido):
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = NamedTemporaryFile(dir=destino.parent, delete=False)
    try:
        with temporal:
            temporal.write(contenido.encode("utf-8"))
        Path(temporal.name).replace(destino)
    finally:
        Path(temporal.name).unlink(missing_ok=True)


def carpeta_de_archivos():
    try:
        ruta = PREFERENCIA_CARPETA.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return CARPETA_ARCHIVOS
    return Path(ruta) if ruta else CARPETA_ARCHIVOS


def guardar_carpeta_archivos(texto):
    texto = texto.strip().strip('"').strip()
    if not texto:
        PREFERENCIA_CARPETA.unlink(missing_ok=True)
        return CARPETA_ARCHIVOS
    ruta = Path(texto).expanduser()
    if ruta.anchor and not ruta.is_absolute():
        raise ValueError("Incluye la ruta completa de la carpeta, con la unidad de disco.")
    destino = (BASE / ruta).resolve()
    if destino.exists() and not destino.is_dir():
        raise ValueError("La ruta corresponde a un archivo. Elige una carpeta.")
    destino.mkdir(parents=True, exist_ok=True)
    _guardar_texto(PREFERENCIA_CARPETA, str(destino))
    return destino


def carpetas_creadas():
    try:
        guardadas = json.loads(REGISTRO_CARPETAS.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    return [Path(ruta) for ruta in guardadas if Path(ruta).is_dir()]


def validar_nombre_carpeta(nombre):
    nombre = nombre.strip()
    if not re.fullmatch(r"[\w-]+(?: [\w-]+)*", nombre) or len(nombre) > 100:
        raise ValueError("Di un nombre de carpeta como Mis proyectos. Puedes usar letras, números, espacios y guiones.")
    if nombre.upper() in NOMBRES_RESERVADOS:
        raise ValueError("Ese nombre está reservado por Windows.")
    return nombre


def crear_carpeta(nombre, *, reutilizar=False, base=None):
    nombre = validar_nombre_carpeta(nombre)
    ruta = (carpeta_de_archivos() if base is None else base).resolve() / nombre
    with _registro_lock:
        guardadas = carpetas_creadas()
        nueva = True
        try:
            ruta.mkdir(parents=True)
        except FileExistsError:
            if not reutilizar or not ruta.is_dir() or ruta.resolve() != ruta:
                raise ValueError(f"Ya existe una carpeta o un archivo llamado {nombre} en {ruta.parent}.") from None
            nueva = False
            if ruta in guardadas:
                return ruta
        try:
            _guardar_texto(REGISTRO_CARPETAS, json.dumps([str(p) for p in [*guardadas, ruta]], ensure_ascii=False))
        except OSError:
            # Solo revierte la carpeta recién creada y solo mientras siga vacía.
            if nueva:
                try:
                    ruta.rmdir()
                except OSError:
                    pass
            raise
    return ruta


def localizar_carpeta(nombre, base):
    texto = nombre.strip().strip('"')
    ruta = Path(texto).expanduser()
    if ruta.is_absolute():
        return ruta.resolve() if ruta.is_dir() else None
    # Las rutas relativas pertenecen al destino configurado y deben existir.
    partes = PureWindowsPath(texto)
    if not texto or texto == "." or partes.anchor or ".." in partes.parts:
        return None
    candidata = base / ruta
    if not candidata.is_dir():
        return None
    destino = candidata.resolve()
    return destino if destino.is_relative_to(base.resolve()) else None


def ruta_archivo_nuevo(nombre, carpeta=None):
    nombre = unicodedata.normalize("NFC", nombre.strip())
    if not re.fullmatch(r"[^\W\d][\w-]{0,63}\.(cpp|c|java|py|txt|md)", nombre, re.I):
        raise ValueError("Usa un nombre sin espacios ni rutas, como template.cpp, MiClase.java o notas.txt.")
    directorio = carpeta_de_archivos() if carpeta is None else Path(carpeta)
    ruta = directorio.resolve() / nombre
    base = ruta.stem
    if base.upper() in NOMBRES_RESERVADOS:
        raise ValueError("Ese nombre está reservado por Windows.")
    if ruta.suffix.lower() == ".java" and "-" in base:
        raise ValueError("El nombre de una clase Java no puede contener guiones.")
    if ruta.exists():
        raise ValueError(f"El archivo {nombre} ya existe. Elige otro nombre.")
    return ruta


def crear_archivo(nombre, plantilla=False, carpeta=None, *, contenido=""):
    ruta = ruta_archivo_nuevo(nombre, carpeta)
    extension = ruta.suffix.lower()
    if plantilla and extension in EXTENSIONES_PLANTILLA:
        contenido = leer_plantilla(extension) or {
            ".c": '#include <stdio.h>\n\nint main(void) {\n    puts("Hola, mundo!");\n    return 0;\n}\n',
            ".cpp": '#include <iostream>\n\nint main() {\n    std::cout << "Hola, mundo!" << std::endl;\n    return 0;\n}\n',
            ".java": f'public class {ruta.stem} {{\n    public static void main(String[] args) {{\n        System.out.println("Hola, mundo!");\n    }}\n}}\n',
            ".py": 'def main():\n    print("Hola, mundo!")\n\n\nif __name__ == "__main__":\n    main()\n',
        }[extension]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    datos = contenido.encode("utf-8")
    try:
        archivo = ruta.open("xb")
    except FileExistsError:
        raise ValueError(f"El archivo {nombre} ya existe. Elige otro nombre.") from None
    try:
        with archivo:
            archivo.write(datos)
    except OSError:
        ruta.unlink(missing_ok=True)
        raise
    return ruta
