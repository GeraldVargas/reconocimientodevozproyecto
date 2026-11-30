"""Prueba Streamlit con una cuenta simulada y sin reproducir audio."""

import unittest
from streamlit.testing.v1 import AppTest
from asistente import Asistente
from configuracion import BASE
from test_sistema import gmail_de_prueba


class InterfazTest(unittest.TestCase):
    def test_consultar_dictar_y_confirmar_en_pantalla(self):
        gmail = gmail_de_prueba()
        app = AppTest.from_file(str(BASE / "app.py"), default_timeout=30)
        app.session_state.asistente = Asistente(gmail, {})
        app.session_state.historial = []
        app.session_state.ultima_orden = ""
        app.run()
        self.assertEqual(len(app.exception), 0)
        app.toggle[0].set_value(False)
        next(s for s in app.selectbox if s.label == "Interpretar órdenes con").select("Comandos directos")
        app.run()
        for orden in ["muéstrame mis correos", "responde al primero diciendo Gracias, Ana"]:
            next(t for t in app.text_input if t.label == "Escribe una orden o corrige el dictado").input(orden)
            next(b for b in app.button if b.label == "Ejecutar orden").click()
            app.run()
            self.assertEqual(len(app.exception), 0)
        gmail.enviar.assert_not_called()
        next(b for b in app.button if b.label == "Confirmar envío").click()
        app.run()
        self.assertEqual(len(app.exception), 0)
        gmail.enviar.assert_called_once()
        self.assertIsNone(app.session_state.asistente.pendiente)


if __name__ == "__main__":
    unittest.main()
