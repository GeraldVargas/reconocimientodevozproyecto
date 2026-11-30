"""Punto de entrada para probar el módulo de reconocimiento de voz."""

import argparse
import sys

from audio import capturar_audio, listar_microfonos
from preprocesamiento import analizar_audio, preprocesar_audio
from reconocimiento import cargar_modelo, reconocer_voz


def mostrar_analisis(audio):
    """Muestra en terminal las características calculadas con NumPy."""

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
    opciones.add_argument("--preprocesar", action="store_true", help="Convierte audio a PCM int16.")
    opciones.add_argument("--reconocer", action="store_true", help="Transcribe con Vosk.")
    parser.add_argument("--duracion", type=float, default=5, help="Duración de la grabación en segundos.")
    parser.add_argument("--dispositivo", type=int, help="Índice del micrófono que se utilizará.")
    argumentos = parser.parse_args()

    if argumentos.duracion <= 0:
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
            audio_pcm = preprocesar_audio(audio)
            print(f"Formato original: {audio.dtype}")
            print(f"Formato PCM: {audio_pcm.dtype}")
            print(f"Bytes para Vosk: {len(audio_pcm.tobytes())}")
        else:
            print("Procesando audio...\n")
            audio_pcm = preprocesar_audio(audio)
            texto = reconocer_voz(audio_pcm, modelo)
            if texto:
                print("Texto reconocido:")
                print(texto)
            else:
                print("No se obtuvo una transcripción.")
    except (RuntimeError, ValueError, FileNotFoundError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
