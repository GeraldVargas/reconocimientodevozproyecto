"""La misma red permite comparar RNN y LSTM cambiando una capa."""

import re
import torch
from torch import nn
from torch.nn.utils.rnn import pack_padded_sequence

from comandos import normalizar
from configuracion import CARPETA_MODELOS

INTENCIONES = ["abrir_aplicacion", "crear_archivo", "consultar_correos", "leer_correo", "responder_correo", "desconocido"]
LONGITUD = 32


def palabras(texto):
    return re.findall(r"[a-z0-9_]+", normalizar(texto))[:LONGITUD]


def convertir(texto, vocabulario):
    numeros = [vocabulario.get(p, 1) for p in palabras(texto)] or [1]
    longitud = len(numeros)
    return numeros + [0] * (LONGITUD - longitud), longitud


class RedIntenciones(nn.Module):
    def __init__(self, vocabulario, tipo="lstm"):
        super().__init__()
        self.embedding = nn.Embedding(vocabulario, 32, padding_idx=0)
        capa = nn.LSTM if tipo == "lstm" else nn.RNN
        self.recurrente = capa(32, 48, batch_first=True)
        self.salida = nn.Linear(48, len(INTENCIONES))

    def forward(self, entradas, longitudes):
        vectores = self.embedding(entradas)
        # Ignorar relleno evita que los ceros cambien el resumen de la frase.
        secuencias = pack_padded_sequence(vectores, longitudes.cpu(), batch_first=True, enforce_sorted=False)
        _, oculto = self.recurrente(secuencias)
        if isinstance(oculto, tuple):
            oculto = oculto[0]
        return self.salida(oculto[-1])


class Clasificador:
    def __init__(self, tipo="lstm"):
        self.tipo = tipo
        ruta = CARPETA_MODELOS / f"{tipo}.pt"
        if not ruta.exists():
            raise FileNotFoundError("Entrena los modelos primero: python entrenar.py")
        datos = torch.load(ruta, map_location="cpu", weights_only=True)
        self.vocabulario = datos["vocabulario"]
        self.red = RedIntenciones(len(self.vocabulario), tipo)
        self.red.load_state_dict(datos["pesos"])
        self.red.eval()

    def predecir(self, texto):
        numeros, longitud = convertir(texto, self.vocabulario)
        with torch.no_grad():
            puntajes = self.red(torch.tensor([numeros]), torch.tensor([longitud]))
            confianza, indice = torch.softmax(puntajes, dim=1).max(dim=1)
        return INTENCIONES[indice.item()], confianza.item()
