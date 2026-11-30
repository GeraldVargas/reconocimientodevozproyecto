"""Rutas compartidas. Todo se guarda junto al proyecto, no en una ruta fija."""

from pathlib import Path

BASE = Path(__file__).resolve().parent
CARPETA_ARCHIVOS = BASE / "archivos_creados"
CARPETA_MODELOS = BASE / "models" / "intenciones"
CARPETA_CREDENCIALES = BASE / ".credentials"
CATALOGO_LOCAL = BASE / "aplicaciones_locales.json"
