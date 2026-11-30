import json
from pathlib import Path
from vosk import Model, KaldiRecognizer

def cargar_modelo():
    ruta = Path(__file__).resolve().parent / "models" / "vosk-model-small-es-0.42"
    if not (ruta / "am" / "final.mdl").is_file():
        raise FileNotFoundError(
            "Falta el modelo de voz. Ejecuta: python descargar_modelo.py"
        )
    return Model(str(ruta))

def reconocer_voz(audio_pcm, modelo, frecuencia=16000):
    rec = KaldiRecognizer(modelo, frecuencia)
    textos = []
    datos = audio_pcm.astype("<i2", copy=False).tobytes()
    for inicio in range(0, len(datos), 4000):
        if rec.AcceptWaveform(datos[inicio:inicio + 4000]):
            textos.append(json.loads(rec.Result()).get("text", ""))
    textos.append(json.loads(rec.FinalResult()).get("text", ""))
    return " ".join(t for t in textos if t).strip()
    
