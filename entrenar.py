"""Entrena dos redes pequeñas con los mismos datos y evalúa frases separadas."""

import argparse
import json
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from configuracion import BASE, CARPETA_MODELOS
from modelo import INTENCIONES, RedIntenciones, convertir, palabras


def preparar_datos(grupos, vocabulario):
    entradas, longitudes, etiquetas = [], [], []
    for etiqueta, intencion in enumerate(INTENCIONES):
        for frase in grupos[intencion]:
            numeros, longitud = convertir(frase, vocabulario)
            entradas.append(numeros)
            longitudes.append(longitud)
            etiquetas.append(etiqueta)
    return TensorDataset(torch.tensor(entradas), torch.tensor(longitudes), torch.tensor(etiquetas))


def entrenar(epocas=70):
    torch.set_num_threads(2)
    datos = json.loads((BASE / "datos/comandos.json").read_text(encoding="utf-8"))
    vocabulario = {"<pad>": 0, "<unk>": 1}
    for frases in datos["entrenamiento"].values():
        for frase in frases:
            for palabra in palabras(frase):
                if palabra not in vocabulario:
                    vocabulario[palabra] = len(vocabulario)
    entrenamiento = preparar_datos(datos["entrenamiento"], vocabulario)
    prueba = preparar_datos(datos["prueba"], vocabulario)
    CARPETA_MODELOS.mkdir(parents=True, exist_ok=True)
    resultados = {}
    for tipo in ("rnn", "lstm"):
        torch.manual_seed(42)
        red = RedIntenciones(len(vocabulario), tipo)
        lotes = DataLoader(entrenamiento, batch_size=16, shuffle=True)
        optimizador = torch.optim.Adam(red.parameters(), lr=0.005)
        perdida = nn.CrossEntropyLoss()
        red.train()
        for epoca in range(epocas):
            for entradas, longitudes, etiquetas in lotes:
                optimizador.zero_grad()
                error = perdida(red(entradas, longitudes), etiquetas)
                error.backward()
                nn.utils.clip_grad_norm_(red.parameters(), 1.0)
                optimizador.step()
            if (epoca + 1) % 10 == 0:
                print(f"{tipo.upper()}: época {epoca + 1}/{epocas}", flush=True)
        red.eval()
        matriz = torch.zeros(len(INTENCIONES), len(INTENCIONES), dtype=torch.int64)
        with torch.no_grad():
            entradas, longitudes, etiquetas = prueba.tensors
            predicciones = red(entradas, longitudes).argmax(dim=1)
            for real, predicho in zip(etiquetas, predicciones):
                matriz[real, predicho] += 1
        exactitud = (predicciones == etiquetas).float().mean().item()
        resultados[tipo] = {
            "exactitud": round(exactitud, 4), "ejemplos_prueba": len(prueba),
            "ejemplos_entrenamiento": len(entrenamiento), "epocas": epocas,
            "intenciones": INTENCIONES, "matriz_confusion": matriz.tolist(),
        }
        torch.save({"pesos": red.state_dict(), "vocabulario": vocabulario}, CARPETA_MODELOS / f"{tipo}.pt")
        print(f"{tipo.upper()}: exactitud en {len(prueba)} frases de prueba = {exactitud:.1%}", flush=True)
    (CARPETA_MODELOS / "evaluacion.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    print("La evaluación usa frases escritas de ejemplo; no mide la precisión del micrófono ni de Vosk.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epocas", type=int, default=70)
    opciones = parser.parse_args()
    if opciones.epocas < 1:
        parser.error("El número de épocas debe ser positivo.")
    entrenar(opciones.epocas)
