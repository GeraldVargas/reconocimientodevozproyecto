import numpy as np

def analizar_audio(audio, frecuencia=16000):
    datos = np.asarray(audio)
    if datos.size == 0:
        raise ValueError("La grabación está vacía.")
    return {
        "numero_muestras": datos.shape[0],
        "forma": datos.shape,
        "tipo_dato": str(datos.dtype),
        "frecuencia": frecuencia,
        "duracion": datos.shape[0] / frecuencia,
        "amplitud_maxima": float(np.max(np.abs(datos))),
        "rms": float(np.sqrt(np.mean(datos.astype(float) ** 2)))
    }


def preprocesar_audio(audio):
    muestras = np.asarray(audio).reshape(-1)
    muestras = np.clip(muestras, -1.0, 1.0)
    audio_pcm = (muestras * 32767).astype(np.int16)
    return audio_pcm
