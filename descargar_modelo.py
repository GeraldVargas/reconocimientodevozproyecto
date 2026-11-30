"""Descarga una vez el modelo oficial en español de Vosk (aproximadamente 39 MB)."""

from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
import shutil

from configuracion import BASE


def descargar():
    carpeta = BASE / "models"
    destino = carpeta / "vosk-model-small-es-0.42"
    if (destino / "am/final.mdl").exists() and (destino / "conf/model.conf").exists():
        print("El modelo de Vosk ya está disponible.")
        return
    carpeta.mkdir(exist_ok=True)
    comprimido = carpeta / "vosk-model-small-es-0.42.zip"
    print("Descargando el modelo oficial de Vosk en español...", flush=True)
    with urlopen("https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip", timeout=60) as respuesta:
        with comprimido.open("wb") as archivo:
            shutil.copyfileobj(respuesta, archivo)
    with ZipFile(comprimido) as modelo:
        for elemento in modelo.infolist():
            ruta = (carpeta / elemento.filename).resolve()
            if not ruta.is_relative_to(destino.resolve()):
                raise ValueError("El archivo descargado contiene una ruta inesperada.")
        modelo.extractall(carpeta)
    print(f"Modelo disponible en {destino}")


if __name__ == "__main__":
    descargar()
