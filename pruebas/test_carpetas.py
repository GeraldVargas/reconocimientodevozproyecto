from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from archivos import guardar_carpeta_archivos, guardar_plantilla
from asistente import Asistente


class CarpetasTest(unittest.TestCase):
    def setUp(self):
        self.raiz = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.destino = self.raiz / "archivos"
        self.enterContext(patch("archivos.CARPETA_ARCHIVOS", self.destino))
        self.enterContext(patch("archivos.PREFERENCIA_CARPETA", self.raiz / "destino.txt"))
        self.enterContext(patch("archivos.REGISTRO_CARPETAS", self.raiz / "carpetas.json"))
        self.enterContext(patch("archivos.CARPETA_PLANTILLAS", self.raiz / "plantillas"))
        self.abrir = self.enterContext(patch("asistente.abrir_aplicacion"))
        self.asistente = Asistente(catalogo={})

    def test_crear_y_recordar_para_la_siguiente_sesion(self):
        modelo = Mock(tipo="rnn")
        modelo.predecir.return_value = ("crear_archivo", 0.99)
        self.asistente.clasificador = modelo
        self.asistente.procesar("crea una carpeta")
        self.asistente.procesar("llamada Órdenes de clase")
        ruta = self.destino / "Órdenes de clase"
        modelo.predecir.assert_not_called()
        otro = Asistente(catalogo={})
        otro.clasificador = modelo
        self.assertEqual(otro.carpetas_disponibles(), {"Órdenes de clase": ruta})
        otro.procesar("crea un archivo de Python llamado practica en la carpeta ordenes de clase")
        ruta_archivo = ruta / "practica.py"
        self.assertEqual(ruta_archivo.read_bytes(), b"")
        modelo.predecir.assert_called_once_with("crea el archivo practica punto py")
        self.abrir.assert_called_once_with(otro.editor, {}, archivo=ruta_archivo)

    def test_destino_mal_dictado_ofrece_carpetas_antes_de_usar_plantilla(self):
        self.asistente.procesar("crea una carpeta llamada Proyectos")
        self.asistente.procesar("crea una carpeta llamada Tareas")
        guardar_plantilla(".cpp", "int main() { return 0; }")
        self.asistente.procesar("crea un archivo de ce más más llamado demo en la carpeta protectos")
        self.assertEqual(
            list(self.asistente.archivo_pendiente["carpetas"]),
            ["Destino predeterminado", "Proyectos", "Tareas"],
        )
        self.assertIn("Proyectos", self.asistente.procesar(""))
        self.assertIn("Tareas", self.asistente.procesar("otra carpeta"))
        self.abrir.assert_not_called()
        self.assertFalse(any(self.destino.rglob("demo.cpp")))
        self.assertIn("¿Quieres usar tu plantilla", self.asistente.procesar("Guárdalo en la carpeta Proyectos"))
        self.asistente.procesar("sí")
        self.assertEqual((self.destino / "Proyectos" / "demo.cpp").read_text(), "int main() { return 0; }")
        self.assertIsNone(self.asistente.archivo_pendiente)

    def test_elegir_sin_dictar_destino_y_usar_carpeta_existente(self):
        self.asistente.procesar("crea una carpeta llamada Tareas")
        self.asistente.procesar("crea un archivo de Java llamado Demo")
        self.assertTrue(self.asistente.archivo_pendiente["falta_carpeta"])
        self.asistente.procesar("opción uno")
        self.assertTrue((self.destino / "Demo.java").is_file())
        existente = self.raiz / "Carpeta existente"
        existente.mkdir()
        self.asistente.procesar(f'crea un archivo de Python llamado demo en la carpeta "{existente}"')
        self.assertTrue((existente / "demo.py").is_file())

    def test_nombres_repetidos_permiten_elegir_la_ubicacion_exacta(self):
        self.asistente.procesar("crea una carpeta llamada Proyectos")
        siguiente = guardar_carpeta_archivos(str(self.raiz / "Otra carpeta base"))
        self.asistente.procesar("crea una carpeta llamada Proyectos")
        self.asistente.procesar("crea un archivo de Python llamado demo en la carpeta proyectos")
        opciones = self.asistente.archivo_pendiente["carpetas"]
        indice = list(opciones.values()).index(siguiente / "Proyectos") + 1
        self.asistente.procesar(f"opción {indice}")
        self.assertTrue((siguiente / "Proyectos" / "demo.py").is_file())
        self.assertFalse((self.destino / "Proyectos" / "demo.py").exists())

    def test_nombre_invalido_o_carpeta_existente(self):
        for nombre in ("../fuera", "CON", "C:\\destino"):
            with self.subTest(nombre=nombre), self.assertRaises(ValueError):
                self.asistente.procesar(f"crea una carpeta llamada {nombre}")
        self.asistente.procesar("crea una carpeta llamada Tareas")
        with self.assertRaisesRegex(ValueError, "Ya existe"):
            self.asistente.procesar("crea una carpeta llamada Tareas")
        self.assertEqual(list(self.asistente.carpetas_disponibles()), ["Tareas"])

