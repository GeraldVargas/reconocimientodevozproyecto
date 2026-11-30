"""Catálogo de aplicaciones de Windows y apertura sin ejecutar comandos de shell."""

import json
import os
from pathlib import Path
import shutil
import subprocess

from comandos import normalizar
from configuracion import CATALOGO_LOCAL


def descubrir_aplicaciones():
    catalogo = {}
    # Los accesos del menú Inicio permiten encontrar muchos programas sin fijar rutas.
    for variable in ("PROGRAMDATA", "APPDATA"):
        if os.environ.get(variable):
            inicio = Path(os.environ[variable]) / "Microsoft/Windows/Start Menu/Programs"
            for ruta in sorted(inicio.rglob("*.lnk")):
                catalogo.setdefault(normalizar(ruta.stem), str(ruta))

    for nombre, ejecutable in {
        "bloc de notas": "notepad.exe", "calculadora": "calc.exe",
        "explorador": "explorer.exe", "paint": "mspaint.exe",
    }.items():
        ruta = shutil.which(ejecutable)
        if ruta:
            catalogo[nombre] = ruta

    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if not os.environ.get(variable):
            continue
        for carpeta in ("Sublime Text", "Sublime Text 3", "Programs/Sublime Text"):
            ruta = Path(os.environ[variable]) / carpeta / "sublime_text.exe"
            if ruta.is_file():
                catalogo["sublime text"] = str(ruta)

    for alias, nombre in {
        "sublime": "sublime text", "sublain text": "sublime text",
        "chrome": "google chrome", "word": "word", "excel": "excel",
        "visual studio code": "visual studio code", "notepad": "bloc de notas",
    }.items():
        if nombre in catalogo:
            catalogo[alias] = catalogo[nombre]

    if CATALOGO_LOCAL.exists():
        catalogo.update(json.loads(CATALOGO_LOCAL.read_text(encoding="utf-8")))
    return dict(sorted(catalogo.items()))


def registrar_aplicacion(nombre, ruta):
    nombre = normalizar(nombre)
    archivo = Path(ruta.strip().strip('"'))
    if not nombre or not archivo.is_file() or archivo.suffix.lower() not in {".exe", ".lnk"}:
        raise ValueError("Indica un nombre y la ruta de un archivo .exe o acceso directo .lnk existente.")
    catalogo = json.loads(CATALOGO_LOCAL.read_text(encoding="utf-8")) if CATALOGO_LOCAL.exists() else {}
    catalogo[nombre] = str(archivo.resolve())
    CATALOGO_LOCAL.write_text(json.dumps(catalogo, ensure_ascii=False, indent=2), encoding="utf-8")


def abrir_aplicacion(nombre, catalogo, archivo=None):
    nombre = normalizar(nombre)
    if nombre not in catalogo:
        raise ValueError(f"No encontré '{nombre}'. Regístrala en la pestaña Aplicaciones y archivos.")
    ruta = Path(catalogo[nombre])
    if not ruta.is_file() or ruta.suffix.lower() not in {".exe", ".lnk"}:
        raise ValueError("La ruta de esta aplicación ya no es válida. Actualiza su registro.")
    argumentos = [str(Path(archivo).resolve())] if archivo else []
    if ruta.suffix.lower() == ".lnk":
        os.startfile(str(ruta), arguments=subprocess.list2cmdline(argumentos))
    else:
        subprocess.Popen([str(ruta), *argumentos], shell=False)
