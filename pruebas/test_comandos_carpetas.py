import unittest

from comandos import interpretar, nombre_carpeta


class ComandosCarpetasTest(unittest.TestCase):
    def test_crear_carpeta_preserva_nombre_dictado(self):
        casos = {
            'Crea una carpeta llamada "Prácticas de C++"': "Prácticas de C++",
            "Por favor crea la carpeta Laboratorio": "Laboratorio",
            "Puedes crear una carpeta": "",
            "Crea una carpeta.": "",
            "Cree una carpeta nueva llamada Pruebas": "Pruebas",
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
