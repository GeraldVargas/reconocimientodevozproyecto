from threading import Lock

import numpy as np


class Grabadora:
    def __init__(self):
        self._lock = Lock()
        self._flujo = None
        self._bloques = []
        self._perdio_audio = False

    @property
    def grabando(self):
        with self._lock:
            return self._flujo is not None

    def _recibir(self, datos, frames, tiempo, estado):
        if estado.input_overflow:
            self._perdio_audio = True
        # PortAudio reutiliza este búfer en la siguiente llamada.
        self._bloques.append(datos.copy())

    def iniciar(self, dispositivo=None):
        import sounddevice as sd

        with self._lock:
            if self._flujo is not None:
                return
            self._bloques = []
            self._perdio_audio = False
            flujo = sd.InputStream(samplerate=16000, channels=1, dtype="float32",
                                   device=dispositivo, callback=self._recibir)
            try:
                flujo.start()
            except Exception:
                flujo.close()
                raise
            self._flujo = flujo

    def detener(self, *, descartar=False):
        with self._lock:
            flujo = self._flujo
            if flujo is None:
                return None
            try:
                if not descartar:
                    flujo.stop(ignore_errors=False)
            finally:
                try:
                    flujo.close()
                finally:
                    self._flujo = None
                    bloques, self._bloques = self._bloques, []
            if descartar:
                return None
            if self._perdio_audio:
                raise ValueError("Se perdió parte de la grabación. Vuelve a grabar la orden.")
        if not bloques:
            raise ValueError("La grabación está vacía. Enciende el micrófono y habla antes de apagarlo.")
        return np.concatenate(bloques)


def listar_microfonos():
    import sounddevice as sd

    return [
        {"indice": i, "nombre": dispositivo["name"]}
        for i, dispositivo in enumerate(sd.query_devices())
        if dispositivo["max_input_channels"] > 0
    ]

def capturar_audio(duracion=5, frecuencia=16000, dispositivo=None):
    import sounddevice as sd

    if not 0 < duracion <= 60:
        raise ValueError("La grabación debe durar entre 1 y 60 segundos.")
    sd.check_input_settings(device=dispositivo, channels=1,
                            dtype="float32", samplerate=frecuencia)
    audio = sd.rec(int(duracion * frecuencia), samplerate=frecuencia,
                   channels=1, dtype="float32", device=dispositivo)
    sd.wait()
    return audio
