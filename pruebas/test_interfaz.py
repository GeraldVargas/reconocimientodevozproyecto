from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import numpy as np
from streamlit.testing.v1 import AppTest
from asistente import Asistente
from configuracion import BASE
from test_sistema import gmail_de_prueba


class InterfazTest(unittest.TestCase):
    def setUp(self):
        carpeta = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch("archivos.REGISTRO_CARPETAS", Path(carpeta) / "carpetas.json"))

    def test_orden_desconocida_no_vuelve_a_leer_la_ayuda(self):
        with (
            tempfile.TemporaryDirectory() as carpeta,
            patch("configuracion.CARPETA_MODELOS", Path(carpeta)),
            patch("voz.hablar") as hablar,
        ):
            app = AppTest.from_file(str(BASE / "app.py"), default_timeout=30).run()
            for orden in ("ayuda", "texto que no es una orden"):
                next(t for t in app.text_input if t.label == "Escribe una orden o corrige el dictado").input(orden)
                next(b for b in app.button if b.label == "Ejecutar orden").click().run()
                self.assertFalse(app.exception)
            app.run()
            self.assertEqual(hablar.call_count, 2)
            self.assertIn("muéstrame mis últimos cinco correos", hablar.call_args_list[0].args[0])
            self.assertEqual(hablar.call_args.args[0], "No reconocí la orden. Puedes repetirla o escribirla.")

    def test_encender_apagar_y_crear_en_la_carpeta_elegida(self):
        with (
            tempfile.TemporaryDirectory() as carpeta,
            patch("archivos.PREFERENCIA_CARPETA", Path(carpeta) / "destino.txt"),
            patch("archivos.CARPETA_ARCHIVOS", Path(carpeta) / "archivos"),
            patch("archivos.CARPETA_PLANTILLAS", Path(carpeta) / "plantillas"),
            patch("configuracion.CARPETA_MODELOS", Path(carpeta) / "modelos"),
            patch("sounddevice.InputStream") as entrada,
            patch("reconocimiento.cargar_modelo", return_value=object()),
            patch("reconocimiento.reconocer_voz", return_value="crea un archivo se más más llamado demo") as transcribir,
            patch("asistente.abrir_aplicacion") as abrir,
            patch("voz.hablar"),
        ):
            app = AppTest.from_file(str(BASE / "app.py"), default_timeout=30).run()
            def pulsar(etiqueta):
                next(b for b in app.button if b.label == etiqueta).click().run()
                self.assertFalse(app.exception)

            destino = Path(carpeta).resolve() / "Mis programas"
            next(t for t in app.text_input if t.label == "Carpeta de destino").input(str(destino))
            pulsar("Guardar carpeta")
            pulsar("Encender micrófono")
            callback = entrada.call_args.kwargs["callback"]
            muestras = (0.04 * np.sin(2 * np.pi * 230 * np.arange(16000) / 16000)).astype(np.float32)
            callback(muestras.reshape(-1, 1), len(muestras), None, Mock(input_overflow=False))
            app.run()
            transcribir.assert_not_called()
            abrir.assert_not_called()
            pulsar("Apagar micrófono y procesar")
            transcribir.assert_called_once()
            pcm = transcribir.call_args.args[0]
            self.assertEqual(pcm.dtype, np.int16)
            self.assertEqual(pcm.shape, muestras.shape)
            self.assertGreater(np.max(np.abs(pcm)), np.max(np.abs(muestras)) * 32767)
            self.assertTrue((destino / "demo.cpp").is_file())
            app.run()
            transcribir.assert_called_once()
            abrir.assert_called_once()
            self.assertIn("Encender micrófono", [b.label for b in app.button])
            next(t for t in app.text_input if t.label == "Escribe una orden o corrige el dictado").input(
                "crea un archivo de llamado suma"
            )
            pulsar("Ejecutar orden")
            self.assertFalse((destino / "suma.c").exists())
            pulsar("C")
            self.assertTrue((destino / "suma.c").is_file())
            otra = AppTest.from_file(str(BASE / "app.py"), default_timeout=30).run()
            self.assertEqual(next(t.value for t in otra.text_input if t.label == "Carpeta de destino"), str(destino))

    def test_guardar_plantilla_y_usarla_en_otra_sesion(self):
        codigo = "// Mi plantilla\nint main() {\n    return 0;\n}\n"
        with (
            tempfile.TemporaryDirectory() as carpeta,
            patch("archivos.CARPETA_PLANTILLAS", Path(carpeta) / "plantillas"),
            patch("archivos.CARPETA_ARCHIVOS", Path(carpeta) / "archivos"),
            patch("archivos.PREFERENCIA_CARPETA", Path(carpeta) / "destino.txt"),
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

    def test_elegir_en_pantalla_cuando_la_carpeta_no_coincide(self):
        with (
            tempfile.TemporaryDirectory() as carpeta,
            patch("archivos.CARPETA_ARCHIVOS", Path(carpeta) / "archivos"),
            patch("archivos.PREFERENCIA_CARPETA", Path(carpeta) / "destino.txt"),
            patch("archivos.CARPETA_PLANTILLAS", Path(carpeta) / "plantillas"),
            patch("configuracion.CARPETA_MODELOS", Path(carpeta) / "modelos"),
            patch("asistente.abrir_aplicacion") as abrir,
            patch("voz.hablar"),
        ):
            app = AppTest.from_file(str(BASE / "app.py"), default_timeout=30).run()
            for orden in ("crea una carpeta llamada Proyectos", "crea un archivo de Python llamado tarea en la carpeta proyetos"):
                next(w for w in app.text_input if w.label == "Escribe una orden o corrige el dictado").input(orden)
                next(w for w in app.button if w.label == "Ejecutar orden").click().run()
                self.assertFalse(app.exception)
            abrir.assert_not_called()
            selector = next(w for w in app.selectbox if w.label == "Elige la carpeta de destino")
            self.assertIn("Proyectos", selector.options)
            selector.select("Proyectos").run()
            next(w for w in app.button if w.label == "Guardar en esta carpeta").click().run()
            self.assertFalse(app.exception)
            self.assertTrue((Path(carpeta) / "archivos" / "Proyectos" / "tarea.py").is_file())
            abrir.assert_called_once()
            self.assertIsNone(app.session_state.asistente.archivo_pendiente)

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
