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

    def test_crea_y_registra_las_tres_carpetas_sin_pasar_por_el_clasificador(self):
        modelo = Mock(tipo="rnn")
        modelo.predecir.return_value = ("desconocido", 0.99)
        self.asistente.clasificador = modelo
        respuesta = self.asistente.procesar("crea las carpetas hola y prueba y prueba dos")
        modelo.predecir.assert_not_called()
        self.assertIn("Carpetas creadas", respuesta)
        esperadas = {nombre: self.destino / nombre for nombre in ("hola", "prueba", "prueba 2")}
        self.assertEqual(Asistente(catalogo={}).carpetas_disponibles(), esperadas)
        self.assertTrue(all(ruta.is_dir() for ruta in esperadas.values()))
        self.asistente.clasificador = None
        self.asistente.procesar("crea un archivo de Python llamado tarea en la carpeta prueba dos")
        self.assertTrue((self.destino / "prueba 2" / "tarea.py").is_file())

    def test_lista_incompleta_o_invalida_y_colision(self):
        self.assertIn("Indica los nombres", self.asistente.procesar("crea las carpetas hola y"))
        with self.assertRaisesRegex(ValueError, "reservado"):
            self.asistente.procesar("crea las carpetas hola y CON")
        self.assertFalse(self.destino.exists())
        self.asistente.procesar("crea una carpeta llamada hola")
        respuesta = self.asistente.procesar("crea las carpetas hola y prueba")
        self.assertIn("Ya existe", respuesta)
        self.assertTrue((self.destino / "prueba").is_dir())
        self.assertEqual(list(self.asistente.carpetas_disponibles()), ["hola", "prueba"])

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

    def test_orden_compuesta_crea_archivo_dentro_incluso_si_la_carpeta_ya_existe(self):
        self.asistente.procesar("crea una carpeta llamada proyectos")
        orden = "crear una carpeta llamada proyectos y adentro crea un archivo de pacto llamado práctica en la carpeta de proyectos"
        self.assertIn("¿De qué lenguaje", self.asistente.procesar(orden))
        self.assertTrue(self.asistente.archivo_pendiente["falta_lenguaje"])
        self.assertEqual(self.asistente.archivo_pendiente["carpeta"], self.destino / "proyectos")
        self.assertIn("Archivo creado", self.asistente.procesar("Python"))
        self.assertTrue((self.destino / "proyectos" / "práctica.py").is_file())
        self.assertFalse((self.destino / "práctica.py").exists())
        self.assertEqual(list(p.name for p in self.destino.iterdir()), ["proyectos"])

    def test_nombre_acentuado_y_nueva_orden_durante_la_aclaracion(self):
        self.asistente.procesar("crea una carpeta llamada proyectos")
        self.asistente.procesar("crea un archivo de desconocido llamado anterior en la carpeta proyectos")
        self.assertTrue(self.asistente.archivo_pendiente["falta_lenguaje"])
        self.asistente.procesar("crea un archivo de se llamado prácticas en la carpeta proyectos")
        self.asistente.procesar("crea un archivo de patton llamado práctico en la carpeta proyectos")
        self.assertTrue((self.destino / "proyectos" / "prácticas.c").is_file())
        self.assertTrue((self.destino / "proyectos" / "práctico.py").is_file())
        self.assertEqual(self.abrir.call_count, 2)

    def test_ejemplos_de_archivos_y_conflicto_de_destino(self):
        respuesta = self.asistente.procesar("crea una carpeta llamada Laboratorio y dentro crea un archivo de Python llamado notas")
        self.assertIn("Archivo creado", respuesta)
        self.assertTrue((self.destino / "Laboratorio" / "notas.py").is_file())
        respuesta = self.asistente.procesar("crea una carpeta llamada Proyectos y dentro crea un archivo de Python llamado notas en la carpeta Laboratorio")
        self.assertIn("dos carpetas", respuesta)
        self.assertFalse((self.destino / "Proyectos").exists())
        self.asistente.procesar("crea una carpeta llamada Proyectos")
        respuesta = self.asistente.procesar("crea un archivo llamado práctica.py en la carpeta Proyectos")
        self.assertIn("Archivo creado", respuesta)
        self.assertTrue((self.destino / "Proyectos" / "práctica.py").is_file())

    def test_destino_al_principio_con_nombre_dudoso(self):
        self.asistente.procesar("crea una carpeta llamada proyectos")
        frase = "dentro de la carpeta proyecto crear un archivo país llamado práctica"
        self.assertIn("¿Dónde", self.asistente.procesar(frase))
        self.assertIn("¿De qué lenguaje", self.asistente.procesar("proyectos"))
        self.assertIn("Archivo creado", self.asistente.procesar("Python"))
        self.assertTrue((self.destino / "proyectos" / "práctica.py").is_file())

