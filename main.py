import argparse
import sys
from sounddevice import PortAudioError

from audio import Grabadora, capturar_audio, listar_microfonos
from preprocesamiento import analizar_audio, preparar_audio_para_reconocimiento
from reconocimiento import cargar_modelo, reconocer_voz


def mostrar_analisis(audio):

    info = analizar_audio(audio)
    print(f"Muestras: {info['numero_muestras']}")
    print(f"Forma: {info['forma']}")
    print(f"Tipo: {info['tipo_dato']}")
    print(f"Frecuencia: {info['frecuencia']} Hz")
    print(f"Duración: {info['duracion']:.2f} segundos")
    print(f"Amplitud máxima: {info['amplitud_maxima']:.6f}")
    print(f"RMS: {info['rms']:.6f}")


def main():
    parser = argparse.ArgumentParser(description="Captura y reconoce voz en español.")
    opciones = parser.add_mutually_exclusive_group(required=True)
    opciones.add_argument("--microfonos", action="store_true", help="Muestra los micrófonos disponibles.")
    opciones.add_argument("--capturar", action="store_true", help="Graba audio.")
    opciones.add_argument("--analizar", action="store_true", help="Muestra el análisis del audio.")
    opciones.add_argument("--preprocesar", action="store_true", help="Filtra y normaliza el audio antes de convertirlo a PCM int16.")
    opciones.add_argument("--reconocer", action="store_true", help="Transcribe con Vosk.")
    parser.add_argument("--duracion", type=float, help="Fija los segundos para una prueba. Por defecto, pulsa Intro para encender y apagar.")
    parser.add_argument("--dispositivo", type=int, help="Índice del micrófono que se utilizará.")
    argumentos = parser.parse_args()

    if argumentos.duracion is not None and argumentos.duracion <= 0:
        parser.error("La duración debe ser mayor que cero.")

    try:
        if argumentos.microfonos:
            microfonos = listar_microfonos()
            if not microfonos:
                print("No se encontraron micrófonos disponibles.")
            for microfono in microfonos:
                print(f"[{microfono['indice']}] {microfono['nombre']}")
            return 0

        modelo = None
        if argumentos.reconocer:
            print("Cargando modelo de reconocimiento...")
            modelo = cargar_modelo()
            print("Modelo cargado.\n")

        if argumentos.duracion is None:
            grabadora = Grabadora()
            input("Pulsa Intro para encender el micrófono. ")
            try:
                grabadora.iniciar(argumentos.dispositivo)
                input("Grabando. Pulsa Intro para apagar el micrófono. ")
                audio = grabadora.detener()
            finally:
                grabadora.detener(descartar=True)
        else:
            print("Iniciando grabación...")
            audio = capturar_audio(argumentos.duracion, dispositivo=argumentos.dispositivo)
        print("Grabación finalizada.\n")

        if argumentos.capturar:
            info = analizar_audio(audio)
            print(f"Muestras: {info['numero_muestras']}")
            print(f"Duración: {info['duracion']:.2f} segundos")
            print(f"Formato: {info['tipo_dato']}")
        elif argumentos.analizar:
            mostrar_analisis(audio)
        elif argumentos.preprocesar:
            audio_pcm = preparar_audio_para_reconocimiento(audio)
            print(f"Formato original: {audio.dtype}")
            print(f"Formato PCM: {audio_pcm.dtype}")
            print(f"Bytes para Vosk: {len(audio_pcm.tobytes())}")
        else:
            print("Procesando audio...\n")
            audio_pcm = preparar_audio_para_reconocimiento(audio)
            texto = reconocer_voz(audio_pcm, modelo)
            if texto:
                print("Texto reconocido:")
                print(texto)
            else:
                print("No se obtuvo una transcripción.")
    except (EOFError, KeyboardInterrupt):
        print("\nGrabación cancelada.", file=sys.stderr)
        return 1
    except (RuntimeError, ValueError, OSError, PortAudioError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
