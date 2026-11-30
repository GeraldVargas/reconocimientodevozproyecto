import sounddevice as sd

def listar_microfonos():
    return [
        {"indice": i, "nombre": dispositivo["name"]}
        for i, dispositivo in enumerate(sd.query_devices())
        if dispositivo["max_input_channels"] > 0
    ]

def capturar_audio(duracion=5, frecuencia=16000, dispositivo=None):
    if not 0 < duracion <= 60:
        raise ValueError("La grabación debe durar entre 1 y 60 segundos.")
    sd.check_input_settings(device=dispositivo, channels=1,
                            dtype="float32", samplerate=frecuencia)
    audio = sd.rec(int(duracion * frecuencia), samplerate=frecuencia,
                   channels=1, dtype="float32", device=dispositivo)
    sd.wait()
    return audio
