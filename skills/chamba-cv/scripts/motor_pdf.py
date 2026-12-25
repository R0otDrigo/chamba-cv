"""Dibuja el CV en PDF.

El motor coloca cada caja a mano en vez de usar los flujos de reportlab. Así decide el orden en que el texto
entra al archivo: encabezado, contacto, columna principal completa y luego la columna angosta. Los lectores de CV
siguen ese orden, y por eso un diseño de dos columnas se lee tan limpio como uno de una.
"""
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from comun import ErrorCV, contacto, fechas, textos
from foto import abrir, leer_config, recortar
from plantillas import es_publicacion, etiquetas, ficha, lugar_primero, marcas, va_al_lado

FUENTES = Path(__file__).resolve().parent.parent / "assets" / "fonts"
GRIS = "#55585E"
_registradas = {}


def _rl():
    try:
        import reportlab.lib.colors as col
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import Paragraph
    except ImportError as err:
        raise ErrorCV(f"No se pudo cargar reportlab ({str(err).splitlines()[0]}). "
                      "Usa Python 3.10 o superior e instala: pip install -r requirements.txt")
    return dict(HexColor=col.HexColor, C=TA_CENTER, L=TA_LEFT, R=TA_RIGHT, Estilo=ParagraphStyle, pm=pdfmetrics,
                TTFont=TTFont, Parrafo=Paragraph)


def familia(nombre):
    """Registra una familia y devuelve (normal, negrita, cursiva). Si falta un corte usa el más cercano."""
    if nombre in _registradas:
        return _registradas[nombre]
    rl, base, cortes = _rl(), nombre.replace(" ", ""), {}
    for corte in ("Regular", "Bold", "Italic", "BoldItalic"):
        arch = FUENTES / f"{base}-{corte}.ttf"
        if arch.is_file():
            cortes[corte] = f"{base}-{corte}"
            rl["pm"].registerFont(rl["TTFont"](cortes[corte], str(arch)))
    if not cortes:
        raise ErrorCV(f"Falta la letra {nombre} en {FUENTES}")
    n = cortes.get("Regular") or cortes["Bold"]
    b = cortes.get("Bold") or n
    i = cortes.get("Italic") or n
    rl["pm"].registerFontFamily(n, normal=n, bold=b, italic=i, boldItalic=cortes.get("BoldItalic") or b)
    _registradas[nombre] = (n, b, i)
    return _registradas[nombre]


def revisar_glifos(grupos, de="del CV"):
    """grupos: [(letra, textos)]. Los exponentes no cuentan: si la letra no los trae, los dibuja «exponentes»."""
    rl, faltan = _rl(), set()
    for letra, ts in grupos:
        mapa = rl["pm"].getFont(letra).face.charToGlyph
        faltan |= {c for x in ts for c in x if not c.isspace() and c not in EXPONENTES and ord(c) not in mapa}
    faltan = sorted(faltan)
    if faltan:
        raise ErrorCV(f"Estos caracteres no existen en la letra {de} y saldrían como cuadros: "
                      + " ".join(f"{c} (U+{ord(c):04X})" for c in faltan)
                      + "\nQuítalos o cámbialos (los emojis e iconos no van aquí).")


# ------------------------------------------------------------ cajas

def unir(t):
    """Espacios duros para que «S/ 38», «18 %» o «24 000» no se partan entre dos líneas."""
    t = re.sub(r"(S/|US\$|\$|€|£|n\.º|N\.°) (?=\d)", "\\1\u00a0", t)
    t = re.sub(r"(?<=\d) (?=(%|€|m²|m³|km|kg|h)(?!\w))", "\u00a0", t)
    return re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u00a0", t)


EXPONENTES = {"¹": "1", "²": "2", "³": "3"}


def exponentes(t, estilo):
    """«120 m²» con una letra que no trae el «²»: un 2 pequeño y elevado. Al copiar el texto sale «m2»."""
    cortes = next((c for c in _registradas.values() if estilo.fontName in c), (estilo.fontName,))
    mapas = [_rl()["pm"].getFont(x).face.charToGlyph for x in cortes]
    for signo, n in EXPONENTES.items():
        if signo in t and any(ord(signo) not in m for m in mapas):
            t = t.replace(signo, f'<super rise="{estilo.fontSize * 0.36:.1f}" size="{estilo.fontSize * 0.62:.1f}">{n}</super>')
    return t


class Par:
    """Un párrafo."""

    def __init__(self, texto, estilo, vineta=None):
        self.p = _rl()["Parrafo"](exponentes(unir(texto), estilo), estilo, bulletText=vineta) if texto.strip() else None

    def alto(self, w):
        if not self.p:
            return 0
        self.h = self.p.wrap(w, 1e6)[1]
        return self.h

    def dibujar(self, c, x, y, w):
        if self.p:
            self.alto(w)
            self.p.drawOn(c, x, y - self.h)


class Punto:
    """Un punto de lista: la viñeta y el texto siempre alineados, con cualquier letra."""

    def __init__(self, texto, estilo, color):
        p = texto.rsplit(" ", 1)
        if len(p) == 2 and len(p[1]) <= 4:  # que no quede una palabrita sola en la última línea
            texto = "\u00a0".join(p)
        self.par, self.e, self.color = Par(texto, estilo), estilo, color

    def alto(self, w):
        return self.par.alto(w - 11)

    def dibujar(self, c, x, y, w):
        c.setFont(self.e.fontName, self.e.fontSize)
        c.setFillColor(self.color)
        c.drawString(x + 1, y - self.e.fontSize, "•")  # reportlab pone la primera línea base a un «fontSize» del borde
        self.par.dibujar(c, x + 11, y, w - 11)


class Esp:
    """Espacio en blanco."""

    def __init__(self, h):
        self.h = h

    def alto(self, w):
        return self.h

    def dibujar(self, c, x, y, w):
        pass


class Regla:
    def __init__(self, color, grosor=0.7, antes=2, despues=4, largo=None):
        self.color, self.grosor, self.antes, self.despues, self.largo = color, grosor, antes, despues, largo

    def alto(self, w):
        return self.antes + self.grosor + self.despues

    def dibujar(self, c, x, y, w):
        c.setFillColor(self.color)
        c.rect(x, y - self.antes - self.grosor, self.largo or w, self.grosor, stroke=0, fill=1)


class Pila:
    """Cajas una debajo de otra."""

    def __init__(self, cajas):
        self.cajas = cajas

    def alto(self, w):
        return sum(k.alto(w) for k in self.cajas)

    def dibujar(self, c, x, y, w):
        for k in self.cajas:
            k.dibujar(c, x, y, w)
            y -= k.alto(w)


class Fila:
    """Cajas lado a lado. Cada una es (caja, ancho); un ancho None toma lo que sobra."""

    def __init__(self, celdas, medio=False):
        self.celdas, self.medio = celdas, medio

    def anchos(self, w):
        libre = w - sum(a for _, a in self.celdas if a is not None)
        return [libre if a is None else a for _, a in self.celdas]

    def alto(self, w):
        return max(k.alto(a) for (k, _), a in zip(self.celdas, self.anchos(w)))

    def dibujar(self, c, x, y, w):
        total = self.alto(w)
        for (k, _), a in zip(self.celdas, self.anchos(w)):
            k.dibujar(c, x, y - ((total - k.alto(a)) / 2 if self.medio else 0), a)
            x += a


class Sangria:
    def __init__(self, caja, izq):
        self.caja, self.izq = caja, izq

    def alto(self, w):
        return self.caja.alto(w - self.izq)

    def dibujar(self, c, x, y, w):
        self.caja.dibujar(c, x + self.izq, y, w - self.izq)


class Tiempo:
    """La línea de tiempo: raya vertical que acompaña a la caja, con un punto si empieza una etapa."""

    def __init__(self, caja, x, color, suave, punto=False, desde=0):
        self.caja, self.x, self.color, self.suave, self.punto, self.desde = caja, x, color, suave, punto, desde

    def alto(self, w):
        return self.caja.alto(w)

    def dibujar(self, c, x, y, w):
        h = self.alto(w)
        c.setFillColor(self.suave)
        c.rect(x + self.x - 0.6, y - h, 1.2, h - (self.desde if self.punto == "primero" else 0), stroke=0, fill=1)
        if self.punto:
            c.setFillColor(self.color)
            c.circle(x + self.x, y - self.desde, 3.4, stroke=0, fill=1)
        self.caja.dibujar(c, x, y, w)


class Fichas:
    """Habilidades como etiquetas redondeadas. Siguen siendo texto normal."""

    def __init__(self, valores, fuente, tam, tinta, fondo):
        self.valores, self.fuente, self.tam, self.tinta, self.fondo = valores, fuente, tam, tinta, fondo

    def _filas(self, w):
        ancho = _rl()["pm"].stringWidth
        filas, x = [[]], 0
        for v in self.valores:
            tam = self.tam
            while ancho(v, self.fuente, tam) + 14 > w and tam > 6:
                tam -= 0.2
            a = ancho(v, self.fuente, tam) + 14
            if x + a > w and filas[-1]:
                filas.append([])
                x = 0
            filas[-1].append((v, x, a, tam))
            x += a + 4
        return filas

    def alto(self, w):
        return len(self._filas(w)) * (self.tam + 11)

    def dibujar(self, c, x, y, w):
        paso = self.tam + 11
        for n, fila in enumerate(self._filas(w)):
            base = y - n * paso
            for v, dx, a, tam in fila:
                c.setFillColor(self.fondo)
                c.roundRect(x + dx, base - self.tam - 7.4, a, self.tam + 7.4, 4, stroke=0, fill=1)
                c.setFillColor(self.tinta)
                c.setFont(self.fuente, tam)
                c.drawString(x + dx + 7, base - self.tam - 2.2, v)


class Foto:
    def __init__(self, img, forma, w, h, marco=None, anillo=None):
        self.img, self.forma, self.w, self.h, self.marco, self.anillo = img, forma, w, h, marco, anillo

    def alto(self, w):
        return self.h

    def dibujar(self, c, x, y, w, centrar=False):
        from reportlab.lib.utils import ImageReader
        c.saveState()
        p = c.beginPath()
        if self.forma == "circulo":
            p.circle(x + self.w / 2, y - self.h / 2, self.w / 2)
        elif self.forma == "redondeado":
            p.roundRect(x, y - self.h, self.w, self.h, self.w * 0.13)
        else:
            p.rect(x, y - self.h, self.w, self.h)
        c.clipPath(p, stroke=0, fill=0)
        c.drawImage(ImageReader(self.img), x, y - self.h, self.w, self.h)
        c.restoreState()
        if self.marco:
            c.setStrokeColor(self.marco)
            c.setLineWidth(0.8)
            c.rect(x - 3, y - self.h - 3, self.w + 6, self.h + 6, stroke=1, fill=0)
        if self.anillo:
            c.setStrokeColor(self.anillo)
            c.setLineWidth(1.6)
            c.circle(x + self.w / 2, y - self.h / 2, self.w / 2 + 4, stroke=1, fill=0)


# ------------------------------------------------------------ armado

class Armador:
    def __init__(self, cv, f, base):
        self.cv, self.f, self.rl = cv, f, _rl()
        self.d = cv["datos"]
        self.n, self.b, self.i = familia(f["fuente"])
        self.tn, self.tb, self.ti = familia(f["titulo"])
        self.col = self.rl["HexColor"]
        self.color, self.acento, self.tinta = self.col(f["color"]), self.col(f["acento"]), self.col(f["tinta"])
        self.gris = self.col(GRIS)
        if f.get("fecha_izq"):
            largo = max([self.ancho(x, self.n, f["tam"]) for x in marcas(cv)] + [self.ancho(x, self.b, f["tam"]) for x in etiquetas(cv, f)] + [0])
            f["fecha_izq"] = max(f["fecha_izq"], min(160, largo + (26 if f.get("tiempo") else 14)))
        self.foto = None
        conf = leer_config(self.d) if f["foto"] != "no" else None
        if conf:
            arch, centro, zoom = conf
            forma = f["forma"]
            img = recortar(abrir(Path(base) / arch), forma, centro, zoom)
            mem = io.BytesIO()
            img.save(mem, "JPEG", quality=90)
            mem.seek(0)
            h = f["lado"]
            prop = img.width / img.height
            w = h * prop if forma in ("retrato", "alto") else h
            self.foto = Foto(mem, forma, w, h, self.color if f.get("marco") else None,
                             self.acento if f["nombre_formato"] == "ejecutivo" else None)

    # ---- estilos
    def ps(self, **kw):
        f = self.f
        base = dict(name="x", fontName=self.n, fontSize=f["tam"], leading=f["alto"], textColor=self.tinta,
                    linkUnderline=0)
        base.update(kw)
        return self.rl["Estilo"](**base)

    def ancho(self, t, fuente, tam):
        return self.rl["pm"].stringWidth(t, fuente, tam)

    def que_quepa(self, t, fuente, tam, w, minimo=14):
        """El mayor tamaño, hasta «tam», con el que el texto entra en una línea."""
        a = self.ancho(t, fuente, tam)
        return max(minimo, tam * w / a) if a > w else tam

    @staticmethod
    def liga(t, url, color=None):
        if not url:
            return escape(t)
        c = f' color="{color}"' if color else ""
        return f"<a href={quoteattr(url)}{c}>{escape(t)}</a>"

    # ---- contacto
    def lineas_contacto(self, w, tam=None):
        """Reparte los datos en líneas completas, sin separadores colgando al final."""
        f, tam = self.f, tam or self.f["tam"] - 0.4
        sep = self.ancho(self.separador(), self.n, tam)
        lineas, usado = [[]], 0
        for dato in contacto(self.d):
            a = self.ancho(dato[1], self.n, tam)
            if lineas[-1] and usado + sep + a > w - 2:
                lineas.append([])
                usado = 0
            usado += a + (sep if lineas[-1] else 0)
            lineas[-1].append(dato)
        return lineas

    def separador(self):
        s = self.f.get("separador", "|")
        return "\u00a0" * 4 if not s.strip() else f"\u00a0\u00a0{s}\u00a0\u00a0"

    def contacto_linea(self, al, color=None, tam=None, w=400):
        col = color or GRIS
        est = self.ps(fontSize=tam or self.f["tam"] - 0.4, textColor=self.col(col), alignment=al)
        return Pila([Par(self.separador().join(self.liga(x.replace(" ", "\u00a0"), u, col) for _, x, u in lin), est)
                     for lin in self.lineas_contacto(w, tam)])

    def contacto_pila(self, al, color=None, tam=None, etiquetas=False, alto=None):
        f, col = self.f, color or GRIS
        cajas = []
        for _, t, u in contacto(self.d):
            st = self.ps(fontSize=tam or f["tam"] - 0.3, leading=alto or f["alto"] - 0.4, textColor=self.col(col), alignment=al)
            cajas.append(Par(self.liga(t, u, col), st))
        return Pila(cajas)

    # ---- encabezados: devuelven una caja; los que pintan fondo lo hacen en Lienzo
    def titular(self, tam, color=None, al=None, fuente=None):
        if not self.d.get("titular"):
            return []
        return [Par(escape(self.d["titular"]), self.ps(fontName=fuente or self.n, fontSize=tam, leading=tam * 1.3,
                                                        textColor=color or self.tinta, alignment=al or self.rl["L"]))]

    def nombre(self, w, tam=None, color=None, al=None, fuente=None, inter=1.12):
        fu = fuente or self.tb
        tam = self.que_quepa(self.d["nombre"], fu, tam or self.f["nombre"], w)
        return Par(escape(self.d["nombre"]), self.ps(fontName=fu, fontSize=tam, leading=tam * inter,
                                                      textColor=color or self.color, alignment=al or self.rl["L"]))

    def cabecera(self, w):
        f, L, C, R = self.f, self.rl["L"], self.rl["C"], self.rl["R"]
        tipo, hay = f["cabecera"], bool(contacto(self.d))
        if tipo == "centrada":
            return Pila([self.nombre(w, al=C), Esp(1.5), *self.titular(f["tam"] + 0.6, al=C), Esp(1),
                         *([self.contacto_linea(C, w=w)] if hay else [])])
        if tipo == "izquierda":
            return Pila([self.nombre(w), Esp(2.5), *self.titular(f["tam"] + 1.4), Esp(3),
                         *([self.contacto_linea(L, w=w)] if hay else [])])
        if tipo == "partida":
            der = self.contacto_pila(R, tam=f["tam"] - 0.7, alto=f["alto"] - 1.8) if hay else Esp(0)
            wd = max([self.ancho(t, self.n, f["tam"] - 0.7) for _, t, _ in contacto(self.d)] or [0]) + 8
            wd = min(wd, w * 0.42)
            return Pila([Fila([(Pila([self.nombre(w - wd), Esp(3), *self.titular(f["tam"] + 1.4)]), None), (der, wd)]),
                         Regla(self.color, 1.6, 8, 0)])
        if tipo in ("foto_izquierda", "foto_derecha"):
            fw = self.foto.w + 18 if self.foto else 0
            datos = Esp(0)
            if hay:
                pila = f["contacto"] == "pila" and self.foto
                datos = self.contacto_pila(L, alto=f["alto"] - 0.8) if pila else self.contacto_linea(L, w=w - fw)
            texto = Pila([self.nombre(w - fw), Esp(3), *self.titular(f["tam"] + 1.6), Esp(4), datos])
            if not self.foto:
                return texto
            celdas = [(self.foto, fw), (texto, None)] if tipo == "foto_izquierda" else \
                [(texto, None), (Sangria(self.foto, 18), fw)]
            return Pila([Esp(3 if self.foto.marco else 0), Fila(celdas, medio=True), Esp(3 if self.foto.marco else 0)])
        if tipo == "gigante":
            fw = self.foto.w + 20 if self.foto else 0
            texto = Pila([self.nombre(w - fw, color=self.tinta, inter=1.04), Esp(3),
                          *self.titular(f["tam"] + 4.4, self.color), Esp(7), *([self.contacto_linea(L, w=w - fw)] if hay else [])])
            return Fila([(texto, None), (Sangria(self.foto, 20), fw)]) if self.foto else texto
        if tipo == "ficha":
            fw = self.foto.w + 20 if self.foto else 0
            et, filas = f["et"], []
            for clave, t, u in contacto(self.d):
                rot = et.get(clave, "Web" if clave == "enlace" else "")
                filas.append(Fila([(Par(escape(rot), self.ps(textColor=self.gris)), f["fecha_izq"]),
                                   (Par(self.liga(t, u, f["tinta"]), self.ps()), None)]))
            texto = Pila([self.nombre(w - fw), Esp(3), *self.titular(f["tam"] + 1.6), Esp(9), *filas])
            return Fila([(texto, None), (Sangria(self.foto, 20), fw)]) if self.foto else texto
        if tipo == "principal":  # el nombre va sobre la columna principal; el contacto, en la barra
            return Pila([self.nombre(w, fuente=self.tn), Esp(2),
                         *self.titular(f["tam"] + 2.4, self.acento, fuente=self.b)])
        raise AssertionError(tipo)

    # ---- secciones
    def titulo(self, txt, w, primero=False):
        f, s = self.f, self.f["seccion"]
        aire = Esp(f["aire"])
        base = dict(fontName=self.b, fontSize=f["sec"], leading=f["sec"] * 1.2, textColor=self.color)
        if s == "centrada":
            return [aire, Par(escape(txt), self.ps(**{**base, "alignment": self.rl["C"]})), Regla(self.tinta, 0.6, 1.5, 3.5)]
        if s == "regla":
            return [aire, Par(escape(txt), self.ps(**base)), Regla(self.color, 0.7, 2.5, 5)]
        if s == "regla_arriba":
            return [aire, Regla(self.color, 0.8, 0, 4), Par(escape(txt), self.ps(**base)), Esp(3)]
        if s == "linea_lado":
            a = self.ancho(txt, self.b, f["sec"]) + 9
            linea = Pila([Esp(f["sec"] * 0.62), Regla(self.color, 0.7, 0, 0)])
            return [aire, Fila([(Par(escape(txt), self.ps(**base)), a), (linea, None)]), Esp(3)]
        if s == "barra_corta":
            return [aire, Par(escape(txt), self.ps(**base)), Regla(self.acento, 2, 3, 6, 26)]
        if s == "simple":
            return [aire, Par(escape(txt), self.ps(**base)), Esp(5)]
        if s == "franja":
            return [aire, Franja(Par(escape(txt), self.ps(**base)), self.col(f["franja"]), self.color), Esp(5)]
        if s == "resaltada":
            est = self.ps(**{**base, "fontName": self.tb, "textColor": self.tinta})
            return [aire, Resalte(Par(escape(txt), est), self.acento, self.ancho(txt, self.tb, f["sec"])), Esp(5)]
        if s == "titular":
            return [aire, Par(escape(txt), self.ps(**{**base, "fontName": self.tn})), Esp(3)]
        raise AssertionError(s)

    def con_fecha(self, caja, fecha):
        """Pone la fecha a la derecha, o en su columna de la izquierda si el formato la tiene."""
        f = self.f
        if f.get("fecha_izq"):
            return Fila([(Par(escape(fecha), self.ps(textColor=self.gris)), f["fecha_izq"]), (caja, None)])
        if not fecha:
            return caja
        a = self.ancho(fecha, self.n, f["tam"]) + 12
        return Fila([(caja, None), (Par(escape(fecha), self.ps(textColor=self.gris, alignment=self.rl["R"])), a)])

    def entrada(self, it, primera, org_primero=True, ancho=400):
        """Bloques de un trabajo, proyecto o estudio."""
        f = self.f
        cargo, lugar, ubic, fe = it["cargo"], it.get("lugar") or "", it.get("ubicacion") or "", fechas(it)
        tec = it.get("tecnologias") or []

        def lig(t, neg=True):
            t = self.liga(t, it.get("enlace"), f["tinta"] if it.get("enlace") else None)
            return f"<b>{t}</b>" if neg else t

        cab, sitio = [], ", ".join(x for x in (lugar, ubic) if x)
        if f["entrada"] == "organizacion" and lugar and org_primero:
            der = Par(escape(ubic), self.ps(alignment=self.rl["R"]))
            wd = self.ancho(ubic, self.n, f["tam"]) + 12 if ubic else 0
            cab.append(Fila([(Par(f"<b>{escape(lugar)}</b>", self.ps()), None), (der, wd)]))
            cab.append(self.con_fecha(Par(f"<i>{lig(cargo, False)}</i>", self.ps()), fe))
        elif f["entrada"] == "corrida" and self.cabe_corrida(cargo, sitio, fe, ancho):
            cab.append(self.con_fecha(Par(lig(cargo) + (f", {escape(sitio)}" if sitio else ""), self.ps()), fe))
        elif f["entrada"] == "tecnica":
            extra = f'<font color="{f["color"]}"> &nbsp;{escape(", ".join(tec))}</font>' if tec else ""
            tec = []
            cab.append(self.con_fecha(Par(lig(cargo) + extra, self.ps()), fe))
            if sitio:
                cab.append(Par(f"<i>{escape(sitio)}</i>", self.ps(textColor=self.gris)))
        else:
            lin = [Par(lig(cargo), self.ps())]
            if sitio:
                lin.append(Par(escape(sitio), self.ps(textColor=self.gris)))
            cab.append(self.con_fecha(Pila(lin), fe))
        izq = f.get("fecha_izq") or 0
        if tec:
            cab.append(Sangria(Par(f'{f["et"]["herramientas"]}: {escape(", ".join(tec))}',
                                   self.ps(textColor=self.gris, fontSize=f["tam"] - 0.4)), izq))
        puntos = [Pila([Esp(f["aire_punto"]), Sangria(Punto(escape(b["texto"]), self.ps(), self.tinta), izq)])
                  for b in it.get("puntos", [])]
        bloques = [cab + puntos[:1]] + [[p] for p in puntos[1:]]
        if f.get("tiempo"):
            x, suave = f["fecha_izq"] - 13, self.col(mezclar(f["color"], 0.72))
            sep = [] if primera else [Tiempo(Esp(f["aire"] * 0.75), x, self.color, suave)]
            desde = f["alto"] * 0.52
            nuevos = []
            for n, bl in enumerate(bloques):
                nuevos.append([Tiempo(k, x, self.color, suave, ("primero" if primera else True) if n == 0 and m == 0 else False, desde)
                               for m, k in enumerate(bl)])
            nuevos[0] = sep + nuevos[0]
            return nuevos
        if not primera:
            bloques[0].insert(0, Esp(f["aire"] * 0.6))
        return bloques

    def cabe_corrida(self, cargo, sitio, fecha, w):
        """¿Entran cargo, lugar y fecha en una línea? Si no, el lugar baja a la siguiente."""
        t = self.f["tam"]
        return self.ancho(cargo, self.b, t) + self.ancho(", " + sitio, self.n, t) + self.ancho(fecha, self.n, t) + 24 <= w

    def seccion(self, s, w):
        f = self.f
        bloques = []
        for n, it in enumerate(s["items"]):
            if s["tipo"] == "entradas":
                bloques += self.entrada(it, n == 0, lugar_primero(s), w)
            elif s["tipo"] == "grupos":
                vals, et = escape(", ".join(it["valores"])), it.get("etiqueta")
                if f.get("fecha_izq") and et:
                    caja = Fila([(Par(f"<b>{escape(et)}</b>", self.ps()), f["fecha_izq"]), (Par(vals, self.ps()), None)])
                else:
                    caja = Par((f"<b>{escape(et)}:</b> " if et else "") + vals, self.ps())
                bloques.append([caja, Esp(f["aire_punto"])])
            else:
                num = f"[{n + 1}] " if f.get("numerar") and es_publicacion(s) else ""
                bloques.append([self.con_fecha(Par(num + escape(it["texto"]), self.ps()), it.get("fecha") or ""),
                                Esp(f["aire_punto"])])
        if f["seccion"] == "columna":
            col = f["col"]
            tit = Par(escape(s["titulo"]), self.ps(fontName=self.b, fontSize=f["sec"]))
            bloques = [[Sangria(k, col) for k in bl] for bl in bloques]
            primero = Pila([k.caja for k in bloques[0]])
            bloques[0] = [Esp(f["aire"]), Fila([(tit, col), (primero, None)])]
            return bloques
        bloques[0] = self.titulo(s["titulo"], w) + bloques[0]
        return bloques

    def resumen(self, w):
        r = self.cv.get("resumen")
        if not r:
            return []
        tit = r.get("titulo") or self.f["et"]["perfil"]
        est = self.ps(fontSize=self.f["tam"] + (0.6 if self.f["seccion"] == "titular" else 0),
                      leading=self.f["alto"] + (0.8 if self.f["seccion"] == "titular" else 0))
        if self.f["seccion"] == "columna":
            return [[Esp(self.f["aire"]), Fila([(Par(escape(tit), self.ps(fontName=self.b, fontSize=self.f["sec"])), self.f["col"]),
                                                (Par(escape(r["texto"]), est), None)])]]
        return [self.titulo(tit, w) + [Par(escape(r["texto"]), est)]]

    def cifras(self, w):
        cs = self.cv.get("cifras")
        if not cs or not self.f.get("cifras"):
            return None
        an = w / len(cs)
        celdas = []
        for c in cs:
            tam = self.que_quepa(c["numero"], self.tb, 27, an - 14, 12)
            celdas.append((Pila([Par(escape(c["numero"]), self.ps(fontName=self.tb, fontSize=tam, leading=29, textColor=self.color,
                                                                  rightIndent=10)), Esp(2.5),
                                 Par(escape(c["texto"]), self.ps(fontSize=self.f["tam"] - 0.6, leading=self.f["alto"] - 1.8,
                                                                 rightIndent=12))]), an))
        return Fila(celdas)

    def lateral(self, secciones, w):
        """Bloques de la columna angosta: contacto y habilidades."""
        f, tinta = self.f, self.col(self.f["tinta_lat"])
        fondo = bool(f["fondo_lat"])

        def tit(t):
            if f["seccion"] == "titular":
                return [Esp(f["aire"]), Par(escape(t), self.ps(fontName=self.tn, fontSize=f["sec"] - 2.5, leading=f["sec"], textColor=self.color)), Esp(3)]
            if f["seccion"] == "resaltada":
                est = self.ps(fontName=self.tb, fontSize=f["sec"] - 1.5, leading=f["sec"] * 1.1, textColor=tinta)
                return [Esp(f["aire"]), Resalte(Par(escape(t), est), self.acento, self.ancho(t, self.tb, f["sec"] - 1.5)), Esp(5)]
            linea = self.col(mezclar(f["fondo_lat"], 0.3)) if fondo else self.color
            return [Esp(f["aire"] + 2), Par(escape(t), self.ps(fontName=self.b, fontSize=f["sec"] - 1.2, leading=f["sec"] * 1.15, textColor=tinta)),
                    Regla(linea, 0.7, 3, 6)]

        est = self.ps(textColor=tinta, fontSize=f["tam"] - 0.2)
        contacto_b = []
        if f["contacto"] == "lateral" and contacto(self.d):
            contacto_b = [tit(f["et"]["contacto"]) + [k for _, t, u in contacto(self.d)
                                                      for k in (Par(self.liga(t, u, f["tinta_lat"]),
                                                                    self.ps(textColor=tinta, wordWrap="LTR", fontSize=self.que_quepa(t, self.n, f["tam"] - 0.2, w, 7.6))),
                                                                Esp(3))]]
        bloques = []
        for s in secciones:
            bl = []
            for it in s["items"]:
                if s["tipo"] == "grupos":
                    c = []
                    if it.get("etiqueta"):
                        c += [Par(f"<b>{escape(it['etiqueta'])}</b>", est), Esp(1.5 if f["valores"] == "lineas" else 3)]
                    if f["valores"] == "fichas":
                        cortos = [v for v in it["valores"] if self.ancho(v, self.n, f["tam"] - 0.7) + 14 <= w]
                        if cortos:
                            c.append(Fichas(cortos, self.n, f["tam"] - 0.7, tinta, self.col(f["ficha"])))
                        c += [Par(escape(v), est) for v in it["valores"] if v not in cortos]
                    elif len(it["valores"]) <= 7:
                        c += [Par(escape(v), est) for v in it["valores"]]
                    else:
                        c.append(Par(escape(", ".join(it["valores"])), est))
                    bl.append(c + [Esp(f["aire"] * 0.5)])
                elif s["tipo"] == "lista":
                    fe = f"<br/><font size={f['tam'] - 1:.1f}>{escape(it['fecha'])}</font>" if it.get("fecha") else ""
                    bl.append([Par(escape(it["texto"]) + fe, est), Esp(4)])
                else:
                    sitio = ", ".join(x for x in (it.get("lugar"), it.get("ubicacion")) if x)
                    c = [Par(f"<b>{self.liga(it['cargo'], it.get('enlace'), f['tinta_lat'])}</b>", est)]
                    if sitio:
                        c.append(Par(escape(sitio), est))
                    if fechas(it):
                        c.append(Par(escape(fechas(it)), self.ps(textColor=tinta, fontSize=f["tam"] - 1)))
                    c += [Par(escape(b["texto"]), est) for b in it.get("puntos", [])]
                    bl.append(c + [Esp(f["aire"] * 0.5)])
            bl[0] = tit(s["titulo"]) + bl[0]
            bloques += bl
        return contacto_b, bloques


class Franja:
    def __init__(self, caja, fondo, color):
        self.caja, self.fondo, self.color = caja, fondo, color

    def alto(self, w):
        return self.caja.alto(w - 16) + 6

    def dibujar(self, c, x, y, w):
        h = self.alto(w)
        c.setFillColor(self.fondo)
        c.rect(x, y - h, w, h, stroke=0, fill=1)
        c.setFillColor(self.color)
        c.rect(x, y - h, 3, h, stroke=0, fill=1)
        self.caja.dibujar(c, x + 10, y - 2.4, w - 16)


class Resalte:
    """Título con un trazo de resaltador detrás."""

    def __init__(self, caja, color, ancho):
        self.caja, self.color, self.ancho = caja, color, ancho

    def alto(self, w):
        return self.caja.alto(w)

    def dibujar(self, c, x, y, w):
        h = self.alto(w)
        c.setFillColor(self.color)
        c.rect(x - 3, y - h + 0.5, min(self.ancho + 8, w + 3), h * 0.46, stroke=0, fill=1)
        self.caja.dibujar(c, x, y, w)


def mezclar(hexa, cuanto):
    """Aclara un color mezclándolo con blanco."""
    r, g, b = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(v + (255 - v) * cuanto):02X}" for v in (r, g, b))


def fluir(bloques, w, primera, resto):
    """Reparte bloques en páginas. Devuelve [[(caja, y)]] y cuánto usó la última."""
    paginas, y, disp = [[]], 0, primera
    for bl in bloques:
        h = sum(k.alto(w) for k in bl)
        if y + h > disp + 0.5 and (paginas[-1] or disp < resto):
            paginas.append([])
            y, disp = 0, resto
            while bl and isinstance(bl[0], Esp):  # sin aire al empezar una página
                bl = bl[1:]
        for k in bl:
            paginas[-1].append((k, y))
            y += k.alto(w)
    return paginas, y


def generar_pdf(cv, destino, base=".", plantilla=None, holgura=0.0):
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.pdfgen import canvas
    f = ficha(cv, plantilla, holgura)
    en_titulos = [cv["datos"]["nombre"], (cv.get("resumen") or {}).get("titulo") or "", *(s["titulo"] for s in cv["secciones"]),
                  *(c["numero"] for c in cv.get("cifras", []) if f.get("cifras"))]
    en_negrita = [it.get(k) or "" for s in cv["secciones"] for it in s["items"] for k in ("cargo", "etiqueta")]
    normal, negrita, _ = familia(f["fuente"])
    revisar_glifos([(normal, textos(cv)), (negrita, en_negrita), (familia(f["titulo"])[1], en_titulos)])
    a = Armador(cv, f, base)
    W, H = A4 if cv.get("papel", "A4") == "A4" else letter
    izq, arr, der, aba = f["margen"]
    c = canvas.Canvas(destino if hasattr(destino, "write") else str(destino), pagesize=(W, H), lang=cv.get("idioma", "es"))
    d = cv["datos"]
    c.setTitle(f"CV - {d['nombre']}")
    c.setAuthor(d["nombre"])
    c.setSubject(d.get("titular") or "")

    lado = f.get("lateral")
    secs = cv["secciones"]
    sec_lat = [s for s in secs if lado and va_al_lado(s)]
    sec_pri = [s for s in secs if s not in sec_lat]
    fondo_lat = f.get("fondo_lat")
    hay_lat = lado and (sec_lat or f["contacto"] == "lateral")
    sep = 26
    if hay_lat:
        lw = f["ancho_lat"]
        if fondo_lat:
            lx, li = (0, 24) if lado == "izquierda" else (W - lw, 22)
            lat_x, lat_w = lx + li, lw - 24 - 18
            x = lw + izq if lado == "izquierda" else izq
            w = W - lw - izq - der
        else:
            lat_w = lw
            lat_x = izq if lado == "izquierda" else W - der - lw
            x = izq + lw + sep if lado == "izquierda" else izq
            w = W - izq - der - lw - sep
    else:
        x, w = izq, W - izq - der

    fondos = []  # se pintan antes que nada en la primera página
    y0 = H - arr
    tipo = f["cabecera"]
    lat_y0 = y0
    despues_foto = None
    if tipo == "banda":
        foto = a.foto
        wt = W - izq - der - (foto.w + 26 if foto else 0)
        blanco = a.col("#FFFFFF")
        texto = Pila([a.nombre(wt, color=blanco, inter=1.05), Esp(3), *a.titular(f["tam"] + 4, a.acento, fuente=a.b), Esp(9),
                      *([a.contacto_linea(a.rl["L"], "#FFFFFF", w=wt)] if contacto(d) else [])])
        alto_txt = texto.alto(wt)
        alto_b = max(alto_txt, foto.h if foto else 0) + arr * 2 - 8
        fondos.append(("rect", 0, H - alto_b, W, alto_b, a.color))
        cabeza = [(texto, izq, H - (alto_b - alto_txt) / 2, wt)]
        if foto:
            cabeza.append((foto, W - der - foto.w, H - (alto_b - foto.h) / 2, foto.w))
        y0 = H - alto_b
        tira = a.cifras(W - izq - der)
        if tira:
            y0 -= 16
            cabeza.append((tira, izq, y0, W - izq - der))
            y0 -= tira.alto(W - izq - der) + 2
        else:
            y0 -= 4
        lat_y0 = y0
    elif tipo == "editorial":
        foto = a.foto
        fw = foto.w if foto else 0
        wt = W - izq - der - (fw - der + 24 if foto else 0)
        partes = partir_nombre(d["nombre"])
        tam = min(a.que_quepa(p, a.tn, f["nombre"], wt) for p in partes)
        cajas = [Par(escape(p), a.ps(fontName=a.tn, fontSize=tam, leading=tam * 0.94, textColor=a.color)) for p in partes]
        texto = Pila(cajas + [Esp(tam * 0.22)] + a.titular(f["tam"] + 2.6, a.tinta))
        alto_txt = texto.alto(wt)
        alto_b = max(alto_txt + arr * 1.7, (foto.h + 0) if foto else 0)
        if foto:  # la foto llena el alto del bloque y llega al borde de la hoja
            esc = alto_b / foto.h
            foto.w, foto.h = foto.w * esc, alto_b
        fondos.append(("rect", 0, H - alto_b, W, alto_b, a.acento))
        cabeza = [(texto, izq, H - (alto_b - alto_txt) / 2, wt)]
        if foto:
            cabeza.append((foto, W - foto.w, H, foto.w))
        y0 = lat_y0 = H - alto_b - 8
    else:
        cab = a.cabecera(w)
        cabeza = [(cab, x, y0, w)]
        if tipo == "principal" and a.foto:
            despues_foto = (a.foto, lat_x + (lat_w - a.foto.w) / 2, lat_y0, a.foto.w)
            lat_y0 -= a.foto.h + 10
        y0 -= cab.alto(w)

    # columnas
    pri = a.resumen(w)
    if cv.get("cifras") and not f.get("cifras"):
        pass  # los otros formatos cuentan esas cifras dentro de los puntos
    for s in sec_pri:
        pri += a.seccion(s, w)
    if cv.get("cierre"):
        pri.append([Esp(f["aire"] * 1.6), Par(escape(cv["cierre"]), a.ps())])
    resto = H - arr - aba
    paginas, y_fin = fluir(pri, w, y0 - aba, resto)
    lat_pag = [[]]
    con_b = []
    if hay_lat:
        con_b, lat_b = a.lateral(sec_lat, lat_w)
        lat_pag, y_lat = fluir(con_b + lat_b, lat_w, lat_y0 - aba, resto)
    n_con = sum(len(b) for b in con_b)
    total = max(len(paginas), len(lat_pag))
    for n in range(total):
        if fondo_lat and hay_lat:
            c.setFillColor(a.col(fondo_lat))
            c.rect(lx, 0, lw, H, stroke=0, fill=1)
        if n == 0:
            for _, fx, fy, fw_, fh, co in fondos:
                c.setFillColor(co)
                c.rect(fx, fy, fw_, fh, stroke=0, fill=1)
            for k, kx, ky, kw in cabeza:
                k.dibujar(c, kx, ky, kw)
            if despues_foto:
                k, kx, ky, kw = despues_foto
                k.dibujar(c, kx, ky, kw)
        top, ltop = (y0, lat_y0) if n == 0 else (H - arr, H - arr)
        cajas_l = lat_pag[n] if n < len(lat_pag) else []
        corte = n_con if n == 0 else 0
        for k, ky in cajas_l[:corte]:
            k.dibujar(c, lat_x, ltop - ky, lat_w)
        for k, ky in (paginas[n] if n < len(paginas) else []):
            k.dibujar(c, x, top - ky, w)
        for k, ky in cajas_l[corte:]:
            k.dibujar(c, lat_x, ltop - ky, lat_w)
        if f.get("pie") and n > 0:
            c.setFont(a.n, 8.4)
            c.setFillColor(a.gris)
            c.drawRightString(W - der, aba * 0.5, f"{d['nombre']}, {f['et']['pagina']} {n + 1}")
        c.showPage()
    c.save()
    # Qué tan llena está la última página: manda la columna más larga.
    usado = y_fin / ((y0 - aba) if len(paginas) == 1 else resto) if len(paginas) == total else 0
    if hay_lat and len(lat_pag) == total:
        usado = max(usado, y_lat / ((lat_y0 - aba) if total == 1 else resto))
    pagina_llena = 1 - (1 - usado) * (((y0 - aba) if total == 1 else resto) / resto)
    return {"paginas": total, "ultima_llena": round(min(pagina_llena, 1), 2),
            "lineas_ultima": max(1, round(usado * resto / f["alto"])), "ficha": f,
            "corta_principal": bool(hay_lat and len(lat_pag) > len(paginas))}


def partir_nombre(nombre):
    """Dos líneas equilibradas: «Diego Salas» → [Diego, Salas]; «Ana María Rojas Paz» → [Ana María, Rojas Paz]."""
    p = nombre.split()
    if len(p) < 2:
        return [nombre]
    corte = min(range(1, len(p)), key=lambda i: abs(len(" ".join(p[:i])) - len(" ".join(p[i:]))))
    return [" ".join(p[:corte]), " ".join(p[corte:])]


def calcular_holgura(cv, base=".", plantilla=None):
    """La holgura con la que el CV llena mejor su página sin pasarse del máximo."""
    maximo = cv.get("paginas_max", 1)

    def probar(h):
        return generar_pdf(cv, io.BytesIO(), base, plantilla, h)

    r = probar(0.0)
    if r["paginas"] > maximo:
        for h in (-0.25, -0.5, -0.75, -1.0):
            if probar(h)["paginas"] <= maximo:
                return h
        return -0.5
    if r["paginas"] > 1:
        # Con dos páginas o más: si la última tiene pocas líneas, junta espacios para ahorrarla.
        if r["ultima_llena"] < 0.18:
            for h in (-0.25, -0.5):
                if probar(h)["paginas"] < r["paginas"]:
                    return h
        return 0.0
    mejor = 0.0
    for h in (0.2, 0.4, 0.6, 0.8, 1.0):
        r = probar(h)
        if r["paginas"] > 1 or r["ultima_llena"] > 0.965:
            break
        mejor = h
    return mejor
