import sys
import unittest
from unittest.mock import Mock, call, patch

from voz import hablar


@unittest.skipUnless(sys.platform == "win32", "Requiere las bibliotecas de voz de Windows.")
class VozTest(unittest.TestCase):
    def test_cada_respuesta_usa_su_propia_voz_sin_encolar_texto(self):
        voz_espanola = Mock()
        voz_espanola.GetAttribute.return_value = "C0A"
        respuesta_anterior = Mock()
        respuesta_anterior.GetVoices.return_value = [voz_espanola]
        respuesta_actual = Mock()
        respuesta_actual.GetVoices.return_value = [voz_espanola]
        with (
            patch("pythoncom.CoInitialize") as inicializar,
            patch("pythoncom.CoUninitialize") as liberar,
            patch("win32com.client.Dispatch", side_effect=[respuesta_anterior, respuesta_actual]) as crear,
        ):
            hablar("Ejemplos de órdenes")
            hablar("No entendí la orden.")

        self.assertEqual(crear.call_args_list, [call("SAPI.SpVoice"), call("SAPI.SpVoice")])
        respuesta_anterior.Speak.assert_called_once_with("Ejemplos de órdenes", 16)
        respuesta_actual.Speak.assert_called_once_with("No entendí la orden.", 16)
        self.assertIs(respuesta_actual.Voice, voz_espanola)
        self.assertEqual(inicializar.call_count, 2)
        self.assertEqual(liberar.call_count, 2)


if __name__ == "__main__":
    unittest.main()
