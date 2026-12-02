import base64
from contextlib import ExitStack
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import numpy as np

from aplicaciones import abrir_aplicacion
from archivos import carpeta_de_archivos, crear_archivo, guardar_carpeta_archivos, guardar_plantilla
from asistente import Asistente
from audio import Grabadora
from comandos import interpretar
from correo import decodificar_mensaje, preparar_respuesta
from preprocesamiento import analizar_audio, preprocesar_audio


def correo_ejemplo():
    mensaje = EmailMessage()
    mensaje["From"] = "Ana <ana@example.com>"
    mensaje["Reply-To"] = "respuesta@example.com"
    mensaje["Subject"] = "Revisión del proyecto"
    mensaje["Message-ID"] = "<original@example.com>"
    mensaje["References"] = "<anterior@example.com>"
    mensaje.set_content("Hola, ¿enviarás el proyecto mañana?")
    return decodificar_mensaje({"id": "correo-1", "threadId": "hilo-1", "raw": base64.urlsafe_b64encode(mensaje.as_bytes()).decode()})


def gmail_de_prueba():
    gmail = Mock()
    gmail.cuenta = "alumno@example.com"
    gmail.listar.return_value = [{"id": "correo-1", "remitente": "Ana", "asunto": "Proyecto", "fecha": "Hoy"}]
    gmail.leer.return_value = correo_ejemplo()
    gmail.enviar.return_value = {"id": "enviado-1"}
    return gmail


class ComandosTest(unittest.TestCase):
    def test_aplicaciones_con_articulos_y_acentos(self):
        for orden, esperado in [("Abrí Sublime Text", "sublime text"), ("abre la calculadora", "calculadora"), ("ejecuta el bloc de notas", "bloc de notas"), ("puedes abrir el programa firefox", "firefox")]:
            with self.subTest(orden=orden):
                self.assertEqual(interpretar(orden)["nombre"], esperado)

    def test_extension_hablada_y_plantilla(self):
        orden = interpretar("crea el archivo template punto ce pe pe con plantilla")
        self.assertEqual(orden["nombre"], "template.cpp")
        self.assertTrue(orden["plantilla"])
        self.assertEqual(interpretar("crea el archivo MiClase.java")["nombre"], "MiClase.java")

    def test_lenguaje_dictado_y_nombre(self):
        casos = {
            "crea un archivo de C++ llamado demo": "demo.cpp",
            "crea un archivo se más más llamado demo": "demo.cpp",
            "crea un archivo se más más llamado temo": "temo.cpp",
            "archivo se más más llamado prueba": "prueba.cpp",
            "crea un archivo de se más más que se llame suma": "suma.cpp",
            "crea un archivo de más más llamado prueba": "prueba.cpp",
            "archivo de ce llamado suma": "suma.c",
            "crea el archivo Demo en Java": "Demo.java",
            "crea un archivo de python con el nombre de tarea": "tarea.py",
            "crea un archivo dejaba llamado tarea": "tarea.java",
            "crea el archivo ejercicio punto se pe pe": "ejercicio.cpp",
            "crea el archivo prueba puntos se pepe": "prueba.cpp",
            "crea un archivo de Java llamado MiClase.java con plantilla": "MiClase.java",
        }
        for orden, nombre in casos.items():
            with self.subTest(orden=orden):
                self.assertEqual(interpretar(orden)["nombre"], nombre)
        self.assertEqual(interpretar("archivo de C++")["extension"], ".cpp")
        self.assertEqual(interpretar("crea el archivo prueba puntos se pepe")["texto_modelo"],
                         interpretar("archivo de C++ llamado prueba")["texto_modelo"])
        with self.assertRaises(ValueError):
            interpretar("crea un archivo de C llamado prueba.py")

    def test_dictado_no_cambia_mayusculas_ni_numeros(self):
        orden = interpretar("Responde al segundo diciendo Sí, Ana: llegaré a las 5.")
        self.assertEqual(orden["numero"], 2)
        self.assertEqual(orden["texto"], "Sí, Ana: llegaré a las 5.")

    def test_filtro_y_cantidad(self):
        orden = interpretar("muéstrame mis últimos tres correos no leídos")
        self.assertEqual(orden["cantidad"], 3)
        self.assertTrue(orden["no_leidos"])

    def test_negacion_y_orden_no_soportada(self):
        for texto in ["no abras sublime", "borra el disco", "no envíes el correo", "lee un libro", "hola"]:
            self.assertEqual(interpretar(texto)["intencion"], "desconocido")


class ArchivosTest(unittest.TestCase):
    def test_archivo_java_y_nombre_de_clase(self):
        with tempfile.TemporaryDirectory() as carpeta, patch("archivos.CARPETA_PLANTILLAS", Path(carpeta) / "plantillas"):
            ruta = crear_archivo("Ejemplo.java", True, carpeta)
            self.assertIn("public class Ejemplo", ruta.read_text(encoding="utf-8"))

    def test_no_sobrescribe(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = crear_archivo("notas.txt", carpeta=carpeta)
            ruta.write_text("Contenido importante", encoding="utf-8")
            with self.assertRaises(ValueError):
                crear_archivo("notas.txt", carpeta=carpeta)
            self.assertEqual(ruta.read_text(encoding="utf-8"), "Contenido importante")

    def test_rechaza_rutas_y_nombres_reservados(self):
        for nombre in ["../salida.cpp", "C:\\salida.cpp", "sub/archivo.py", "CON.txt", "nul.java", "com1.cpp", "orden.bat", "mi-clase.java"]:
            with self.subTest(nombre=nombre), self.assertRaises(ValueError):
                crear_archivo(nombre)

    def test_apertura_sin_shell(self):
        with tempfile.TemporaryDirectory() as carpeta:
            exe = Path(carpeta) / "editor.exe"
            exe.touch()
            with patch("aplicaciones.subprocess.Popen") as abrir:
                abrir_aplicacion("mi editor", {"mi editor": str(exe)}, Path(carpeta) / "archivo.cpp")
                self.assertFalse(abrir.call_args.kwargs["shell"])
                self.assertEqual(len(abrir.call_args.args[0]), 2)


class PlantillasTest(unittest.TestCase):
    def setUp(self):
        recursos = ExitStack()
        self.addCleanup(recursos.close)
        raiz = Path(recursos.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.archivos = raiz / "archivos"
        recursos.enter_context(patch("archivos.CARPETA_ARCHIVOS", self.archivos))
        recursos.enter_context(patch("archivos.PREFERENCIA_CARPETA", raiz / "destino.txt"))
        recursos.enter_context(patch("archivos.REGISTRO_CARPETAS", raiz / "carpetas.json"))
        recursos.enter_context(patch("archivos.CARPETA_PLANTILLAS", raiz / "plantillas"))
        self.abrir = recursos.enter_context(patch("asistente.abrir_aplicacion"))
        self.asistente = Asistente(catalogo={})

    def test_aceptar_copia_el_codigo_ofrecido_y_abre_una_vez(self):
        codigo = "\t// Revisión de C++\r\nint main() { return 0; }\r\n\n"
        guardar_plantilla(".cpp", codigo)
        self.asistente.clasificador = Mock(tipo="lstm")
        self.asistente.clasificador.predecir.return_value = ("crear_archivo", 0.99)
        pregunta = self.asistente.procesar("crea el archivo Demo.CPP")
        self.assertIn("¿", pregunta)
        ruta = self.archivos / "Demo.CPP"
        self.assertFalse(ruta.exists())
        self.asistente.procesar("abre la calculadora")
        self.abrir.assert_not_called()
        guardar_plantilla(".cpp", "// Otra versión")
        self.asistente.procesar("Sí, por favor")
        self.assertEqual(ruta.read_bytes(), codigo.encode("utf-8"))
        self.asistente.clasificador.predecir.assert_called_once()
        self.asistente.procesar("sí")
        self.abrir.assert_called_once_with(self.asistente.editor, {}, archivo=ruta)

    def test_rechazar_y_cancelar(self):
        guardar_plantilla(".java", "class Demo {}")
        self.asistente.procesar("crea el archivo Uno.java")
        self.asistente.procesar("cancelar")
        self.assertFalse((self.archivos / "Uno.java").exists())
        self.abrir.assert_not_called()
        self.asistente.procesar("crea el archivo Dos.java")
        self.asistente.procesar("no")
        self.assertEqual((self.archivos / "Dos.java").read_bytes(), b"")
        self.abrir.assert_called_once()
        self.assertIsNone(self.asistente.archivo_pendiente)

    def test_solo_pregunta_por_una_plantilla_guardada_de_la_extension(self):
        guardar_plantilla(".py", "print('hola')")
        for nombre in ("Demo.cpp", "Otra.java", "notas.txt", "guia.md"):
            with self.subTest(nombre=nombre):
                self.asistente.procesar(f"crea el archivo {nombre}")
                self.assertIsNone(self.asistente.archivo_pendiente)
                self.assertEqual((self.archivos / nombre).read_bytes(), b"")
        self.asistente.procesar("crea el archivo tarea.py con mi plantilla")
        self.assertEqual((self.archivos / "tarea.py").read_text(encoding="utf-8"), "print('hola')")
        self.asistente.procesar("crea el archivo vacio.py sin plantilla")
        self.assertEqual((self.archivos / "vacio.py").read_bytes(), b"")
        guardar_plantilla(".py", " \t\n")
        self.asistente.procesar("crea el archivo nuevo.py")
        self.assertEqual((self.archivos / "nuevo.py").read_bytes(), b"")

    def test_nombre_ocupado_antes_o_despues_de_la_pregunta(self):
        guardar_plantilla(".cpp", "// inicio")
        self.asistente.procesar("crea el archivo demo.cpp")
        ruta = crear_archivo("demo.cpp", contenido="contenido existente")
        with self.assertRaisesRegex(ValueError, "ya existe"):
            self.asistente.procesar("sí")
        with self.assertRaisesRegex(ValueError, "ya existe"):
            self.asistente.procesar("crea el archivo demo.cpp")
        self.assertIsNone(self.asistente.archivo_pendiente)
        self.assertEqual(ruta.read_text(encoding="utf-8"), "contenido existente")
        self.abrir.assert_not_called()

    def test_destino_del_archivo_se_conserva_durante_nombre_y_plantilla(self):
        inicial = self.archivos.parent / "Mis programas"
        siguiente = self.archivos.parent / "Otros archivos"
        guardar_carpeta_archivos(f'"{inicial}"')
        guardar_plantilla(".c", "int main(void) { return 0; }")
        self.assertIn("nombre", self.asistente.procesar("archivo de ce"))
        guardar_carpeta_archivos(str(siguiente))
        with self.assertRaises(ValueError):
            self.asistente.procesar("../fuera")
        self.assertIn("plantilla", self.asistente.procesar("que se llame suma"))
        self.asistente.procesar("sí")
        self.assertEqual((inicial / "suma.c").read_text(), "int main(void) { return 0; }")
        self.assertFalse((siguiente / "suma.c").exists())
        otro = Asistente(catalogo={})
        otro.procesar("crea un archivo de Python llamado tarea")
        self.assertTrue((siguiente / "tarea.py").is_file())
        with self.assertRaises(ValueError):
            guardar_carpeta_archivos(str(siguiente / "tarea.py"))
        self.assertEqual(carpeta_de_archivos(), siguiente)
        guardar_carpeta_archivos("")
        self.assertEqual(carpeta_de_archivos(), self.archivos)

    def test_lenguaje_omitido_se_aclara_antes_de_crear(self):
        resultado = self.asistente.procesar("crea un archivo de llamado suma")
        self.assertIn("qué lenguaje", resultado)
        self.asistente.procesar("no sé")
        self.abrir.assert_not_called()
        self.assertFalse(self.archivos.exists())
        self.asistente.procesar("lenguaje ce")
        self.assertTrue((self.archivos / "suma.c").is_file())
        self.assertIsNone(self.asistente.archivo_pendiente)
        self.abrir.assert_called_once()
        self.asistente.procesar("crea un archivo llamado otro")
        self.asistente.procesar("cancelar")
        self.assertIsNone(self.asistente.archivo_pendiente)
        self.abrir.assert_called_once()

    def test_cpp_con_nombre_dudoso_pide_solo_el_nombre(self):
        self.asistente.clasificador = Mock(tipo="rnn")
        self.asistente.clasificador.predecir.return_value = ("crear_archivo", 0.99)
        frases = (
            ("crear un archivo se más más de amado them", "demo"),
            ("cree un archivo en ser más más", "prueba"),
        )
        for frase, nombre in frases:
            with self.subTest(frase=frase):
                respuesta = self.asistente.procesar(frase)
                self.assertIn("nombre", respuesta)
                self.assertIn(".cpp", respuesta)
                self.assertFalse((self.archivos / f"{nombre}.cpp").exists())
                self.assertEqual(self.asistente.clasificador.predecir.call_args.args, ("crea un archivo punto cpp",))
                self.asistente.procesar(nombre)
                self.assertTrue((self.archivos / f"{nombre}.cpp").is_file())
        self.assertFalse((self.archivos / "them.cpp").exists())
        self.assertIsNone(self.asistente.archivo_pendiente)
        self.assertEqual(self.abrir.call_count, 2)


class CorreoTest(unittest.TestCase):
    def test_lectura_y_respuesta_en_el_mismo_hilo(self):
        correo = correo_ejemplo()
        self.assertIn("mañana", correo["cuerpo"])
        respuesta = preparar_respuesta(correo, "Sí, lo enviaré.", "alumno@example.com")
        mensaje = BytesParser(policy=policy.default).parsebytes(base64.urlsafe_b64decode(respuesta["recurso"]["raw"]))
        self.assertEqual(respuesta["recurso"]["threadId"], "hilo-1")
        self.assertEqual(mensaje["To"], "respuesta@example.com")
        self.assertEqual(mensaje["In-Reply-To"], "<original@example.com>")
        self.assertIn("<anterior@example.com>", mensaje["References"])
        self.assertEqual(mensaje["Subject"], "Re: Revisión del proyecto")
        self.assertIn("Sí, lo enviaré.", mensaje.get_content())

    def test_html_y_adjunto_no_se_ejecutan(self):
        mensaje = EmailMessage()
        mensaje.set_content('<html><style>oculto</style><p>Hola &amp; gracias</p><script>peligro()</script></html>', subtype="html")
        mensaje.add_attachment(b"archivo", maintype="application", subtype="octet-stream", filename="adjunto.txt")
        correo = decodificar_mensaje({"id": "a", "threadId": "b", "raw": base64.urlsafe_b64encode(mensaje.as_bytes()).decode()})
        self.assertIn("Hola & gracias", correo["cuerpo"])
        self.assertNotIn("peligro", correo["cuerpo"])
        self.assertNotIn("oculto", correo["cuerpo"])


class ConversacionTest(unittest.TestCase):
    def setUp(self):
        self.gmail = gmail_de_prueba()
        self.asistente = Asistente(self.gmail, {})
        self.asistente.procesar("muéstrame mis correos")

    def test_envio_solo_despues_de_confirmar_y_una_vez(self):
        self.asistente.procesar("responde al primero diciendo Gracias, Ana")
        self.gmail.enviar.assert_not_called()
        self.asistente.procesar("abre sublime text")
        self.gmail.enviar.assert_not_called()
        self.asistente.procesar("confirmar envío")
        self.gmail.enviar.assert_called_once()
        self.asistente.procesar("confirmar envío")
        self.gmail.enviar.assert_called_once()

    def test_cancelar_descarta_el_borrador(self):
        self.asistente.procesar("responde al primero diciendo Hola")
        self.asistente.procesar("cancelar")
        self.asistente.procesar("confirmar envío")
        self.gmail.enviar.assert_not_called()

    def test_dictado_en_segunda_orden(self):
        self.asistente.procesar("lee el primero")
        self.asistente.procesar("responde al correo seleccionado")
        self.asistente.procesar("Sí, enviaré el documento a las 5.")
        self.assertEqual(self.asistente.pendiente["texto"], "Sí, enviaré el documento a las 5.")
        self.gmail.enviar.assert_not_called()

    def test_dictado_con_palabras_de_comando_es_texto(self):
        self.asistente.procesar("responde al primero diciendo abre sublime y confirmar envío")
        self.gmail.enviar.assert_not_called()
        self.assertIn("abre sublime", self.asistente.pendiente["texto"])

    def test_error_de_envio_no_se_reintenta(self):
        self.gmail.enviar.side_effect = TimeoutError()
        self.asistente.procesar("responde al primero diciendo Gracias")
        respuesta = self.asistente.procesar("confirmar envío")
        self.assertIn("Revisa Enviados", respuesta)
        self.asistente.procesar("confirmar envío")
        self.gmail.enviar.assert_called_once()

    def test_indice_invalido_no_selecciona_otro_correo(self):
        for orden in ["lee el correo 0", "lee el correo cero", "lee el quinto"]:
            with self.assertRaises(ValueError):
                self.asistente.procesar(orden)

    def test_baja_confianza_no_ejecuta(self):
        self.asistente.clasificador = Mock(tipo="lstm")
        self.asistente.clasificador.predecir.return_value = ("abrir_aplicacion", 0.35)
        with patch("asistente.abrir_aplicacion") as abrir:
            respuesta = self.asistente.procesar("abre sublime text")
            self.assertEqual(respuesta, "No reconocí la orden. Puedes repetirla o escribirla.")
            abrir.assert_not_called()

    def test_solo_lee_los_ejemplos_si_se_pide_ayuda(self):
        ayuda = self.asistente.procesar("ayuda")
        self.assertIn("muéstrame mis últimos cinco correos", ayuda)
        self.assertEqual(self.asistente.procesar("hola"), "No reconocí la orden. Puedes repetirla o escribirla.")
        self.assertEqual(self.asistente.procesar(""), "No escuché una orden. Intenta de nuevo o escríbela.")

    def test_crear_y_abrir_en_el_editor_elegido(self):
        self.asistente.editor = "sublime text"
        with (
            tempfile.TemporaryDirectory() as carpeta,
            patch("archivos.CARPETA_ARCHIVOS", Path(carpeta)),
            patch("archivos.PREFERENCIA_CARPETA", Path(carpeta) / "destino.txt"),
            patch("archivos.REGISTRO_CARPETAS", Path(carpeta) / "carpetas.json"),
            patch("archivos.CARPETA_PLANTILLAS", Path(carpeta) / "plantillas"),
            patch("asistente.abrir_aplicacion") as abrir,
        ):
            respuesta = self.asistente.procesar("crea el archivo template punto cpp con plantilla")
            self.assertIn("Archivo creado", respuesta)
            self.assertTrue((Path(carpeta) / "template.cpp").exists())
            self.assertEqual(abrir.call_args.args[0], "sublime text")


class AudioTest(unittest.TestCase):
    def test_grabacion_manual_conserva_bloques_y_descarta_al_cerrar(self):
        with patch("sounddevice.InputStream") as entrada:
            grabadora = Grabadora()
            grabadora.iniciar(3)
            grabadora.iniciar(3)
            entrada.assert_called_once()
            self.assertEqual(entrada.call_args.kwargs["device"], 3)
            recibir = entrada.call_args.kwargs["callback"]
            muestras = np.array([[0.2], [0.4]], dtype=np.float32)
            recibir(muestras, 2, None, Mock(input_overflow=False))
            muestras[:] = 0
            recibir(muestras, 2, None, Mock(input_overflow=False))
            self.assertTrue(grabadora.grabando)
            audio = grabadora.detener()
            np.testing.assert_allclose(audio.ravel(), [0.2, 0.4, 0, 0])
            self.assertFalse(grabadora.grabando)
            self.assertIsNone(grabadora.detener())
            grabadora.iniciar()
            self.assertIsNone(grabadora.detener(descartar=True))
            self.assertEqual(entrada.return_value.close.call_count, 2)

    def test_fallo_o_grabacion_vacia_libera_el_microfono(self):
        with patch("sounddevice.InputStream") as entrada:
            grabadora = Grabadora()
            entrada.return_value.start.side_effect = OSError("Micrófono ocupado")
            with self.assertRaises(OSError):
                grabadora.iniciar()
            self.assertFalse(grabadora.grabando)
            entrada.return_value.start.side_effect = None
            grabadora.iniciar()
            with self.assertRaisesRegex(ValueError, "vacía"):
                grabadora.detener()
            self.assertFalse(grabadora.grabando)
            self.assertEqual(entrada.return_value.close.call_count, 2)

    def test_formato_pcm_y_analisis_compatible_con_main(self):
        muestras = np.array([[-2.0], [0.0], [2.0]], dtype=np.float32)
        pcm = preprocesar_audio(muestras)
        self.assertEqual(pcm.dtype, np.int16)
        self.assertEqual(pcm.tolist(), [-32767, 0, 32767])
        info = analizar_audio(muestras)
        self.assertEqual(info["numero_muestras"], 3)
        self.assertEqual(info["frecuencia"], 16000)
        self.assertEqual(info["tipo_dato"], "float32")


if __name__ == "__main__":
    unittest.main()
