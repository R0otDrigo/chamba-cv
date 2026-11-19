"""Arma el CV en Word con estilos de verdad (Título 1, listas) para que la persona lo edite sin pelear.

Las letras viajan dentro del archivo, así se ve igual aunque no estén instaladas.
"""
import io
import re
import uuid
import zipfile

from comun import ErrorCV, contacto, fechas
from foto import con_forma
from motor_pdf import FUENTES, GRIS, Armador, mezclar, partir_nombre, unir
from plantillas import es_publicacion, ficha, lugar_primero, va_al_lado

IDIOMAS = {"es": "es-PE", "en": "en-US", "pt": "pt-BR", "de": "de-DE", "fr": "fr-FR", "it": "it-IT"}


def _dx():
    try:
        import docx  # noqa: F401  (todo esto se entrega junto en un espacio de nombres)
        from docx.enum.table import WD_ALIGN_VERTICAL
        from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
        from docx.opc.constants import RELATIONSHIP_TYPE
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.shared import Pt, RGBColor
    except ImportError as err:
        raise ErrorCV(f"No se pudo cargar python-docx ({str(err).splitlines()[0]}). "
                      "Instala: pip install -r requirements.txt")
    import types
    return types.SimpleNamespace(**{k: v for k, v in locals().items() if k != "types"})


class Word:
    def __init__(self, cv, f, base, papel):
        self.x = X = _dx()
        self.cv, self.f, self.d = cv, f, cv["datos"]
        self.a = Armador(cv, f, base)  # mide con las mismas letras que el PDF
        self.W, self.H = papel
        self.doc = X.docx.Document()
        self.usadas = set()
        self.estilos()

    # ---- piezas
    def rgb(self, h):
        return self.x.RGBColor.from_string(h.lstrip("#").upper())

    def xml(self, etiqueta, **at):
        e = self.x.OxmlElement(etiqueta)
        for k, v in at.items():
            e.set(self.x.qn("w:" + k), str(v))
        return e

    def letra(self, objeto, fuente=None, tam=None, neg=None, cur=None, color=None):
        """Aplica la letra a un run o a un estilo."""
        fo = objeto.font
        fuente = fuente or self.f["fuente"]
        self.usadas.add(fuente)
        fo.name = fuente
        rf = objeto._element.get_or_add_rPr().get_or_add_rFonts() if hasattr(objeto, "_element") else \
            objeto.element.get_or_add_rPr().get_or_add_rFonts()
        for a in list(rf.attrib):  # los temas de Word pisan la letra elegida
            if a.endswith("Theme"):
                del rf.attrib[a]
        for a in ("ascii", "hAnsi", "cs", "eastAsia"):
            rf.set(self.x.qn("w:" + a), fuente)
        if tam is not None:
            fo.size = self.x.Pt(round(tam * 2) / 2)  # Word solo admite medios puntos
        if neg is not None:
            fo.bold = neg
        if cur is not None:
            fo.italic = cur
        if color is not None:
            fo.color.rgb = self.rgb(color)
        return objeto

    def estilos(self):
        X, f, est = self.x, self.f, self.doc.styles
        n = est["Normal"]
        self.letra(n, tam=f["tam"], color=f["tinta"])
        pf = n.paragraph_format
        pf.space_before = pf.space_after = X.Pt(0)
        pf.line_spacing = X.Pt(f["alto"])
        n.element.get_or_add_rPr().append(self.xml("w:lang", val=IDIOMAS.get((self.cv.get("idioma") or "es")[:2], "en-US")))
        for nombre, tam, col, fu in (("Title", f["nombre"], f["color"], f["titulo"]), ("Heading 1", f["sec"], f["color"], None),
                                     ("Heading 2", f["tam"], f["tinta"], None)):
            s = est[nombre]
            self.letra(s, fu, tam, True, False, col)
            s.paragraph_format.space_before = s.paragraph_format.space_after = X.Pt(0)
            s.paragraph_format.keep_with_next = nombre != "Title"
            for b in s.element.pPr.findall(X.qn("w:pBdr")) + s.element.pPr.findall(X.qn("w:contextualSpacing")):
                s.element.pPr.remove(b)
        s = est["List Bullet"]
        self.letra(s, tam=f["tam"])
        for b in s.element.pPr.findall(X.qn("w:contextualSpacing")):
            s.element.pPr.remove(b)

    def par(self, cont, texto=None, estilo=None, antes=0, despues=0, alto=None, al=None, izq=None, sigue=None, **letra):
        X = self.x
        p = cont.add_paragraph(style=estilo)
        pf = p.paragraph_format
        pf.space_before, pf.space_after = X.Pt(antes), X.Pt(despues)
        pf.line_spacing = X.Pt(alto or self.f["alto"])
        if al:
            pf.alignment = {"c": X.WD_ALIGN_PARAGRAPH.CENTER, "d": X.WD_ALIGN_PARAGRAPH.RIGHT, "i": X.WD_ALIGN_PARAGRAPH.LEFT}[al]
        if izq is not None:
            pf.left_indent = X.Pt(izq)
        if cont is not self.doc:
            # Dentro de una tabla «conservar con el siguiente» arrastra la fila entera a la otra hoja.
            pf.keep_with_next = False
        elif sigue is not None:
            pf.keep_with_next = sigue
        if texto:
            self.run(p, texto, **letra)
        return p

    def run(self, p, texto, url=None, **letra):
        r = p.add_run(unir(texto))
        if letra:
            self.letra(r, **letra)
        if url:
            h = self.x.OxmlElement("w:hyperlink")
            h.set(self.x.qn("r:id"), p.part.relate_to(url, self.x.RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
            r._r.getparent().replace(r._r, h)
            h.append(r._r)
        return r

    def bordes(self, p, **lados):
        """bordes(p, bottom=(color, grosor_pt, separación_pt))"""
        caja = self.x.OxmlElement("w:pBdr")
        for lado in ("top", "left", "bottom", "right"):
            if lado in lados:
                col, gr, sep = lados[lado]
                caja.append(self.xml(f"w:{lado}", val="single", sz=round(gr * 8), space=round(sep), color=col.lstrip("#")))
        p._p.get_or_add_pPr().insert_element_before(
            caja, "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:spacing", "w:ind", "w:contextualSpacing", "w:jc", "w:outlineLvl", "w:rPr")

    def tabla(self, cont, anchos, filas=1):
        X = self.x
        t = cont.add_table(filas, len(anchos))
        pr = t._tbl.tblPr
        m = X.OxmlElement("w:tblCellMar")
        for lado in ("top", "left", "bottom", "right"):
            m.append(self.xml(f"w:{lado}", w=0, type="dxa"))
        for hijo in list(pr):
            pr.remove(hijo)
        # Word es estricto con el orden de estas propiedades.
        for hijo in (self.xml("w:tblW", w=round(sum(anchos) * 20), type="dxa"), self.xml("w:tblInd", w=0, type="dxa"),
                     self.xml("w:tblLayout", type="fixed"), m):
            pr.append(hijo)
        for g, a in zip(t._tbl.tblGrid.findall(X.qn("w:gridCol")), anchos):
            g.set(X.qn("w:w"), str(round(a * 20)))
        for fila in t.rows:
            for c, a in zip(fila.cells, anchos):
                c.width = X.Pt(a)
        return t

    def celda(self, c, fondo=None, margen=None, medio=False, borde_izq=None):
        X, pr = self.x, c._tc.get_or_add_tcPr()
        if borde_izq:
            b = X.OxmlElement("w:tcBorders")
            b.append(self.xml("w:left", val="single", sz=round(borde_izq[1] * 8), space=0, color=borde_izq[0].lstrip("#")))
            pr.append(b)
        if fondo:
            pr.append(self.xml("w:shd", val="clear", color="auto", fill=fondo.lstrip("#")))
        if margen:
            m = X.OxmlElement("w:tcMar")
            for lado, v in zip(("top", "left", "bottom", "right"), margen):
                m.append(self.xml(f"w:{lado}", w=round(v * 20), type="dxa"))
            pr.append(m)
        if medio:
            c.vertical_alignment = X.WD_ALIGN_VERTICAL.CENTER
        return c

    @staticmethod
    def limpiar(c):
        """Quita el párrafo vacío con el que nace la celda."""
        ps = c.paragraphs
        if len(ps) > 1 and not ps[0].text and ps[0]._p.getnext() is not None and not ps[0]._p.xpath(".//w:drawing"):
            ps[0]._p.getparent().remove(ps[0]._p)

    def cola(self, cont, h=1):
        """Word exige un párrafo después de una tabla: lo dejamos mínimo."""
        p = cont.add_paragraph()
        p.paragraph_format.line_spacing = self.x.Pt(h)
        p.paragraph_format.space_before = p.paragraph_format.space_after = self.x.Pt(0)
        p.paragraph_format.line_spacing_rule = self.x.WD_LINE_SPACING.EXACTLY
        return p

    def poner_foto(self, cont, al="i", alto=None, antes=0):
        from PIL import Image
        X, fo = self.x, self.a.foto
        fo.img.seek(0)
        img, mem = con_forma(Image.open(fo.img), fo.forma), io.BytesIO()
        img.save(mem, "PNG" if img.mode == "RGBA" else "JPEG", **({} if img.mode == "RGBA" else {"quality": 90}))
        mem.seek(0)
        p = cont.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before, p.paragraph_format.space_after = X.Pt(antes), X.Pt(0)
        p.paragraph_format.alignment = {"i": X.WD_ALIGN_PARAGRAPH.LEFT, "c": X.WD_ALIGN_PARAGRAPH.CENTER, "d": X.WD_ALIGN_PARAGRAPH.RIGHT}[al]
        fig = p.add_run().add_picture(mem, height=X.Pt(alto or fo.h))
        fig._inline.docPr.set("descr", f"Foto de {self.d['nombre']}")
        for lado in ("distT", "distB", "distL", "distR"):  # sin esto LibreOffice le pone aire a los costados
            fig._inline.set(lado, "0")
        return p

    # ---- encabezado
    def nombre(self, cont, w, tam=None, color=None, al=None, fuente=None, inter=1.12, neg=True, texto=None, antes=0):
        texto = texto or self.d["nombre"]
        reg = (self.a.tb if neg else self.a.tn)
        tam = self.a.que_quepa(texto, reg, tam or self.f["nombre"], w - 4)
        p = self.par(cont, estilo="Title", al=al, alto=tam * inter, antes=antes)
        self.run(p, texto, fuente=fuente or self.f["titulo"], tam=tam, neg=neg, color=color or self.f["color"])
        return p

    def titular(self, cont, tam, color=None, al=None, neg=False, antes=2):
        if self.d.get("titular"):
            self.par(cont, self.d["titular"], al=al, alto=tam * 1.32, antes=antes, tam=tam, color=color or self.f["tinta"], neg=neg)

    def contacto_linea(self, cont, w, al=None, color=GRIS, antes=3):
        for n, lin in enumerate(self.a.lineas_contacto(w)):
            p = self.par(cont, al=al, antes=antes if n == 0 else 0)
            for m, (_, t, u) in enumerate(lin):
                if m:
                    self.run(p, self.a.separador(), tam=self.f["tam"] - 0.4, color=color)
                self.run(p, t.replace(" ", "\u00a0"), u, tam=self.f["tam"] - 0.4, color=color)

    def contacto_pila(self, cont, al=None, color=GRIS, tam=None, alto=None, antes=0, cada=0):
        for n, (_, t, u) in enumerate(contacto(self.d)):
            p = self.par(cont, al=al, alto=alto, antes=antes if n == 0 else 0, despues=cada)
            self.run(p, t, u, tam=tam or self.f["tam"] - 0.3, color=color)

    def con_foto(self, w, lado, llenar):
        """Texto y foto lado a lado."""
        foto = self.a.foto
        if not foto:
            llenar(self.doc, w)
            return
        fw = foto.w + 20
        t = self.tabla(self.doc, [fw, w - fw] if lado == "izquierda" else [w - fw, fw])
        cf, ct = t.rows[0].cells if lado == "izquierda" else reversed(t.rows[0].cells)
        self.celda(ct, medio=True)
        llenar(ct, w - fw)
        self.poner_foto(cf, "i" if lado == "izquierda" else "d")
        self.limpiar(cf)
        self.limpiar(ct)
        self.cola(self.doc)

    def cabecera(self, w):
        f, tipo, hay = self.f, self.f["cabecera"], bool(contacto(self.d))
        if tipo == "centrada":
            self.nombre(self.doc, w, al="c")
            self.titular(self.doc, f["tam"] + 0.6, al="c", antes=1)
            if hay:
                self.contacto_linea(self.doc, w, "c", antes=1)
        elif tipo == "izquierda":
            self.nombre(self.doc, w)
            self.titular(self.doc, f["tam"] + 1.4)
            if hay:
                self.contacto_linea(self.doc, w)
        elif tipo == "partida":
            wd = min(max([self.a.ancho(t, self.a.n, f["tam"] - 0.7) for _, t, _ in contacto(self.d)] or [0]) + 12, w * 0.42)
            t = self.tabla(self.doc, [w - wd, wd])
            c1, c2 = t.rows[0].cells
            self.nombre(c1, w - wd)
            self.titular(c1, f["tam"] + 1.4)
            self.contacto_pila(c2, "d", tam=f["tam"] - 0.7, alto=f["alto"] - 1.8)
            self.limpiar(c1)
            self.limpiar(c2)
            self.bordes(self.cola(self.doc, 5), bottom=(f["color"], 1.6, 0))
        elif tipo in ("foto_izquierda", "foto_derecha"):
            def llenar(c, wt):
                self.nombre(c, wt)
                self.titular(c, f["tam"] + 1.6)
                if hay and f["contacto"] == "pila" and self.a.foto:
                    self.contacto_pila(c, alto=f["alto"] - 0.8, antes=4)
                elif hay:
                    self.contacto_linea(c, wt, antes=4)
            self.con_foto(w, tipo[5:], llenar)
        elif tipo == "gigante":
            def llenar(c, wt):
                self.nombre(c, wt, color=f["tinta"], inter=1.06)
                self.titular(c, f["tam"] + 4.4, f["color"], antes=3)
                if hay:
                    self.contacto_linea(c, wt, antes=6)
            self.con_foto(w, "derecha", llenar)
        elif tipo == "ficha":
            def llenar(c, wt):
                self.nombre(c, wt)
                self.titular(c, f["tam"] + 1.6)
                for n, (clave, t, u) in enumerate(contacto(self.d)):
                    p = self.par(c, antes=9 if n == 0 else 0)
                    p.paragraph_format.tab_stops.add_tab_stop(self.x.Pt(f["fecha_izq"]))
                    self.run(p, f["et"].get(clave, "Web" if clave == "enlace" else "") + "\t", color=GRIS)
                    self.run(p, t, u, color=f["tinta"])
            self.con_foto(w, "derecha", llenar)

    # ---- secciones
    def titulo(self, cont, txt, w, lateral=False, primero=False):
        f, s, X = self.f, self.f["seccion"], self.x
        aire, tam, col = (0 if primero else f["aire"]), f["sec"], f["color"]
        fuente, neg = (f["titulo"], s != "titular") if s in ("resaltada", "titular") else (f["fuente"], True)
        if lateral:
            col = f["tinta_lat"] if s != "titular" else f["color"]
            tam -= {"titular": 2.5, "resaltada": 1.5}.get(s, 1.2)
        elif s == "resaltada":
            col = f["tinta"]
        p = self.par(cont, estilo="Heading 1", antes=aire, despues=4, alto=tam * 1.25, sigue=True)
        r = self.run(p, txt, fuente=fuente, tam=tam, neg=neg, color=col)
        if s == "resaltada":
            r._r.get_or_add_rPr().append(self.xml("w:shd", val="clear", color="auto", fill=f["acento"].lstrip("#")))
        elif lateral and s != "titular":
            linea = mezclar(f["fondo_lat"], 0.3) if f["fondo_lat"] else f["color"]
            self.bordes(p, bottom=(linea, 0.7, 2))
        elif s == "centrada":
            p.paragraph_format.alignment = X.WD_ALIGN_PARAGRAPH.CENTER
            self.bordes(p, bottom=(f["tinta"], 0.6, 1))
        elif s == "regla":
            self.bordes(p, bottom=(col, 0.7, 2))
        elif s == "regla_arriba":
            self.bordes(p, top=(col, 0.8, 3))
        elif s == "linea_lado":
            p.paragraph_format.tab_stops.add_tab_stop(X.Pt(w), X.WD_TAB_ALIGNMENT.RIGHT, X.WD_TAB_LEADER.LINES)
            self.run(p, "  \t", tam=tam, neg=False, color=col)
        elif s == "barra_corta":
            p.paragraph_format.space_after = X.Pt(0)
            q = self.cola(cont, 3)
            q.paragraph_format.right_indent, q.paragraph_format.space_after = X.Pt(max(w - 26, 0)), X.Pt(5)
            q.paragraph_format.keep_with_next = cont is self.doc
            self.bordes(q, bottom=(f["acento"], 2, 0))
        elif s == "franja":
            p.paragraph_format.left_indent = X.Pt(9)
            p.paragraph_format.line_spacing = X.Pt(tam * 1.6)
            self.bordes(p, left=(col, 3, 6))
            p._p.get_or_add_pPr().insert_element_before(
                self.xml("w:shd", val="clear", color="auto", fill=f["franja"].lstrip("#")),
                "w:tabs", "w:suppressAutoHyphens", "w:spacing", "w:ind", "w:contextualSpacing", "w:jc", "w:outlineLvl", "w:rPr")

    def linea_fecha(self, cont, w, fecha, antes=0, estilo=None, sigue=False, en_celda=False):
        """Párrafo listo para el texto; devuelve (párrafo, función que pone la fecha al final)."""
        f, X = self.f, self.x
        p = self.par(cont, estilo=estilo, antes=antes, sigue=sigue)
        fi = f.get("fecha_izq")
        if fi and not en_celda:
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = X.Pt(fi), X.Pt(-fi)
            p.paragraph_format.tab_stops.add_tab_stop(X.Pt(fi))
            self.run(p, fecha + "\t", neg=False, color=GRIS)
            return p, lambda: None
        if fecha and not en_celda:
            p.paragraph_format.tab_stops.add_tab_stop(X.Pt(w), X.WD_TAB_ALIGNMENT.RIGHT)
            return p, lambda: self.run(p, "\t" + fecha, neg=False, cur=False, color=GRIS)
        return p, lambda: None

    def entrada(self, cont, it, w, primera, org=True, en_celda=False):
        f, X = self.f, self.x
        cargo, lugar, ubic, fe = it["cargo"], it.get("lugar") or "", it.get("ubicacion") or "", fechas(it)
        tec, url = it.get("tecnologias") or [], it.get("enlace")
        antes = 0 if primera or en_celda else f["aire"] * 0.6
        izq = 0 if en_celda else (f.get("fecha_izq") or 0)
        hay_p = bool(it.get("puntos"))
        sitio = ", ".join(x for x in (lugar, ubic) if x)
        if f["entrada"] == "organizacion" and lugar and org:
            p = self.par(cont, estilo="Heading 2", antes=antes, sigue=True)
            self.run(p, lugar, neg=True)
            if ubic:
                p.paragraph_format.tab_stops.add_tab_stop(X.Pt(w), X.WD_TAB_ALIGNMENT.RIGHT)
                self.run(p, "\t" + ubic, neg=False)
            p, fin = self.linea_fecha(cont, w, fe, sigue=hay_p)
            self.run(p, cargo, url, cur=True)
            fin()
        else:
            p, fin = self.linea_fecha(cont, w, fe, antes, "Heading 2", sigue=bool(sitio or hay_p), en_celda=en_celda)
            self.run(p, cargo, url, neg=True, color=f["tinta"])
            if f["entrada"] == "corrida" and sitio and self.a.cabe_corrida(cargo, sitio, fe, w):
                self.run(p, ", " + sitio, neg=False)
                sitio = ""
            if f["entrada"] == "tecnica" and tec:
                self.run(p, "  " + ", ".join(tec), neg=False, color=f["color"])
                tec = []
            fin()
            if sitio:
                self.par(cont, sitio, izq=izq, sigue=hay_p, color=GRIS, cur=f["entrada"] == "tecnica")
        if tec:
            self.par(cont, f'{f["et"]["herramientas"]}: {", ".join(tec)}', izq=izq, sigue=hay_p, color=GRIS, tam=f["tam"] - 0.4)
        for b in it.get("puntos", []):
            p = self.par(cont, b["texto"], "List Bullet", antes=f["aire_punto"], izq=izq + 11)
            p.paragraph_format.first_line_indent = X.Pt(-10)

    def cuerpo(self, cont, s, w):
        """Los items de una sección, sin su título."""
        f = self.f
        if s["tipo"] == "entradas" and f.get("tiempo"):
            fi = f["fecha_izq"]
            t = self.tabla(cont, [fi - 13, w - fi + 13], len(s["items"]))
            for fila, it in zip(t.rows, s["items"]):
                c1, c2 = fila.cells
                abajo = f["aire"] * 0.7 if it is not s["items"][-1] else 0
                self.celda(c1)
                self.celda(c2, margen=(0, 13, abajo, 0), borde_izq=(mezclar(f["color"], 0.45), 1.5))
                self.par(c1, fechas(it) or None, color=GRIS)
                self.entrada(c2, it, w - fi, True, en_celda=True)
                self.limpiar(c1)
                self.limpiar(c2)
            self.cola(cont)
            return
        for n, it in enumerate(s["items"]):
            if s["tipo"] == "entradas":
                self.entrada(cont, it, w, n == 0, lugar_primero(s))
            elif s["tipo"] == "grupos":
                et, fi = it.get("etiqueta"), f.get("fecha_izq")
                p = self.par(cont, despues=f["aire_punto"])
                if fi and et:
                    p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = self.x.Pt(fi), self.x.Pt(-fi)
                    p.paragraph_format.tab_stops.add_tab_stop(self.x.Pt(fi))
                    self.run(p, et + "\t", neg=True)
                elif et:
                    self.run(p, et + ": ", neg=True)
                self.run(p, ", ".join(it["valores"]))
            else:
                p, fin = self.linea_fecha(cont, w, it.get("fecha") or "")
                p.paragraph_format.space_after = self.x.Pt(f["aire_punto"])
                num = f"[{n + 1}] " if f.get("numerar") and es_publicacion(s) else ""
                self.run(p, num + it["texto"])
                fin()

    def principal(self, cont, secciones, w):
        f, r = self.f, self.cv.get("resumen")
        if f["seccion"] == "columna":
            filas = ([(r.get("titulo") or f["et"]["perfil"], None)] if r else []) + [(s["titulo"], s) for s in secciones]
            t = self.tabla(cont, [f["col"], w - f["col"]], len(filas))
            for fila, (tit, s) in zip(t.rows, filas):
                c1, c2 = (self.celda(c, margen=(f["aire"], 0, 0, 0)) for c in fila.cells)
                self.par(c1, tit, "Heading 1", tam=f["sec"], color=f["tinta"], neg=True)
                if s:
                    self.cuerpo(c2, s, w - f["col"])
                else:
                    self.par(c2, r["texto"])
                self.limpiar(c1)
                self.limpiar(c2)
            self.cola(cont)
        else:
            if r:
                self.titulo(cont, r.get("titulo") or f["et"]["perfil"], w)
                mas = 0.6 if f["seccion"] == "titular" else 0
                self.par(cont, r["texto"], tam=f["tam"] + mas, alto=f["alto"] + mas)
            for s in secciones:
                self.titulo(cont, s["titulo"], w)
                self.cuerpo(cont, s, w)
        if self.cv.get("cierre"):
            self.par(cont, self.cv["cierre"], antes=f["aire"] * 1.6)

    def lateral(self, cont, secciones, w, contacto_dentro):
        f, tinta = self.f, self.f["tinta_lat"]
        tam = f["tam"] - 0.2
        if contacto_dentro and contacto(self.d):
            self.titulo(cont, f["et"]["contacto"], w, True)
            for _, t, u in contacto(self.d):
                self.run(self.par(cont, despues=3), t, u, tam=self.a.que_quepa(t, self.a.n, tam, w, 7.5), color=tinta)
        for s in secciones:
            self.titulo(cont, s["titulo"], w, True)
            for it in s["items"]:
                if s["tipo"] == "grupos":
                    if it.get("etiqueta"):
                        self.par(cont, it["etiqueta"], despues=1.5, tam=tam, neg=True, color=tinta, sigue=True)
                    if f["valores"] == "fichas":
                        p = self.par(cont, despues=f["aire"] * 0.5, alto=f["alto"] + 4)
                        for n, v in enumerate(it["valores"]):
                            if n:
                                self.run(p, "  ", tam=tam)
                            r = self.run(p, "\u00a0" + v.replace(" ", "\u00a0") + "\u00a0" if self.a.ancho(v, self.a.n, tam) < w - 12 else v, tam=tam, color=tinta)
                            r._r.get_or_add_rPr().append(self.xml("w:shd", val="clear", color="auto", fill=f["ficha"].lstrip("#")))
                    elif len(it["valores"]) <= 7:
                        for n, v in enumerate(it["valores"]):
                            self.par(cont, v, tam=tam, color=tinta, despues=f["aire"] * 0.5 if n == len(it["valores"]) - 1 else 0)
                    else:
                        self.par(cont, ", ".join(it["valores"]), tam=tam, color=tinta, despues=f["aire"] * 0.5)
                elif s["tipo"] == "lista":
                    self.par(cont, it["texto"], tam=tam, color=tinta, despues=0 if it.get("fecha") else 4)
                    if it.get("fecha"):
                        self.par(cont, it["fecha"], tam=f["tam"] - 1, color=tinta, despues=4)
                else:
                    self.run(self.par(cont), it["cargo"], it.get("enlace"), tam=tam, neg=True, color=tinta)
                    for x in (", ".join(x for x in (it.get("lugar"), it.get("ubicacion")) if x), fechas(it)):
                        if x:
                            self.par(cont, x, tam=tam, color=tinta)
                    for b in it.get("puntos", []):
                        self.par(cont, b["texto"], tam=tam, color=tinta)
                    self.cola(cont, f["aire"] * 0.5)

    # ---- hojas
    def hoja(self, izq, arr, der, aba):
        s, X = self.doc.sections[0], self.x
        s.page_width, s.page_height = X.Pt(self.W), X.Pt(self.H)
        s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = (X.Pt(v) for v in (izq, der, arr, aba))
        s.header_distance = s.footer_distance = X.Pt(0 if arr == 0 else 18)
        return s

    def sangrado(self, arr):
        """Diseños que pintan hasta el borde: margen cero en la primera hoja y aire normal en las demás."""
        s = self.hoja(0, 0, 0, 0)
        s.different_first_page_header_footer = True
        for cab, h in ((s.first_page_header, 1), (s.header, arr)):
            cab.is_linked_to_previous = False
            p = cab.paragraphs[0]
            p.paragraph_format.line_spacing = self.x.Pt(h)
            p.paragraph_format.space_before = p.paragraph_format.space_after = self.x.Pt(0)
        for pie in (s.first_page_footer, s.footer):
            pie.is_linked_to_previous = False
            pie.paragraphs[0].paragraph_format.line_spacing = self.x.Pt(1)

    def barra_de_fondo(self, x, ancho, color):
        """Franja de color detrás del texto, de borde a borde, en todas las hojas. Vive en el encabezado."""
        from PIL import Image
        X, s = self.x, self.doc.sections[0]
        for cab in (s.first_page_header, s.header):
            mem = io.BytesIO()
            Image.new("RGB", (8, 8), color).save(mem, "PNG")
            mem.seek(0)
            en = cab.paragraphs[0].add_run().add_picture(mem, X.Pt(ancho), X.Pt(self.H))._inline
            an = X.OxmlElement("wp:anchor")
            for k, v in dict(distT=0, distB=0, distL=0, distR=0, simplePos=0, relativeHeight=1, behindDoc=1, locked=1,
                             layoutInCell=1, allowOverlap=1).items():
                an.set(k, str(v))
            sp = X.OxmlElement("wp:simplePos")
            sp.set("x", "0")
            sp.set("y", "0")
            an.append(sp)
            for eje, pos in (("H", x), ("V", 0)):
                e = X.OxmlElement(f"wp:position{eje}")
                e.set("relativeFrom", "page")
                o = X.OxmlElement("wp:posOffset")
                o.text = str(int(X.Pt(pos)))
                e.append(o)
                an.append(e)
            hijos = {h.tag.split("}")[1]: h for h in en}
            an.append(hijos["extent"])
            an.append(X.OxmlElement("wp:wrapNone"))
            for k in ("docPr", "cNvGraphicFramePr", "graphic"):
                if k in hijos:
                    an.append(hijos[k])
            en.getparent().replace(en, an)

    def pie(self):
        X, s = self.x, self.doc.sections[0]
        s.different_first_page_header_footer = True
        s.first_page_footer.is_linked_to_previous = s.footer.is_linked_to_previous = False
        p = s.footer.paragraphs[0]
        p.alignment = X.WD_ALIGN_PARAGRAPH.RIGHT
        self.run(p, f"{self.d['nombre']}, {self.f['et']['pagina']} ", tam=8.5, color=GRIS)
        r = self.run(p, "", tam=8.5, color=GRIS)
        for tipo, txt in (("begin", None), (None, "PAGE"), ("end", None)):
            if tipo:
                r._r.append(self.xml("w:fldChar", fldCharType=tipo))
            else:
                i = X.OxmlElement("w:instrText")
                i.text = txt
                r._r.append(i)

    def alto_fila(self, fila, h):
        fila._tr.get_or_add_trPr().append(self.xml("w:trHeight", val=round(h * 20), hRule="atLeast"))

    def armar(self):
        f, doc = self.f, self.doc
        izq, arr, der, aba = f["margen"]
        lado = f.get("lateral")
        lat = [s for s in self.cv["secciones"] if lado and va_al_lado(s)]
        pri = [s for s in self.cv["secciones"] if s not in lat]
        if not lado:
            self.hoja(izq, arr, der, aba)
            w = self.W - izq - der
            self.cabecera(w)
            self.principal(doc, pri, w)
            if f.get("pie"):
                self.pie()
            return
        self.sangrado(arr)
        hay_contacto = f["contacto"] == "lateral" and bool(contacto(self.d))
        if f["cabecera"] == "principal":  # barra de color que baja toda la hoja
            lw = f["ancho_lat"]
            anchos = [lw, self.W - lw] if lado == "izquierda" else [self.W - lw, lw]
            t = self.tabla(doc, anchos)
            self.alto_fila(t.rows[0], self.H - 8)
            self.barra_de_fondo(0 if lado == "izquierda" else self.W - lw, lw, f["fondo_lat"])
            cl, cp = t.rows[0].cells if lado == "izquierda" else reversed(t.rows[0].cells)
            self.celda(cl, f["fondo_lat"], (arr, 24, aba, 18))
            self.celda(cp, None, (arr, izq, aba, der))
            wl, w = lw - 42, self.W - lw - izq - der
            if self.a.foto:
                self.poner_foto(cl, "c")
            self.lateral(cl, lat, wl, hay_contacto)
            self.nombre(cp, w, fuente=f["titulo"], neg=False)
            self.titular(cp, f["tam"] + 2.4, f["acento"], neg=True)
            self.principal(cp, pri, w)
            self.limpiar(cl)
            self.limpiar(cp)
            self.cola(doc)
            return
        foto = self.a.foto
        if f["cabecera"] == "banda":
            fw = foto.w + der + 26 if foto else 0
            t = self.tabla(doc, [self.W - fw, fw] if foto else [self.W])
            c = self.celda(t.rows[0].cells[0], f["color"], (arr - 4, izq, arr - 4, 0 if foto else der), True)
            wt = self.W - izq - (fw if foto else der)
            self.nombre(c, wt, color="#FFFFFF", inter=1.08)
            self.titular(c, f["tam"] + 4, f["acento"], neg=True, antes=3)
            if contacto(self.d):
                self.contacto_linea(c, wt, color="#FFFFFF", antes=8)
            self.limpiar(c)
            if foto:
                c = self.celda(t.rows[0].cells[1], f["color"], (arr - 4, 0, arr - 4, der), True)
                self.poner_foto(c, "d")
                self.limpiar(c)
            self.cola(doc, 12)
            if self.cv.get("cifras") and f.get("cifras"):
                cs = self.cv["cifras"]
                an = (self.W - izq) / len(cs)
                t = self.tabla(doc, [an + izq] + [an] * (len(cs) - 1))
                for n, (c, x) in enumerate(zip(t.rows[0].cells, cs)):
                    self.celda(c, margen=(0, izq if n == 0 else 0, 0, 12))
                    self.par(c, x["numero"], alto=30, fuente=f["titulo"], neg=True, color=f["color"],
                             tam=self.a.que_quepa(x["numero"], self.a.tb, 27, an - 14, 12))
                    self.par(c, x["texto"], tam=f["tam"] - 0.6, alto=f["alto"] - 1.8)
                    self.limpiar(c)
                self.cola(doc, 4)
        else:  # editorial
            partes = partir_nombre(self.d["nombre"])
            wt = self.W - izq - (foto.w + 24 if foto else der)
            tam = min(self.a.que_quepa(p, self.a.tn, f["nombre"], wt - 4) for p in partes)
            alto_b = max(tam * 0.94 * len(partes) + tam * 0.2 + 18 + arr * 1.7, foto.h if foto else 0)
            fw = foto.w * alto_b / foto.h if foto else 0
            t = self.tabla(doc, [self.W - fw, fw] if foto else [self.W])
            c = self.celda(t.rows[0].cells[0], f["acento"], (0, izq, 0, 0), True)
            for x in partes:
                self.nombre(c, wt, tam=tam, texto=x, neg=False, inter=0.98)
            self.titular(c, f["tam"] + 2.6, antes=tam * 0.2)
            self.limpiar(c)
            if foto:
                c = self.celda(t.rows[0].cells[1], f["acento"])
                self.poner_foto(c, "d", alto=alto_b)
                self.limpiar(c)
            self.alto_fila(t.rows[0], alto_b)
            self.cola(doc, 8)
        lw, sep = f["ancho_lat"], 26
        if lado == "izquierda":
            t = self.tabla(doc, [izq + lw + sep, self.W - izq - lw - sep])
            cl, cp = t.rows[0].cells
            self.celda(cl, margen=(0, izq, aba, sep))
            self.celda(cp, margen=(0, 0, aba, der))
        else:
            t = self.tabla(doc, [self.W - der - lw, lw + der])
            cp, cl = t.rows[0].cells
            self.celda(cp, margen=(0, izq, aba, sep))
            self.celda(cl, margen=(0, 0, aba, der))
        self.lateral(cl, lat, lw, hay_contacto)
        self.principal(cp, pri, self.W - izq - der - lw - sep)
        for c in (cl, cp):
            if not c.paragraphs or len(c.paragraphs) > 1:
                self.limpiar(c)
        self.cola(doc)


def generar_docx(cv, destino, base=".", plantilla=None, holgura=0.0):
    from reportlab.lib.pagesizes import A4, letter
    f = ficha(cv, plantilla, holgura)
    w = Word(cv, f, base, A4 if cv.get("papel", "A4") == "A4" else letter)
    w.armar()
    guardar(w, cv, destino, f"CV - {cv['datos']['nombre']}")


def guardar(w, cv, destino, titulo):
    cp = w.doc.core_properties
    cp.title, cp.author, cp.subject = titulo, cv["datos"]["nombre"], cv["datos"].get("titular") or ""
    cp.comments, cp.language = "", cv.get("idioma", "es")
    mem = io.BytesIO()
    w.doc.save(mem)
    incrustar(mem, destino, w.usadas, w.f["suplente"])


def incrustar(mem, destino, familias, suplente):
    """Mete las letras en el .docx, ofuscadas como pide el estándar (ECMA-376, parte 4)."""
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    fuentes, rels, partes = [], [], []
    for fam in sorted(familias):
        cuerpo = f'<w:altName w:val="{suplente}"/>'
        for corte, eti in (("Regular", "embedRegular"), ("Bold", "embedBold"), ("Italic", "embedItalic"), ("BoldItalic", "embedBoldItalic")):
            arch = FUENTES / f"{fam.replace(' ', '')}-{corte}.ttf"
            if not arch.is_file():
                continue
            guia, n = str(uuid.uuid5(uuid.NAMESPACE_URL, f"chamba-cv/{arch.name}")).upper(), len(rels) + 1
            clave, datos = bytes.fromhex(guia.replace("-", ""))[::-1], bytearray(arch.read_bytes())
            for i in range(32):
                datos[i] ^= clave[i % 16]
            partes.append((f"word/fonts/font{n}.odttf", bytes(datos)))
            rels.append(f'<Relationship Id="rId{n}" Type="{R}/font" Target="fonts/font{n}.odttf"/>')
            cuerpo += f'<w:{eti} r:id="rId{n}" w:fontKey="{{{guia}}}"/>'
        fuentes.append(f'<w:font w:name="{fam}">{cuerpo}</w:font>')
    tabla = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:fonts '
             'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
             f'xmlns:r="{R}">{"".join(fuentes)}</w:fonts>')
    cabeza = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    with zipfile.ZipFile(mem) as ent, zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as sal:
        for i in ent.infolist():
            datos = ent.read(i)
            if i.filename in ("word/fontTable.xml", "word/_rels/fontTable.xml.rels"):
                continue
            if i.filename == "[Content_Types].xml":
                t = datos.decode("utf-8")
                t = t.replace("<Default ", '<Default Extension="odttf" ContentType="application/vnd.openxmlformats-officedocument.obfuscatedFont"/><Default ', 1)
                if "/word/fontTable.xml" not in t:
                    t = t.replace("</Types>", '<Override PartName="/word/fontTable.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"/></Types>')
                datos = t.encode("utf-8")
            elif i.filename == "word/_rels/document.xml.rels" and b"fontTable.xml" not in datos:
                datos = datos.replace(b"</Relationships>", f'<Relationship Id="rIdFuentes" Type="{R}/fontTable" Target="fontTable.xml"/></Relationships>'.encode())
            elif i.filename == "word/settings.xml" and b"embedTrueTypeFonts" not in datos:
                t = datos.decode("utf-8")
                t = re.sub(r"<w:zoom(?![^>]*w:percent)", '<w:zoom w:percent="100"', t)  # le falta a la base de python-docx
                # El orden importa: va después de view/zoom y antes del resto.
                m = re.search(r"<w:zoom[^>]*/>|<w:view [^>]*/>", t) or re.search(r"<w:settings[^>]*>", t)
                datos = (t[:m.end()] + "<w:embedTrueTypeFonts/>" + t[m.end():]).encode("utf-8")
            sal.writestr(i.filename, datos)
        sal.writestr("word/fontTable.xml", tabla)
        sal.writestr("word/_rels/fontTable.xml.rels", f'{cabeza}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{"".join(rels)}</Relationships>')
        for nombre, datos in partes:
            sal.writestr(nombre, datos)
