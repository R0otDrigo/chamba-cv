"""La carta de presentación y la guía de postulación, con el mismo aire que el CV."""
from datetime import date
from xml.sax.saxutils import escape

from comun import ErrorCV, como_lista, contiene, idioma_base, texto_cv
from motor_pdf import Armador, Esp, Fila, Franja, Par, Pila, Punto, Regla, familia, fluir, mezclar, revisar_glifos
from plantillas import ficha

MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
MONTHS = "January February March April May June July August September October November December".split()


def ficha_carta(cv, plantilla=None):
    """El formato del CV llevado a una hoja de una columna, sin foto."""
    f = ficha(cv, plantilla)
    f.update(lateral=None, foto="no", cabecera="centrada" if f["cabecera"] == "centrada" else "izquierda", contacto="linea",
             nombre=min(f["nombre"], 28), tam=max(f["tam"], 10.4), alto=max(f["alto"], 14.6) + 1.2)
    if not (f.get("separador") or "").strip():
        f["separador"] = "|"
    f["margen"] = (64, 58, 64, 54)
    return f


def validar_carta(c):
    p = []
    if not isinstance(c.get("parrafos"), list) or not c["parrafos"]:
        p.append("carta.json necesita una lista «parrafos»")
    else:
        for i, x in enumerate(c["parrafos"]):
            if not isinstance(x, dict) or not isinstance(x.get("texto"), str):
                p.append(f"parrafos[{i}]: necesita «texto»")
    if isinstance(c.get("destinatario"), str):
        c["destinatario"] = [c["destinatario"]]
    if p:
        raise ErrorCV("carta.json tiene problemas de formato:\n  - " + "\n  - ".join(p))


def partes_carta(cv, c):
    hoy = date.today()
    idioma = idioma_base(cv)
    es = idioma == "es"
    # En inglés el mes va en letras: 03/04 es marzo o abril según el país.
    dia = f"{hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}" if es else \
        f"{hoy.day} {MONTHS[hoy.month - 1]} {hoy.year}" if idioma == "en" else hoy.strftime("%d/%m/%Y")
    lugar = (cv["datos"].get("ubicacion") or "").split(",")[0]
    fecha = c.get("lugar_fecha") or ", ".join(x for x in (lugar, dia) if x)
    return fecha, c.get("destinatario") or [], c.get("asunto"), c.get("saludo") or "", c.get("despedida") or ("Saludos," if es else "Kind regards,")


def carta_pdf(cv, c, destino, plantilla=None):
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.pdfgen import canvas
    f = ficha_carta(cv, plantilla)
    a = Armador(cv, f, ".")
    W, H = A4 if cv.get("papel", "A4") == "A4" else letter
    izq, arr, der, aba = f["margen"]
    w = W - izq - der
    fecha, dest, asunto, saludo, despedida = partes_carta(cv, c)
    normal, negrita, _ = familia(f["fuente"])
    revisar_glifos([(normal, [fecha, *dest, saludo, despedida, *(p["texto"] for p in c["parrafos"])]), (negrita, [asunto or ""])], "de la carta")
    est = a.ps()
    cajas = [a.cabecera(w), Regla(a.color, 1, 9, 24), Par(escape(fecha), a.ps(textColor=a.gris)), Esp(16)]
    cajas += [Par(escape(x), est) for x in dest]
    if asunto:
        cajas += [Esp(14), Par(f"<b>{escape(asunto)}</b>", est)]
    if saludo:
        cajas += [Esp(14), Par(escape(saludo), est)]
    for p in c["parrafos"]:
        cajas += [Esp(9), Par(escape(p["texto"]), est)]
    cajas += [Esp(16), Par(escape(despedida), est), Esp(20), Par(f"<b>{escape(cv['datos']['nombre'])}</b>", est)]
    lz = canvas.Canvas(str(destino), pagesize=(W, H), lang=cv.get("idioma", "es"))
    lz.setTitle(f"Carta - {cv['datos']['nombre']}")
    lz.setAuthor(cv["datos"]["nombre"])
    paginas, _ = fluir([[k] for k in cajas], w, H - arr - aba, H - arr - aba)
    for pag in paginas:
        for k, y in pag:
            k.dibujar(lz, izq, H - arr - y, w)
        lz.showPage()
    lz.save()
    return len(paginas)


def carta_docx(cv, c, destino, plantilla=None):
    from motor_word import Word, guardar
    from reportlab.lib.pagesizes import A4, letter
    f = ficha_carta(cv, plantilla)
    m = Word(cv, f, ".", A4 if cv.get("papel", "A4") == "A4" else letter)
    izq, arr, der, aba = f["margen"]
    m.hoja(izq, arr, der, aba)
    m.cabecera(m.W - izq - der)
    m.bordes(m.cola(m.doc, 8), bottom=(f["color"], 1, 0))
    fecha, dest, asunto, saludo, despedida = partes_carta(cv, c)
    m.par(m.doc, fecha, antes=24, despues=16, color="#55585E")
    for x in dest:
        m.par(m.doc, x)
    if asunto:
        m.par(m.doc, asunto, antes=14, neg=True)
    if saludo:
        m.par(m.doc, saludo, antes=14)
    for p in c["parrafos"]:
        m.par(m.doc, p["texto"], antes=9)
    m.par(m.doc, despedida, antes=16)
    m.par(m.doc, cv["datos"]["nombre"], antes=20, neg=True)
    guardar(m, cv, destino, f"Carta - {cv['datos']['nombre']}")


# ------------------------------------------------------------ guía

T = {
    "es": dict(titulo="Tu guía para esta postulación", corto="En corto", claves="Palabras clave de la oferta", si="En tu CV", no="No la tienes",
               falta_poner="La cumples, pero no sale", huecos="Si te preguntan por lo que falta", empresa="Lo que conviene saber de la empresa",
               preguntas="Preguntas probables", ellos="Pregúntales tú", mensaje="Mensaje para enviar", asunto="Asunto", antes="Antes de enviar",
               fuente="fuente", pag="página"),
    "en": dict(titulo="Your guide for this application", corto="In short", claves="Keywords in the posting", si="In your CV", no="You don't have it",
               falta_poner="You meet it, but it isn't shown", huecos="If they ask about the gaps", empresa="Worth knowing about the company",
               preguntas="Likely questions", ellos="Questions for them", mensaje="Message to send", asunto="Subject", antes="Before you send it",
               fuente="source", pag="page"),
}


def validar_guia(g):
    p = []
    listas = {"empresa": ("dato",), "huecos": ("falta", "responder"), "preguntas": ("pregunta", "ideas"), "para_ellos": (), "antes_de_enviar": ()}
    for clave, campos in listas.items():
        v = g.get(clave, [])
        if not isinstance(v, list):
            p.append(f"«{clave}» debe ser una lista")
            continue
        for i, x in enumerate(v):
            if campos and (not isinstance(x, dict) or any(not x.get(k) for k in campos)):
                p.append(f"{clave}[{i}]: necesita {', '.join(campos)}")
            if not campos and not isinstance(x, str):
                p.append(f"{clave}[{i}]: debe ser texto")
    m = g.get("mensaje")
    if m is not None and (not isinstance(m, dict) or not m.get("cuerpo")):
        p.append("mensaje: necesita «cuerpo»")
    if p:
        raise ErrorCV("guia.json tiene problemas de formato:\n  - " + "\n  - ".join(p))


def claves_oferta(oferta):
    """Todas las palabras clave: (nombre, términos, la cumple)."""
    for r in oferta.get("requisitos", []):
        terminos = como_lista(r.get("terminos"))
        if terminos:
            yield terminos[0], terminos, r.get("estado") in ("cumple", "parcial")
    for i, k in enumerate(oferta.get("palabras_clave", [])):
        if not isinstance(k, dict) or not k.get("termino"):
            raise ErrorCV(f"oferta.json: palabras_clave[{i}] necesita «termino»")
        yield k["termino"], [k["termino"], *como_lista(k.get("variantes"))], bool(k.get("evidencia"))


def todos_los_textos(x):
    """Cada texto que hay dentro de un JSON."""
    if isinstance(x, str):
        yield x
    elif isinstance(x, (list, dict)):
        for v in (x.values() if isinstance(x, dict) else x):
            yield from todos_los_textos(v)


def guia_pdf(cv, g, oferta, destino, idioma="es"):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    et = T.get(idioma[:2], T["es"])
    f = ficha(cv, "moderno")
    f.update(tam=10, alto=14, color=ficha(cv)["color"])
    de_oferta = [oferta.get("puesto") or "", oferta.get("empresa") or "", *(n for n, _, _ in claves_oferta(oferta))] if oferta else []
    n, b, _ = familia(f["fuente"])
    revisar_glifos([(x, [*todos_los_textos(g), *de_oferta]) for x in (n, b)], "de la guía")
    a = Armador({**cv, "datos": {**cv["datos"], "foto": None}}, f, ".")
    W, H = A4
    izq, arr, w = 54, 50, A4[0] - 108
    est = a.ps()
    suave = a.col(mezclar(f["color"], 0.9))
    verde, rojo = "#1C7A4B", "#B3372E"

    def tit(t):
        return [Esp(17), Par(escape(t), a.ps(fontName=b, fontSize=13.5, leading=17, textColor=a.color)), Esp(5)]

    bl = [[Par(escape(et["titulo"]), a.ps(fontName=b, fontSize=23, leading=27, textColor=a.color)),
           Par(escape(" | ".join(x for x in ((oferta or {}).get("puesto") or cv.get("puesto_objetivo"), (oferta or {}).get("empresa")) if x)),
               a.ps(fontSize=11.5, leading=16)), Regla(a.color, 1.2, 8, 0)]]
    if g.get("veredicto"):
        bl.append(tit(et["corto"]) + [Par(escape(g["veredicto"]), est)])
    if oferta:
        texto, vistas, filas = texto_cv(cv), set(), []
        for nom, term, cumple in claves_oferta(oferta):
            if nom.lower() in vistas:
                continue
            vistas.add(nom.lower())
            visible = any(contiene(t, texto) for t in term)
            est_t, col = (et["si"], verde) if visible and cumple else (et["falta_poner"], "#9A6A00") if cumple else (et["no"], rojo)
            filas.append(Fila([(Par(f"<b>{escape(nom)}</b>", est), None), (Par(f'<font color="{col}">{est_t}</font>', est), 150)]))
        mitad = (len(filas) + 1) // 2
        bloque = []
        for i in range(mitad):
            der = filas[i + mitad] if i + mitad < len(filas) else Esp(1)
            izq_f = filas[i]
            for x in (izq_f, der):
                if isinstance(x, Fila):
                    x.celdas[1] = (x.celdas[1][0], 86)
            bloque.append(Pila([Fila([(izq_f, w / 2 - 12), (Esp(1), 24), (der, None)]), Esp(3)]))
        if bloque:
            bl.append(tit(et["claves"]) + bloque[:1])
            bl += [[x] for x in bloque[1:]]

    def lista(titulo, cajas):
        if cajas:
            bl.append(tit(titulo) + cajas[0])
            bl.extend(cajas[1:])

    lista(et["huecos"], [[Par(f"<b>{escape(x['falta'])}</b>", est), Par(escape(x["responder"]), est), Esp(7)] for x in g.get("huecos", [])])
    lista(et["preguntas"], [[Par(f"<b>{escape(x['pregunta'])}</b>", est)]
                            + [Punto(escape(i), est, a.tinta) for i in ([x["ideas"]] if isinstance(x["ideas"], str) else x["ideas"])] + [Esp(8)]
                            for x in g.get("preguntas", [])])
    lista(et["ellos"], [[Punto(escape(x), est, a.tinta), Esp(3)] for x in g.get("para_ellos", [])])
    lista(et["empresa"], [[Par(escape(x["dato"]) + (f' <font size="8.6">({a.liga(et["fuente"], x["fuente"], f["color"])})</font>'
                                                   if x.get("fuente") else ""), est), Esp(5)] for x in g.get("empresa", [])])
    m = g.get("mensaje")
    if m:
        cuerpo = ([Par(f"<b>{et['asunto']}:</b> {escape(m['asunto'])}", est), Esp(6)] if m.get("asunto") else []) + \
            [k for ln in m["cuerpo"].split("\n") for k in (Par(escape(ln), est) if ln.strip() else Esp(7),)]
        bl.append(tit(et["mensaje"]) + [Franja(Pila([Esp(6), *cuerpo, Esp(6)]), suave, a.color)])
    lista(et["antes"], [[Punto(escape(x), est, a.tinta), Esp(3)] for x in g.get("antes_de_enviar", [])])

    lz = canvas.Canvas(str(destino), pagesize=(W, H), lang=idioma)
    lz.setTitle(et["titulo"])
    lz.setAuthor(cv["datos"]["nombre"])
    paginas, _ = fluir(bl, w, H - arr * 2, H - arr * 2)
    for i, pag in enumerate(paginas):
        for k, y in pag:
            k.dibujar(lz, izq, H - arr - y, w)
        lz.setFont(n, 8.5)
        lz.setFillColor(a.gris)
        lz.drawRightString(W - izq, 26, f"{et['pag']} {i + 1}")
        lz.showPage()
    lz.save()
    return len(paginas)
