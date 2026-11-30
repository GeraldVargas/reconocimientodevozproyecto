"""Salida de voz local mediante las voces instaladas en Windows."""


def hablar(texto):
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
