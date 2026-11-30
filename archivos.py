"""Crea archivos nuevos dentro de una carpeta. Nunca sobrescribe uno existente."""

from pathlib import Path
import re

from configuracion import CARPETA_ARCHIVOS


def crear_archivo(nombre, plantilla=False, carpeta=CARPETA_ARCHIVOS):
    nombre = nombre.strip()
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,63}\.(cpp|java|py|txt|md)", nombre, re.I):
        raise ValueError("Usa un nombre sin espacios ni rutas, como template.cpp, MiClase.java o notas.txt.")
    ruta = Path(carpeta).resolve() / nombre
    base = ruta.stem
    if base.upper() in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(10)), *(f"LPT{i}" for i in range(10))}:
        raise ValueError("Ese nombre está reservado por Windows.")
    if ruta.suffix.lower() == ".java" and "-" in base:
        raise ValueError("El nombre de una clase Java no puede contener guiones.")
    contenido = ""
    if plantilla:
        contenido = {
            ".cpp": '#include <iostream>\n\nint main() {\n    std::cout << "Hola, mundo!" << std::endl;\n    return 0;\n}\n',
            ".java": f'public class {base} {{\n    public static void main(String[] args) {{\n        System.out.println("Hola, mundo!");\n    }}\n}}\n',
            ".py": 'def main():\n    print("Hola, mundo!")\n\n\nif __name__ == "__main__":\n    main()\n',
        }.get(ruta.suffix.lower(), "")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    try:
        with ruta.open("x", encoding="utf-8") as archivo:
            archivo.write(contenido)
    except FileExistsError:
        raise ValueError(f"El archivo {nombre} ya existe. Elige otro nombre.") from None
    return ruta
