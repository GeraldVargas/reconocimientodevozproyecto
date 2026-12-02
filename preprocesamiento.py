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


def preparar_audio_para_reconocimiento(audio, frecuencia=16000):
    muestras = np.asarray(audio, dtype=np.float32).reshape(-1)
    if not muestras.size:
        raise ValueError("La grabación está vacía. Enciende el micrófono y habla antes de apagarlo.")
    if not np.isfinite(muestras).all():
        raise ValueError("El micrófono entregó muestras inválidas. Vuelve a grabar la orden.")
    if frecuencia <= 0:
        raise ValueError("La frecuencia de muestreo debe ser mayor que cero.")

    # Reduce la componente continua y los graves sin cortar palabras ni pausas.
    muestras = np.clip(muestras, -1.0, 1.0)
    frecuencias = np.fft.rfftfreq(muestras.size, d=1 / frecuencia)
    relacion = (frecuencias / 75.0) ** 2
    respuesta_filtro = relacion / np.sqrt(1.0 + relacion ** 2)
    espectro = np.fft.rfft(muestras)
    espectro *= respuesta_filtro
    filtradas = np.fft.irfft(espectro, n=muestras.size)

    pico = float(np.max(np.abs(filtradas)))
    if pico < 1 / 32767:
        raise ValueError("La grabación no tiene sonido que se pueda transcribir. Revisa el micrófono seleccionado.")

    # Limita tanto la amplificación de una grabación baja como el pico de salida.
    ganancia = min(12.0, 0.8 / pico)
    return preprocesar_audio(filtradas * ganancia)
