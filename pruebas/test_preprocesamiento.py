import unittest

import numpy as np

from preprocesamiento import preparar_audio_para_reconocimiento


class PreprocesamientoVozTest(unittest.TestCase):
    def test_refuerza_la_voz_baja_y_reduce_la_proporcion_de_ruido_grave(self):
        frecuencia = 16000
        tiempo = np.arange(frecuencia) / frecuencia
        voz = 0.018 * np.sin(2 * np.pi * 230 * tiempo)
        ruido = 0.01 * np.sin(2 * np.pi * 25 * tiempo)
        muestras = voz + ruido + 0.045
        pcm = preparar_audio_para_reconocimiento(muestras[:, None], frecuencia)
        salida = np.fft.rfft(pcm / 32767)
        entrada = np.fft.rfft(muestras)

        self.assertEqual(pcm.dtype, np.int16)
        self.assertEqual(pcm.shape, (frecuencia,))
        self.assertGreater(abs(salida[230]), abs(entrada[230]) * 8)
        self.assertLess(abs(salida[25]) / abs(salida[230]), abs(entrada[25]) / abs(entrada[230]) / 5)
        self.assertAlmostEqual(float(pcm.mean()), 0.0, delta=1.0)

    def test_conserva_los_picos_en_audio_saturado_sin_desbordar_el_pcm(self):
        tiempo = np.arange(16000) / 16000
        muestras = 2 * np.sin(2 * np.pi * 300 * tiempo)
        pcm = preparar_audio_para_reconocimiento(muestras)

        self.assertLessEqual(int(np.abs(pcm).max()), int(32767 * 0.8))
        self.assertGreater(int(np.abs(pcm).max()), 20000)
        self.assertEqual(pcm.size, muestras.size)

    def test_detecta_silencio_y_muestras_invalidas(self):
        casos = (
            ([], "vacía"),
            (np.zeros(16000), "no tiene sonido"),
            (np.full(16000, 0.015), "no tiene sonido"),
            ([0, np.nan, 0], "muestras inválidas"),
        )
        for muestras, mensaje in casos:
            with self.subTest(mensaje=mensaje), self.assertRaisesRegex(ValueError, mensaje):
                preparar_audio_para_reconocimiento(muestras)
