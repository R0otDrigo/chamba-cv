"""Pruebas de chamba-cv.  Ejecutar:  python -m unittest discover tests"""
import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILL = RAIZ / "skills" / "chamba-cv"
sys.path.insert(0, str(SKILL / "scripts"))
import comun  # noqa: E402
import extras  # noqa: E402
import faltantes  # noqa: E402
import foto  # noqa: E402
import motor_pdf  # noqa: E402
import motor_word  # noqa: E402
import palabras  # noqa: E402
import verificar  # noqa: E402
from plantillas import ALIAS, FORMATOS  # noqa: E402

EJEMPLOS = sorted(p for p in (RAIZ / "ejemplos").iterdir() if p.is_dir())
HECHOS = {
    "a": "Practicante de almacén en Textiles Andinos, de marzo 2025 a diciembre 2025",
    "b": "Pasé el stock de 1200 códigos de cuaderno a Excel con tres compañeros; sé JavaScript",
}


def cv_minimo(punto="Pasé 1,200 códigos a Excel.", evidencia=("b",), cargo="Practicante de almacén", valores=("Excel",)):
    return {
        "idioma": "es", "datos": {"nombre": "Ana Ñahui", "email": "ana@example.com", "telefono": "900"},
        "secciones": [
            {"titulo": "Experiencia", "tipo": "entradas", "items": [
                {"cargo": cargo, "lugar": "Textiles Andinos", "inicio": "mar. 2025", "fin": "dic. 2025",
                 "evidencia": ["a"], "puntos": [{"texto": punto, "evidencia": list(evidencia)}]}]},
            {"titulo": "Habilidades", "tipo": "grupos", "items": [{"valores": list(valores)}]}]}


class ConCarpeta(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def perfil(self, texto):
        r = self.dir / "perfil.md"
        r.write_text(texto, encoding="utf-8")
        return comun.leer_perfil(r)

    def imagen(self, w=600, h=800):
        from PIL import Image
        Image.new("RGB", (w, h), "#99AABB").save(self.dir / "f.jpg")
        return "f.jpg"


class Evidencia(unittest.TestCase):
    def errores(self, **kw):
        return verificar.revisar_evidencia(cv_minimo(**kw), HECHOS, "es")[0]

    def test_cv_honesto_pasa(self):
        self.assertEqual(self.errores(), [])

    def test_cifra_inventada(self):
        self.assertIn("40", self.errores(punto="Reduje los errores en 40 %.")[0])

    def test_numero_en_palabras(self):
        self.assertEqual(self.errores(punto="Lo hice con 3 compañeros."), [])
        self.assertTrue(self.errores(punto="Lo hice con cinco compañeros."))

    def test_sin_evidencia_o_con_id_falso(self):
        self.assertTrue(self.errores(evidencia=()))
        self.assertIn("zzz", self.errores(evidencia=("zzz",))[0])

    def test_habilidad_inventada(self):
        self.assertTrue(self.errores(valores=("SAP",)))
        self.assertTrue(self.errores(valores=("Java",)), "Java no es JavaScript")
        self.assertEqual(self.errores(valores=("JavaScript",)), [])

    def test_tecnologia_inventada_en_un_proyecto(self):
        cv = cv_minimo()
        cv["secciones"][0]["items"][0]["tecnologias"] = ["Excel", "Rust"]
        self.assertIn("Rust", verificar.revisar_evidencia(cv, HECHOS, "es")[0][0])

    def test_cifras_destacadas(self):
        cv = cv_minimo()
        cv["cifras"] = [{"numero": "1200", "texto": "códigos", "evidencia": ["b"]}]
        self.assertEqual(verificar.revisar_evidencia(cv, HECHOS, "es")[0], [])
        cv["cifras"][0]["numero"] = "5000"
        self.assertTrue(verificar.revisar_evidencia(cv, HECHOS, "es")[0])

    def test_cargo_inflado_avisa(self):
        avisos = verificar.revisar_evidencia(cv_minimo(cargo="Jefe de almacén"), HECHOS, "es")[1]
        self.assertIn("jefe", avisos[0])

    def test_formatos_de_numero(self):
        for x in ("1,200", "1.200", "1 200", "1200"):
            self.assertEqual(verificar.numeros(x), {"1200"}, x)
        self.assertEqual(verificar.numeros("4,5 y 4.50"), {"4.5"})
        self.assertEqual(verificar.numeros("SAP2000, S10"), set())

    def test_numeros_en_letras(self):
        for x, n in (("cuarenta", "40"), ("treinta y cinco", "35"), ("dieciséis", "16"), ("doscientas", "200"), ("ciento veinte", "120"),
                     ("dos mil quinientos", "2500"), ("24 mil", "24000"), ("1,5 mil", "1500"), ("mil", "1000"),
                     ("forty-two", "42"), ("three hundred and five", "305"), ("two thousand", "2000")):
            self.assertEqual(verificar.numeros(x), {n}, x)
        self.assertEqual(verificar.numeros("entre dos y tres"), {"2", "3"})
        self.assertEqual(verificar.numeros("una tienda y un almacén", ["es"]), set())
        self.assertEqual(verificar.numeros("reviewed once a week", ["en"]), set(), "«once» en inglés no es 11")
        self.assertTrue(self.errores(punto="Lideré a cuarenta compañeros."))

    def test_cifras_de_dos_hechos_no_se_pegan(self):
        hechos = {**HECHOS, "c": "Trabajé en el turno 3", "d": "200 cajas por día"}
        self.assertEqual(verificar.revisar_evidencia(cv_minimo("Moví 200 cajas.", ("c", "d")), hechos, "es")[0], [])

    def test_cifra_inventada_en_titular_o_extra(self):
        for datos in ({"titular": "Almacenero con 15 años de experiencia"}, {"extra": ["Colegiatura 98765"]}):
            cv = cv_minimo()
            cv["datos"].update(datos)
            self.assertEqual(len(verificar.revisar_evidencia(cv, HECHOS, "es")[0]), 1, datos)

    def test_idioma_con_region(self):
        for idioma in ("es-PE", "ES", None):
            cv = {**cv_minimo(valores=("SAP",)), "idioma": idioma}
            self.assertEqual(len(verificar.revisar_evidencia(cv, HECHOS, "es")[0]), 1, idioma)


class Redaccion(unittest.TestCase):
    def test_pendientes(self):
        self.assertTrue(verificar.revisar_redaccion(cv_minimo(punto="Vendí [completar] pedidos"))[0])

    def test_todo_en_espanol_no_es_pendiente(self):
        self.assertEqual(verificar.revisar_redaccion(cv_minimo(punto="Ordené TODO el almacén y todo quedó igual"))[0], [])

    def test_cliches_y_datos_sensibles(self):
        avisos = " ".join(verificar.revisar_redaccion(cv_minimo(punto="Persona proactiva, soltera"))[1])
        self.assertIn("proactiva", avisos)
        self.assertIn("soltera", avisos)

    def test_tabla_dinamica_no_es_cliche(self):
        def gastadas(t):
            return [a for a in verificar.revisar_redaccion(cv_minimo(punto=t))[1] if "gastada" in a]
        self.assertEqual(gastadas("Armé una tabla dinámica en Excel."), [])
        self.assertEqual(len(gastadas("Persona dinámica que arma una tabla dinámica.")), 1)


class Oferta(unittest.TestCase):
    def revisar(self, claves=(), puesto="", texto=None, **req):
        r = {"texto": "Excel", "estado": "cumple", "terminos": ["Excel"], "evidencia": ["b"], **req}
        return verificar.revisar_oferta(cv_minimo(), {"puesto": puesto, "requisitos": [r], "palabras_clave": list(claves)}, HECHOS, texto)

    def test_cumple(self):
        self.assertEqual(self.revisar()[:2], ([], []))

    def test_no_se_puede_mencionar_lo_que_falta(self):
        self.assertTrue(self.revisar(estado="falta")[0])

    def test_no_se_entrega_con_preguntas_abiertas(self):
        self.assertIn("pregúntale", self.revisar(estado="preguntar")[0][0])

    def test_cumple_sin_respaldo(self):
        self.assertTrue(self.revisar(evidencia=[])[0])

    def test_avisa_si_el_cv_no_lo_dice(self):
        self.assertTrue(self.revisar(terminos=["hojas de cálculo"])[1])

    def test_palabra_clave_sin_respaldo(self):
        self.assertTrue(self.revisar(claves=[{"termino": "códigos"}])[0])
        self.assertEqual(self.revisar(claves=[{"termino": "códigos", "evidencia": ["b"]}])[0], [])

    def test_palabra_clave_olvidada(self):
        self.assertIn("inventario", self.revisar(claves=[{"termino": "inventario", "evidencia": ["b"]}])[1][0])

    def test_el_puesto_debe_verse_arriba(self):
        self.assertIn("titular", self.revisar(puesto="Asistente de Logística")[1][0])

    def test_termino_mal_copiado_de_la_oferta(self):
        self.assertTrue(self.revisar(texto="Buscamos manejo de Word")[1])
        self.assertEqual(self.revisar(texto="Buscamos manejo de Excel")[1], [])

    def test_candidatos_a_palabra_clave(self):
        t = [x for x, _ in palabras.candidatos("Requisitos:\n- Manejo de Power BI y SQL\n- Reportes de ventas. Reportes semanales.\nBuscamos gente.")]
        for x in ("Power BI", "SQL", "reportes"):
            self.assertIn(x, t)
        self.assertNotIn("Buscamos", t)


class CartaYGuia(unittest.TestCase):
    def test_carta(self):
        def er(**p):
            return verificar.revisar_carta({"parrafos": [p]}, HECHOS)[0]
        self.assertEqual(er(texto="Hago esas dos cosas."), [])
        self.assertTrue(er(texto="Vendí 300 pares."))
        self.assertEqual(er(texto="Moví 1200 códigos.", evidencia=["b"]), [])
        self.assertEqual(er(texto="Abrieron 12 tiendas.", fuente="https://example.com"), [])

    def test_los_datos_de_la_empresa_llevan_fuente(self):
        self.assertTrue(verificar.revisar_guia({"empresa": [{"dato": "Tiene 40 tiendas"}]}, HECHOS))
        self.assertEqual(verificar.revisar_guia({"empresa": [{"dato": "Tiene 40 tiendas", "fuente": "https://example.com"}]}, HECHOS), [])


    def test_evidencia_y_terminos_como_texto_suelto(self):
        guia = {"preguntas": [{"pregunta": "¿?", "ideas": "x", "evidencia": "zzz"}]}
        self.assertEqual(len(verificar.revisar_guia(guia, HECHOS)), 1)
        self.assertEqual(verificar.revisar_guia({"preguntas": [{"pregunta": "¿?", "ideas": "x", "evidencia": "b"}]}, HECHOS), [])
        self.assertEqual([n for n, _, _ in extras.claves_oferta({"requisitos": [{"texto": "x", "terminos": "Excel"}]})], ["Excel"])
        with self.assertRaises(comun.ErrorCV):
            list(extras.claves_oferta({"palabras_clave": [{}]}))

    def test_fecha_en_ingles_sin_ambiguedad(self):
        self.assertRegex(extras.partes_carta({**cv_minimo(), "idioma": "en"}, {})[0], r"^\d{1,2} [A-Z][a-z]+ \d{4}$")


class Perfil(ConCarpeta):
    BASE = "nombre: Ana\ncorreo: a@b.pe\nteléfono: 9\nciudad: Cusco\nenlaces: x.pe\nidioma: es\n- [edu-1] Universidad X, 2020, inglés básico\n"

    def test_lo_que_no_sabe_no_respalda(self):
        p = self.perfil("idioma: es\n- [a] Usa Excel\n- [no-sap] SAP: nunca lo usó\n")
        self.assertEqual((list(p.hechos), list(p.no_tiene)), (["a"], ["no-sap"]))

    def test_no_pregunta_lo_que_ya_tiene(self):
        self.assertEqual(faltantes.buscar(self.perfil(self.BASE)), ([], []))

    def test_pide_lo_que_falta(self):
        ya, mejor = faltantes.buscar(self.perfil("nombre: Ana\n- [alm-0] Practicante en Textiles\n- [alm-1] Ordené el almacén\n"),
                                     {"requisitos": [{"texto": "SAP", "estado": "preguntar"}]}, "marketing")
        junto = " ".join(ya)
        for x in ("correo", "SAP", "Fechas", "foto", "estudi"):
            self.assertIn(x, junto)
        self.assertIn("tamaño", " ".join(mejor))


class Archivos(ConCarpeta):
    def test_todos_los_formatos(self):
        import docx
        ej = RAIZ / "ejemplos" / "marketing-digital"
        cv = comun.cargar_cv(ej / "cv.json")
        for nombre in FORMATOS:
            for papel in ("A4", "carta"):
                with self.subTest(formato=nombre, papel=papel):
                    c = {**cv, "papel": papel}
                    h = motor_pdf.calcular_holgura(c, ej, nombre)
                    r = motor_pdf.generar_pdf(c, self.dir / "x.pdf", ej, nombre, h)
                    self.assertEqual(r["paginas"], 1)
                    self.assertEqual(verificar.revisar_pdf(c, self.dir / "x.pdf"), [])
            motor_word.generar_docx(cv, self.dir / "x.docx", ej, nombre, h)
            d = docx.Document(str(self.dir / "x.docx"))
            todo = "".join(x.text or "" for x in d.element.body.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
            for _, a, _ in comun.afirmaciones({**cv, "cifras": []}):
                self.assertIn(re.sub(r"\s", "", a)[:12], re.sub(r"\s", "", todo), nombre)

    def test_ejemplos_salen_limpios(self):
        for ej in EJEMPLOS:
            with self.subTest(ej.name):
                cv = comun.cargar_cv(ej / "cv.json")
                motor_pdf.generar_pdf(cv, self.dir / "x.pdf", ej, None, motor_pdf.calcular_holgura(cv, ej))
                self.assertEqual(verificar.revisar_pdf(cv, self.dir / "x.pdf"), [])

    def test_sin_foto_tambien_funciona(self):
        for nombre in FORMATOS:
            with self.subTest(nombre):
                motor_pdf.generar_pdf(cv_minimo(), self.dir / "x.pdf", self.dir, nombre)
                motor_word.generar_docx(cv_minimo(), self.dir / "x.docx", self.dir, nombre)
                self.assertEqual(verificar.revisar_pdf(cv_minimo(), self.dir / "x.pdf"), [])

    def test_nombres_viejos(self):
        for viejo in ALIAS:
            self.assertEqual(comun.validar_estructura({**cv_minimo(), "plantilla": viejo}), [])

    def test_cv_largo_ocupa_varias_paginas_y_avisa(self):
        cv = cv_minimo()
        cv["secciones"][0]["items"] = [copy.deepcopy(cv["secciones"][0]["items"][0]) for _ in range(40)]
        for nombre in FORMATOS:
            with self.subTest(nombre):
                self.assertGreater(motor_pdf.generar_pdf(cv, self.dir / "x.pdf", ".", nombre)["paginas"], 1)
                er = verificar.revisar_pdf(cv, self.dir / "x.pdf")
                self.assertEqual(len(er), 1, er)
                self.assertIn("páginas", er[0])

    def test_nombre_larguisimo(self):
        cv = cv_minimo()
        cv["datos"]["nombre"] = "María Fernanda de los Ángeles Huamán-Quispe Villavicencio"
        for nombre in FORMATOS:
            with self.subTest(nombre):
                motor_pdf.generar_pdf(cv, self.dir / "x.pdf", ".", nombre)
                self.assertEqual(verificar.revisar_pdf(cv, self.dir / "x.pdf"), [])

    def test_letras_dentro_del_word(self):
        motor_word.generar_docx(cv_minimo(), self.dir / "x.docx", ".", "harvard")
        with zipfile.ZipFile(self.dir / "x.docx") as z:
            self.assertTrue([n for n in z.namelist() if n.endswith(".odttf")])
            self.assertIn(b"embedTrueTypeFonts", z.read("word/settings.xml"))

    def test_foto_centrada_a_mano_y_automatica(self):
        self.imagen()
        for f in ("f.jpg", {"archivo": "f.jpg", "centro": [0.5, 0.3], "zoom": 1.3}):
            cv = cv_minimo()
            cv["datos"]["foto"] = f
            self.assertEqual(comun.validar_estructura(cv), [])
            motor_pdf.generar_pdf(cv, self.dir / "x.pdf", self.dir, "ejecutivo")
            motor_word.generar_docx(cv, self.dir / "x.docx", self.dir, "ejecutivo")

    def test_recorte_nunca_se_sale(self):
        from PIL import Image
        for tam in ((400, 1200), (1200, 400), (90, 90)):
            for forma in foto.PROPORCION:
                r = foto.recortar(Image.new("RGB", tam), forma, (0.98, 0.02), 2)
                self.assertAlmostEqual(r.width / r.height, foto.PROPORCION[forma], delta=0.01)
                r = foto.recortar(Image.new("RGB", tam, "white"), forma, (0.5, 0.4), 0.5)
                self.assertEqual(r.getextrema(), ((255, 255),) * 3, "alejar no debe dejar bordes negros")

    def test_foto_mala(self):
        self.imagen(200, 150)
        self.assertTrue(foto.revisar(foto.abrir(self.dir / "f.jpg")))
        (self.dir / "no.jpg").write_text("hola")
        with self.assertRaises(comun.ErrorCV):
            foto.abrir(self.dir / "no.jpg")

    def test_texto_con_simbolos_xml(self):
        cv = cv_minimo(punto="Coordiné I+D & ventas <norte> \"A\"")
        motor_pdf.generar_pdf(cv, self.dir / "x.pdf")
        motor_word.generar_docx(cv, self.dir / "x.docx")
        self.assertEqual(verificar.revisar_pdf(cv, self.dir / "x.pdf"), [])

    def test_simbolos_de_medida_en_todos_los_formatos(self):
        for nombre in FORMATOS:
            with self.subTest(nombre):
                cv = cv_minimo(punto="Pinté 120 m² y vacié 30 m³", cargo="Maestro de obra, casa de 90 m²")
                motor_pdf.generar_pdf(cv, self.dir / "x.pdf", ".", nombre)
                self.assertEqual(verificar.revisar_pdf(cv, self.dir / "x.pdf"), [])

    def test_emoji_da_error_claro(self):
        with self.assertRaisesRegex(comun.ErrorCV, "1F680"):
            motor_pdf.generar_pdf(cv_minimo(punto="Lancé 🚀"), self.dir / "x.pdf")
        with self.assertRaisesRegex(comun.ErrorCV, "carta"):
            extras.carta_pdf(cv_minimo(), {"parrafos": [{"texto": "Hola 🚀"}]}, self.dir / "x.pdf")
        with self.assertRaisesRegex(comun.ErrorCV, "guía"):
            extras.guia_pdf(cv_minimo(), {"veredicto": "Postula 🚀"}, None, self.dir / "x.pdf")

    def test_formato_malo_no_revienta(self):
        for malo in ({}, {"datos": []}, {"datos": {"nombre": "A"}, "secciones": [3]}, {**cv_minimo(), "plantilla": "nada"},
                     {**cv_minimo(), "cifras": [{}]}, {**cv_minimo(), "plantilla_portal": "marketing"},
                     {"datos": {"nombre": "A", "foto": {"archivo": "x", "centro": [9, 9]}}, "secciones": []},
                     {"datos": {"nombre": "A"}, "secciones": [{"titulo": "x", "tipo": "grupos", "items": [{}]}]}):
            self.assertTrue(comun.validar_estructura(malo))
        for malo in ({}, {"parrafos": [{}]}):
            with self.assertRaises(comun.ErrorCV):
                extras.validar_carta(malo)
        with self.assertRaises(comun.ErrorCV):
            extras.validar_guia({"preguntas": [{}]})

    def test_paquete_completo(self):
        ej, s = RAIZ / "ejemplos" / "marketing-digital", SKILL / "scripts"
        r = subprocess.run([sys.executable, str(s / "generar.py"), str(ej / "cv.json"), "--salida", str(self.dir)], capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(p.suffix for p in self.dir.iterdir()), sorted([".pdf", ".docx"] * 3 + [".pdf", ".txt"]))
        orden = [sys.executable, str(s / "verificar.py"), str(ej / "cv.json"), str(ej / "perfil.md"), "--carpeta", str(self.dir)]
        r = subprocess.run(orden, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        cv = json.loads((ej / "cv.json").read_text(encoding="utf-8"))
        cv["resumen"]["texto"] += " Aumenté las ventas 87 %."
        (self.dir / "roto.json").write_text(json.dumps(cv), encoding="utf-8")
        self.assertEqual(subprocess.run([*orden[:2], str(self.dir / "roto.json"), orden[3]], capture_output=True).returncode, 1)


class Documentacion(ConCarpeta):
    def test_skill_valido(self):
        t = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"\nname: {SKILL.name}\n", t)
        self.assertLessEqual(len(re.search(r"^description: (.+)$", t, re.M)[1]), 1024)
        self.assertLess(len(t.splitlines()), 500)
        for md in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            for enlace in re.findall(r"\]\(((?:references/)?[\w-]+\.md)", md.read_text(encoding="utf-8")):
                self.assertTrue((md.parent / enlace).is_file(), f"{md.name}: {enlace}")

    def test_todos_los_formatos_estan_en_la_guia(self):
        t = (SKILL / "references" / "formatos.md").read_text(encoding="utf-8")
        for f in FORMATOS:
            self.assertIn(f"`{f}`", t)

    def test_ejemplos_de_archivos_md(self):
        t = (SKILL / "references" / "archivos.md").read_text(encoding="utf-8")
        oferta, cv, carta, guia = (json.loads(x) for x in re.findall(r"```json\n(.*?)```", t, re.S))
        perfil = self.perfil(re.search(r"```markdown\n(.*?)```", t, re.S)[1])
        self.assertEqual(comun.validar_estructura(cv), [])
        self.assertEqual(verificar.revisar_evidencia(cv, perfil.hechos, perfil.idioma), ([], []))
        self.assertEqual(verificar.revisar_oferta(cv, oferta, perfil.hechos)[:2], ([], []))
        extras.validar_carta(carta)
        extras.validar_guia(guia)
        self.assertEqual(verificar.revisar_carta(carta, perfil.hechos)[0], [])
        self.assertEqual(verificar.revisar_guia(guia, perfil.hechos), [])


if __name__ == "__main__":
    unittest.main()
