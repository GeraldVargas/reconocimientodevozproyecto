from locale import windows_locale
import sys
from threading import Lock


_turno_de_voz = Lock()
_TEXTO_PLANO = 16  # SVSFIsNotXML. Sin la opción asíncrona, Speak espera al final.


def hablar(texto):
    with _turno_de_voz:
        if sys.platform == "win32":
            _hablar_en_windows(texto)
        else:
            _hablar_con_pyttsx3(texto)


def _hablar_en_windows(texto):
    import pythoncom
    from win32com.client import Dispatch

    pythoncom.CoInitialize()
    voz = opcion = None
    try:
        # Cada respuesta abre su propia voz para evitar colas de turnos anteriores.
        voz = Dispatch("SAPI.SpVoice")
        voz.Rate = 1
        for opcion in voz.GetVoices():
            lenguajes = opcion.GetAttribute("Language").split(";")
            if any(windows_locale.get(int(codigo, 16), "").startswith("es_") for codigo in lenguajes if codigo.strip()):
                voz.Voice = opcion
                break
        voz.Speak(texto, _TEXTO_PLANO)
    finally:
        del opcion, voz
        pythoncom.CoUninitialize()


def _hablar_con_pyttsx3(texto):
    import pyttsx3

    motor = pyttsx3.init()
    try:
        motor.setProperty("rate", 175)
        for voz in motor.getProperty("voices"):
            descripcion = (voz.name + " " + str(voz.languages) + " " + voz.id).lower()
            if any(idioma in descripcion for idioma in ("spanish", "español", "es-es", "es-mx", "es_")):
                motor.setProperty("voice", voz.id)
                break
        motor.say(texto)
        motor.runAndWait()
    finally:
        motor.stop()
