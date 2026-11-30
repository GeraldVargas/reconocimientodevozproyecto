from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from asistente import Asistente
from configuracion import BASE
from test_sistema import gmail_de_prueba


class InterfazTest(unittest.TestCase):
    def test_guardar_plantilla_y_usarla_en_otra_sesion(self):
        codigo = "// Mi plantilla\nint main() {\n    return 0;\n}\n"
        with (
            tempfile.TemporaryDirectory() as carpeta,
            patch("archivos.CARPETA_PLANTILLAS", Path(carpeta) / "plantillas"),
            patch("archivos.CARPETA_ARCHIVOS", Path(carpeta) / "archivos"),
            patch("configuracion.CARPETA_ARCHIVOS", Path(carpeta) / "archivos"),
            patch("configuracion.CARPETA_MODELOS", Path(carpeta) / "modelos"),
            patch("asistente.abrir_aplicacion") as abrir,
            patch("voz.hablar") as hablar,
        ):
            def boton(etiqueta):
                return next(b for b in app.button if b.label == etiqueta)

            def pedir(orden):
                next(t for t in app.text_input if t.label == "Escribe una orden o corrige el dictado").input(orden)
                boton("Ejecutar orden").click().run()
                self.assertFalse(app.exception)

            app = AppTest.from_file(str(BASE / "app.py"), default_timeout=30).run()
            self.assertFalse(app.exception)
            app.text_area[0].input(codigo)
            boton("Guardar plantilla").click().run()
            self.assertTrue(app.success)

            app = AppTest.from_file(str(BASE / "app.py"), default_timeout=30).run()
            self.assertEqual(app.text_area[0].value, codigo)
            selector = next(s for s in app.selectbox if s.label == "Extensión de la plantilla")
            selector.select(".java").run()
            self.assertEqual(app.text_area[0].value, "")
            app.text_area[0].input("class Ejemplo {}")
            boton("Guardar plantilla").click().run()
            pedir("crea el archivo Demo.cpp")
            self.assertIn("¿Quieres usar tu plantilla", hablar.call_args.args[0])
            abrir.assert_not_called()
            boton("Sí, usar plantilla").click().run()
            self.assertFalse(app.exception)
            ruta = Path(carpeta) / "archivos" / "Demo.cpp"
            self.assertEqual(ruta.read_bytes(), codigo.encode("utf-8"))
            abrir.assert_called_once()
            self.assertIsNone(app.session_state.asistente.archivo_pendiente)

            selector = next(s for s in app.selectbox if s.label == "Extensión de la plantilla")
            selector.select(".cpp").run()
            app.text_area[0].input("")
            boton("Guardar plantilla").click().run()
            pedir("crea el archivo Otro.cpp")
            self.assertEqual((ruta.parent / "Otro.cpp").read_bytes(), b"")
            self.assertIsNone(app.session_state.asistente.archivo_pendiente)
            selector = next(s for s in app.selectbox if s.label == "Extensión de la plantilla")
            selector.select(".java").run()
            self.assertEqual(app.text_area[0].value, "class Ejemplo {}")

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
