from pathlib import Path

BASE = Path(__file__).resolve().parent
CARPETA_ARCHIVOS = BASE / "archivos_creados"
PREFERENCIA_CARPETA = BASE / "carpeta_archivos_local.txt"
REGISTRO_CARPETAS = BASE / "carpetas_locales.json"
CARPETA_PLANTILLAS = BASE / "plantillas_locales"
CARPETA_MODELOS = BASE / "models" / "intenciones"
CARPETA_CREDENCIALES = BASE / ".credentials"
CATALOGO_LOCAL = BASE / "aplicaciones_locales.json"
