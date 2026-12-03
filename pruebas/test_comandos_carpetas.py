import unittest

from comandos import interpretar, nombre_carpeta


class ComandosCarpetasTest(unittest.TestCase):
    def test_carpetas_multiples_con_numero_dictado_y_nombre_entre_comillas(self):
        for frase in (
            "crea las carpetas hola y prueba y prueba 2",
            "crea las carpetas hola, prueba, y prueba dos",
        ):
            with self.subTest(frase=frase):
                self.assertEqual(interpretar(frase), {
                    "intencion": "crear_carpetas", "nombres": ["hola", "prueba", "prueba 2"],
                })
        frase = 'crea varias carpetas llamadas "Investigación y desarrollo" y "Prueba Dos"'
        self.assertEqual(interpretar(frase)["nombres"], ["Investigación y desarrollo", "Prueba Dos"])
        self.assertEqual(interpretar("crea una carpeta llamada Investigación y desarrollo")["nombre"],
                         "Investigación y desarrollo")

    def test_crear_carpeta_preserva_nombre_dictado(self):
        casos = {
            'Crea una carpeta llamada "Prácticas de C++"': "Prácticas de C++",
            "Por favor crea la carpeta Laboratorio": "Laboratorio",
            "Puedes crear una carpeta": "",
            "Crea una carpeta.": "",
            "Cree una carpeta nueva llamada Pruebas": "Pruebas",
            "creará una carpeta llamada proyectos": "proyectos",
            "Haz otra carpeta con el nombre de Ejemplos": "Ejemplos",
        }
        for frase, nombre in casos.items():
            with self.subTest(frase=frase):
                self.assertEqual(interpretar(frase), {"intencion": "crear_carpeta", "nombre": nombre})
        self.assertEqual(interpretar("no crees una carpeta")["intencion"], "desconocido")

    def test_destino_y_plantilla_en_ambos_ordenes(self):
        casos = (
            ("Crea un archivo de C++ llamado demo en la carpeta Prácticas con mi plantilla", True, "Prácticas"),
            ("Crea un archivo de C++ llamado demo con plantilla en mi carpeta Prácticas", True, "Prácticas"),
            ("Crea el archivo demo.cpp dentro de la carpeta Prácticas sin plantilla", False, "Prácticas"),
            ("Crea el archivo demo.cpp vacío dentro de Prácticas", False, "Prácticas"),
            ("crea un archivo se más más llamado demo en Prácticas", None, "Prácticas"),
            ("crea demo.cpp y guárdalo en la carpeta Prácticas", None, "Prácticas"),
            ("crea demo.cpp y guárdalo en Prácticas", None, "Prácticas"),
            ("crea demo.cpp en la carpeta", None, ""),
            ('crea demo.cpp en la carpeta "En Casa"', None, "En Casa"),
        )
        for frase, plantilla, carpeta in casos:
            with self.subTest(frase=frase):
                orden = interpretar(frase)
                self.assertEqual(orden["intencion"], "crear_archivo")
                self.assertEqual(orden["nombre"], "demo.cpp")
                self.assertEqual(orden["carpeta"], carpeta)
                self.assertIs(orden["plantilla"], plantilla)
                self.assertNotIn("carpeta", orden["texto_modelo"].lower())

    def test_destino_no_interfiere_con_lenguaje_ni_aclaraciones(self):
        orden = interpretar("crea el archivo Demo en Java")
        self.assertEqual(orden["nombre"], "Demo.java")
        self.assertIsNone(orden["carpeta"])
        orden = interpretar("crea el archivo Demo en Java en la carpeta Clases")
        self.assertEqual(orden["nombre"], "Demo.java")
        self.assertEqual(orden["carpeta"], "Clases")
        orden = interpretar("crea un archivo de Python en la carpeta Proyectos")
        self.assertEqual(orden["nombre"], "")
        self.assertEqual(orden["extension"], ".py")
        self.assertEqual(orden["carpeta"], "Proyectos")
        orden = interpretar("crea el archivo Demo en la carpeta Prácticas")
        self.assertTrue(orden["falta_lenguaje"])
        self.assertEqual(orden["carpeta"], "Prácticas")
        self.assertEqual(nombre_carpeta("Dentro de la carpeta Prácticas"), "Prácticas")
        self.assertEqual(nombre_carpeta("Guárdalo en la carpeta Proyectos"), "Proyectos")
        self.assertEqual(nombre_carpeta('llamada "Proyecto final"'), "Proyecto final")

    def test_conserva_nombre_y_destino_si_vosk_distorsiona_el_lenguaje(self):
        orden = interpretar("crea un archivo de se llamado prácticas en la carpeta proyectos")
        self.assertEqual((orden["nombre"], orden["carpeta"]), ("prácticas.c", "proyectos"))
        orden = interpretar("crea un archivo de patton llamado práctico en la carpeta proyectos")
        self.assertEqual((orden["nombre"], orden["carpeta"]), ("práctico.py", "proyectos"))
        orden = interpretar("dentro de la carpeta proyecto crear un archivo país llamado práctica")
        self.assertTrue(orden["falta_lenguaje"])
        self.assertEqual((orden["nombre"], orden["carpeta"]), ("práctica", "proyecto"))
        orden = interpretar("crea un archivo llamado práctica en la carpeta de proyectos")
        self.assertTrue(orden["falta_lenguaje"])
        self.assertEqual((orden["nombre"], orden["carpeta"]), ("práctica", "proyectos"))
        self.assertEqual(nombre_carpeta("en la carpeta de proyectos"), "proyectos")

    def test_crea_carpeta_y_archivo_sin_incluir_la_orden_en_el_nombre(self):
        orden = interpretar(
            "crear una carpeta llamada proyectos y adentro crea un archivo de pacto llamado práctica "
            "en la carpeta de proyectos"
        )
        self.assertEqual((orden["intencion"], orden["nombre"]), ("crear_carpeta", "proyectos"))
        self.assertTrue(orden["archivo"]["falta_lenguaje"])
        self.assertEqual(orden["archivo"]["nombre"], "práctica")
        self.assertEqual(orden["archivo"]["carpeta"], "proyectos")
        literal = interpretar(
            'Crea una carpeta llamada "Proyectos y adentro" y dentro de ella crea un archivo de Python llamado demo'
        )
        self.assertEqual(literal["nombre"], "Proyectos y adentro")
        self.assertIsNone(literal["archivo"]["carpeta"])
        sin_nombre = interpretar("Crea una carpeta y adentro crea un archivo de Python llamado demo")
        self.assertEqual(sin_nombre["nombre"], "")
        self.assertEqual(sin_nombre["archivo"]["nombre"], "demo.py")
        sin_verbo = interpretar("Crea una carpeta llamada Proyectos y adentro, un archivo de Python llamado demo")
        self.assertEqual(sin_verbo["nombre"], "Proyectos")
        self.assertEqual(sin_verbo["archivo"]["nombre"], "demo.py")
        incompleta = interpretar("Crea una carpeta llamada Proyectos y adentro palabras entrecortadas")
        self.assertEqual(incompleta, {"intencion": "crear_carpeta", "nombre": "Proyectos"})

    def test_destinos_contradictorios_requieren_elegir(self):
        orden = interpretar("Dentro de la carpeta Proyectos, crea un archivo Demo.py en la carpeta Clases.")
        self.assertEqual(orden["nombre"], "Demo.py")
        self.assertEqual(orden["carpeta"], "")
