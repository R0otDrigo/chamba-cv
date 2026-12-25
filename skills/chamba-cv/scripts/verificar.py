#!/usr/bin/env python3
"""Comprueba que la postulación sea honesta, legible y hable el idioma de la oferta.

Uso:  python verificar.py cv.json perfil.md [--carpeta postulacion]

Junto a cv.json busca oferta.json, oferta.txt, carta.json y guia.json. Con --carpeta revisa también los PDF.
Sale con código 1 si hay errores. Los avisos no bloquean: se leen y se decide.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import (ErrorCV, afirmaciones, cargar_cv, como_lista, consola_utf8, contiene, idioma_base,  # noqa: E402
                   leer_json, leer_perfil, nombre_archivo, normalizar, texto_cv, zonas)
from extras import validar_carta, validar_guia  # noqa: E402


def _tabla(desde, palabras, paso=1):
    return {p: desde + i * paso for i, p in enumerate(palabras.split())}


# Números en letras, por idioma: «once» es 11 en español y «una vez» en inglés.
UNIDADES = {"es": {"un": 1, "uno": 1, "una": 1, **_tabla(2, "dos tres cuatro cinco seis siete ocho nueve")},
            "en": _tabla(1, "one two three four five six seven eight nine")}
HASTA_29 = {"es": {**_tabla(10, "diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno "
                                "veintidos veintitres veinticuatro veinticinco veintiseis veintisiete veintiocho veintinueve"),
                   "veintiun": 21, "veintiuna": 21},
            "en": _tabla(10, "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen")}
DECENAS = {"es": _tabla(30, "treinta cuarenta cincuenta sesenta setenta ochenta noventa", 10),
           "en": _tabla(20, "twenty thirty forty fifty sixty seventy eighty ninety", 10)}
CIENTOS = {"es": {"cien": 100, "ciento": 100,
                  **_tabla(200, "doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos", 100),
                  **_tabla(200, "doscientas trescientas cuatrocientas quinientas seiscientas setecientas ochocientas novecientas", 100)},
           "en": {}}


def _patron(idioma):
    """Solo une lo que de verdad es un número: «treinta y cinco» sí; «dos y tres» son dos números."""
    u, v, d, c = ("|".join(t[idioma]) for t in (UNIDADES, HASTA_29, DECENAS, CIENTOS))
    if idioma == "es":
        chico = rf"(?:(?:{d})(?: y (?:{u}))?|{v}|{u})"
        medio, mil = rf"(?:(?:{c})(?: {chico})?|{chico})", "mil"
    else:
        chico = rf"(?:(?:{d})(?:[ -](?:{u}))?|{v}|{u})"
        medio, mil = rf"(?:(?:(?:{u}) )?hundred(?: (?:and )?{chico})?|{chico})", "thousand"
    return re.compile(rf"\b(?:(?:{medio} )?{mil}(?: {medio})?|{medio})\b")


EN_LETRAS = {i: (_patron(i), {**UNIDADES[i], **HASTA_29[i], **DECENAS[i], **CIENTOS[i]}) for i in ("es", "en")}


def numeros_en_letras(t, idioma):
    """Recibe el texto ya normalizado. El uno suelto no cuenta: casi siempre es un artículo."""
    patron, valor = EN_LETRAS[idioma]
    halladas = set()
    for m in patron.finditer(t):
        total = parte = 0
        for p in re.findall(r"[a-z]+", m[0]):
            if p in ("mil", "thousand"):
                total, parte = total + (parte or 1) * 1000, 0
            elif p == "hundred":
                parte = (parte or 1) * 100
            else:
                parte += valor.get(p, 0)  # «y» y «and» no suman
        if total + parte > 1:
            halladas.add(str(total + parte))
    return halladas


CLICHES = [
    "proactivo", "proactiva", "orientado a resultados", "orientada a resultados", "trabajo bajo presion",
    "apasionado", "apasionada", "dinamico", "dinamica", "altamente motivado", "altamente motivada",
    "excelente presencia", "facilidad de palabra", "sinergia", "de clase mundial", "amplia experiencia",
    "solida experiencia", "capacidad de liderazgo", "pensamiento fuera de la caja",
    "results-driven", "team player", "passionate", "hardworking", "detail-oriented", "self-starter",
    "synergy", "proven track record", "highly motivated", "go-getter", "think outside the box", "leveraged",
]
FLOJOS = ["responsable de", "encargado de", "encargada de", "apoyo en", "apoye en", "participe en", "ayude a",
          "funciones varias", "responsible for", "helped with", "assisted with", "in charge of"]
SENSIBLES = [r"\bdni\b", r"\bcurp\b", r"\brut\b", r"\bpasaporte\b", r"\bpassport\b", r"estado civil", r"\bsolter[oa]\b",
             r"\bcasad[oa]\b", r"marital status", r"fecha de nacimiento", r"date of birth", r"\bedad:", r"\banos de edad\b", r"religion:"]
# «TODO» solo en mayúsculas: en español «todo» es una palabra normal.
PENDIENTE = re.compile(r"\[[^\]]*(?i:completar|pendiente|por definir|tu |your |placeholder)[^\]]*\]|\b(?i:xxx+)\b|(?i:lorem ipsum)|\bTODO:")


def numeros(texto, idiomas=("es", "en")):
    """Cifras de un texto como cadenas comparables: «1,200», «1.200» y «mil doscientos» → «1200»; «24 mil» → «24000».

    «idiomas» dice en qué idiomas buscar números escritos con letras; vacío, solo cuentan los dígitos.
    """
    t = normalizar(texto)
    t = re.sub(r"(?<![\d.,])\d{1,3}(?:[.,\s]\d{3})+(?![\d])", lambda m: re.sub(r"\D", "", m[0]), t)
    t = re.sub(r"(?<=\d),(?=\d)", ".", t)
    t = re.sub(r"(?<![a-z0-9.])(\d+(?:\.\d+)?) (?:mil|thousand)\b", lambda m: f"{float(m[1]) * 1000:.0f}", t)
    # Una cifra pegada a letras es parte de un nombre (S3, Office365, H2O), no una cantidad.
    halladas = {x.rstrip("0").rstrip(".") if "." in x else x for x in re.findall(r"(?<![a-z0-9.])\d+(?:\.\d+)?", t)}
    for i in idiomas:
        if i in EN_LETRAS:
            halladas |= numeros_en_letras(t, i)
    return halladas


def numeros_de(textos):
    """Las cifras de varios hechos, cada uno por su lado: el 3 final de uno y el 200 inicial de otro no son 3200."""
    return set().union(*(numeros(x) for x in textos))


def revisar_evidencia(cv, hechos, idioma_perfil):
    errores, avisos = [], []
    idioma = idioma_base(cv)
    for donde, texto, ids in afirmaciones(cv):
        ids = como_lista(ids)
        if donde.startswith("Cifra") and ids and not numeros(texto, [idioma]):
            errores.append(f"{donde}: una cifra destacada necesita un número")
        if not ids:
            errores.append(f"{donde}: no cita ningún hecho del perfil")
            continue
        falsos = [i for i in ids if i not in hechos]
        if falsos:
            errores.append(f"{donde}: cita hechos que no existen en el perfil o que no sirven de respaldo: {', '.join(map(str, falsos))}")
            continue
        sueltos = numeros(texto, [idioma]) - numeros_de(hechos[i] for i in ids)
        if sueltos:
            errores.append(f"{donde}: la cifra {', '.join(sorted(sueltos))} no está en los hechos citados ({', '.join(ids)})")
    # El titular y los datos extra no citan hechos, pero sus cifras también tienen que salir del perfil.
    conocidos = numeros_de(hechos.values())
    for donde, texto in [("Titular", cv["datos"].get("titular") or ""), *(("Dato extra", x) for x in cv["datos"].get("extra", []))]:
        sueltos = numeros(texto, [idioma]) - conocidos
        if sueltos:
            errores.append(f"{donde} «{texto[:50]}»: la cifra {', '.join(sorted(sueltos))} no está en ningún hecho del perfil")
    todo = "\n".join(hechos.values())
    mismo = idioma == idioma_perfil
    for s in cv["secciones"]:
        for it in s["items"]:
            if s["tipo"] == "grupos" or it.get("tecnologias"):
                for v in it["valores"] if s["tipo"] == "grupos" else it.get("tecnologias", []):
                    nucleo = re.sub(r"\s*\([^)]*\)", "", v).strip()
                    if not contiene(nucleo, todo):
                        (errores if mismo else avisos).append(
                            f"{s['titulo']}: «{v}» no aparece en el perfil"
                            + ("" if mismo else " (¿es traducción? compruébalo a mano)"))
            if s["tipo"] == "entradas":
                quien = f"{s['titulo']} › {it['cargo']}"
                for parte in (it.get("lugar") or "").split(","):
                    if parte.strip() and not contiene(parte.strip(), todo):
                        avisos.append(f"{quien}: «{parte.strip()}» no aparece tal cual en el perfil")
                if mismo:
                    respaldo = normalizar(" ".join(hechos.get(i, "") for i in como_lista(it.get("evidencia"))))
                    # Compara raíces: «enfermera» y «enfermería» coinciden; «jefe» y «practicante» no.
                    raras = [p for p in re.findall(r"[a-z]{4,}", normalizar(it["cargo"]))
                             if not re.search(rf"\b{p[:6]}", respaldo)]
                    if raras and respaldo:
                        avisos.append(f"{quien}: el cargo dice «{', '.join(raras)}» y los hechos citados no. "
                                      "Que sea el cargo real, no uno mejorado")
    return errores, avisos


def revisar_redaccion(cv):
    errores, avisos = [], []
    d = cv["datos"]
    completo = "\n".join([d["nombre"], *(d.get(c) or "" for c in ("email", "telefono", "ubicacion")),
                          *d.get("extra", []), texto_cv(cv)])
    for m in PENDIENTE.finditer(completo):
        errores.append(f"Quedó un texto por completar: «{m[0]}»")
    if not d.get("email"):
        errores.append("Falta el correo de contacto")
    elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", d["email"]):
        errores.append(f"El correo no parece válido: {d['email']}")
    if not d.get("telefono"):
        avisos.append("No hay teléfono de contacto")
    norm = normalizar(completo)
    sin_excel = re.sub(r"\btablas? dinamicas?\b", "", norm)  # la de Excel no es una frase gastada
    for c in CLICHES:
        if contiene(c, sin_excel):
            avisos.append(f"Frase gastada: «{c}». Cámbiala por un hecho que lo demuestre")
    for pat in SENSIBLES:
        m = re.search(pat, norm)
        if m:
            avisos.append(f"Dato personal en el CV: «{m[0]}». Déjalo solo si la convocatoria lo pide")
    arranques = {}
    for s in cv["secciones"]:
        for it in s["items"]:
            for b in it.get("puntos", []):
                n = normalizar(b["texto"])
                if any(n.startswith(f) for f in FLOJOS):
                    avisos.append(f"Arranque flojo: «{b['texto'][:50]}…». Empieza por lo que la persona hizo")
                if len(b["texto"]) > 230:
                    avisos.append(f"Punto muy largo ({len(b['texto'])} caracteres): «{b['texto'][:50]}…»")
                if n:
                    arranques[n.split()[0]] = arranques.get(n.split()[0], 0) + 1
            if len(it.get("puntos", [])) > 6:
                avisos.append(f"{it['cargo']}: {len(it['puntos'])} puntos son muchos; deja los 3 a 5 mejores")
    for v, n in arranques.items():
        if n > 2:
            avisos.append(f"{n} puntos empiezan con «{v}»: varía el verbo")
    if cv.get("resumen") and len(cv["resumen"]["texto"].split()) > 75:
        avisos.append("El resumen pasa de 75 palabras: recórtalo a 2 o 4 frases")
    return errores, avisos


def revisar_oferta(cv, oferta, hechos, texto_oferta=None):
    """Devuelve (errores, avisos, requisitos, palabras)."""
    errores, avisos, tabla, palabras = [], [], [], []
    zs, texto = zonas(cv), texto_cv(cv)
    reqs = oferta.get("requisitos")
    if not isinstance(reqs, list) or not reqs:
        raise ErrorCV("oferta.json necesita una lista «requisitos» con al menos uno")

    def donde(terminos):
        return [z for z, tx in zs.items() if any(contiene(x, tx) for x in terminos)]

    for i, r in enumerate(reqs):
        if not isinstance(r, dict) or not r.get("texto"):
            raise ErrorCV(f"oferta.json: requisitos[{i}] necesita «texto»")
        estado = r.get("estado")
        if estado not in ("cumple", "parcial", "falta", "preguntar"):
            raise ErrorCV(f"oferta.json: requisitos[{i}]: «estado» debe ser cumple, parcial, falta o preguntar")
        terminos, ev = como_lista(r.get("terminos")), como_lista(r.get("evidencia"))
        visibles = [x for x in terminos if contiene(x, texto)]
        if estado == "preguntar":
            errores.append(f"«{r['texto']}» sigue en «preguntar»: pregúntale a la persona antes de entregar")
        elif estado == "falta":
            if visibles:
                errores.append(f"El CV menciona «{', '.join(visibles)}», pero ese requisito está marcado como «falta»")
        else:
            if not ev or any(x not in hechos for x in ev):
                errores.append(f"Requisito «{r['texto']}» marcado como «{estado}» sin un hecho válido que lo respalde")
            if terminos and not visibles:
                avisos.append(f"La persona cumple «{r['texto']}», pero el CV no lo dice con las palabras de la oferta "
                              f"({', '.join(terminos)})")
            elif visibles and donde(terminos) == ["habilidades"] and r.get("tipo", "excluyente") == "excluyente":
                avisos.append(f"«{visibles[0]}» es excluyente y solo está en la lista de habilidades: muéstralo en un punto de experiencia")
        if terminos:
            palabras.append((terminos[0], estado in ("cumple", "parcial"), donde(terminos)))
        if texto_oferta and terminos and not any(contiene(x, texto_oferta) for x in terminos):
            avisos.append(f"Ninguno de estos términos está tal cual en la oferta: {', '.join(terminos)}")
        tabla.append((r.get("tipo", "excluyente"), estado, bool(visibles), r["texto"]))

    vistos = {normalizar(p[0]) for p in palabras}
    for i, k in enumerate(oferta.get("palabras_clave", [])):
        if not isinstance(k, dict) or not k.get("termino"):
            raise ErrorCV(f"oferta.json: palabras_clave[{i}] necesita «termino»")
        terminos, ev = [k["termino"], *como_lista(k.get("variantes"))], como_lista(k.get("evidencia"))
        malos, zona = [x for x in ev if x not in hechos], donde(terminos)
        if malos:
            errores.append(f"La palabra clave «{k['termino']}» cita hechos que no respaldan nada: {', '.join(malos)}")
        elif not ev and zona:
            errores.append(f"El CV usa «{k['termino']}», pero ningún hecho del perfil la respalda")
        elif ev and not zona:
            avisos.append(f"Palabra clave que la persona sí tiene y el CV no dice: «{k['termino']}»")
        if normalizar(k["termino"]) not in vistos:
            palabras.append((k["termino"], bool(ev) and not malos, zona))
    for termino, _, _ in palabras:
        veces = len(re.findall(rf"(?<![a-z0-9]){re.escape(normalizar(termino))}(?![a-z0-9+#])", normalizar(texto)))
        if veces > 6:
            avisos.append(f"«{termino}» aparece {veces} veces: suena a relleno, deja las mejores")
    if oferta.get("puesto"):
        claves = [p for p in re.findall(r"[a-z]{4,}", normalizar(oferta["puesto"])) if p not in ("para", "area", "senior", "junior")]
        arriba = normalizar(zs["titular"] + " " + zs["perfil"])
        if claves and not any(p[:6] in arriba for p in claves):
            avisos.append(f"Ni el titular ni el perfil mencionan el puesto («{oferta['puesto']}»). Es lo primero que se busca")
    return errores, avisos, tabla, palabras


def revisar_carta(carta, hechos):
    errores, avisos = [], []
    total = 0
    for n, p in enumerate(carta.get("parrafos", []), 1):
        ids = como_lista(p.get("evidencia"))
        falsos = [i for i in ids if i not in hechos]
        total += len(p["texto"].split())
        if falsos:
            errores.append(f"Carta, párrafo {n}: cita hechos que no existen: {', '.join(falsos)}")
        # En una carta «esas dos cosas» es una forma de hablar: aquí solo cuentan los números en cifras.
        sueltas = numeros(p["texto"], ()) - numeros_de(hechos[i] for i in ids if i in hechos)
        if sueltas and not p.get("fuente"):
            errores.append(f"Carta, párrafo {n}: la cifra {', '.join(sorted(sueltas))} no tiene hecho ni fuente que la respalde")
        for m in PENDIENTE.finditer(p["texto"]):
            errores.append(f"Carta, párrafo {n}: quedó por completar «{m[0]}»")
    if total > 280:
        avisos.append(f"La carta tiene {total} palabras: déjala en menos de 250")
    return errores, avisos


def revisar_guia(guia, hechos):
    errores = []
    for i, x in enumerate(guia.get("empresa", []), 1):
        if not str(x.get("fuente", "")).startswith(("http://", "https://")):
            errores.append(f"Guía, dato {i} de la empresa: falta el enlace de donde salió («{x.get('dato', '')[:50]}»)")
    for x in guia.get("preguntas", []):
        for i in como_lista(x.get("evidencia")):
            if i not in hechos:
                errores.append(f"Guía: la respuesta a «{x['pregunta'][:40]}» cita un hecho que no existe: {i}")
    return errores


def revisar_pdf(cv, ruta):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ErrorCV("Falta pypdf. Instálalo con: pip install pypdf")
    if not Path(ruta).is_file():
        raise ErrorCV(f"No existe el archivo: {ruta}")
    errores = []
    lector = PdfReader(str(ruta))
    maximo = cv.get("paginas_max", 1)
    if len(lector.pages) > maximo:
        errores.append(f"El PDF tiene {len(lector.pages)} páginas y el máximo es {maximo}")

    def pegado(s):
        return re.sub(r"\s+", "", normalizar(s))

    extraido = pegado(" ".join(p.extract_text() or "" for p in lector.pages))

    def buscar(trozos, desde=0):
        """Cada trozo debe aparecer después del anterior."""
        pos = desde
        for x in trozos:
            hallado = extraido.find(pegado(x), pos)
            if hallado < 0:
                motivo = "sale fuera de orden" if pegado(x) in extraido else "no se puede leer"
                errores.append(f"Al extraer el texto del PDF, «{x[:50]}» {motivo}")
            else:
                pos = hallado + len(pegado(x))

    d = cv["datos"]
    # El nombre puede ir en dos líneas o repetirse en otra letra; igual debe estar completo.
    buscar([d["nombre"]])
    for x in (d.get("email"), d.get("telefono")):
        if x:
            buscar([x])
    if cv.get("resumen"):
        buscar([cv["resumen"]["texto"]])
    for s in cv["secciones"]:
        trozos = [s["titulo"]]
        for it in s["items"]:
            trozos += it.get("valores", []) or [it.get("cargo") or it.get("texto")]
            trozos += [b["texto"] for b in it.get("puntos", [])]
        # Con dos columnas el orden entre secciones cambia; dentro de cada una, no.
        inicio = max(extraido.find(pegado(trozos[0]) + pegado(x)) for x in (trozos[1], s["items"][0].get("etiqueta") or trozos[1], s["items"][0].get("lugar") or trozos[1]))
        buscar(trozos, max(inicio, 0))
    return errores


def main():
    consola_utf8()
    a = argparse.ArgumentParser(description="Verifica la postulación contra el perfil, la oferta y los PDF finales")
    a.add_argument("cv")
    a.add_argument("perfil")
    a.add_argument("--carpeta", help="donde generar.py dejó los PDF")
    o = a.parse_args()
    try:
        cv, base = cargar_cv(o.cv), Path(o.cv).resolve().parent
        perfil = leer_perfil(o.perfil)
        hechos = perfil.hechos
        errores = [f"El id [{r}] está repetido en el perfil" for r in perfil.repetidos]
        avisos, tabla, palabras = [], [], []
        for e, w in (revisar_evidencia(cv, hechos, perfil.idioma), revisar_redaccion(cv)):
            errores += e
            avisos += w
        if (base / "oferta.json").is_file():
            tx = base / "oferta.txt"
            e, w, tabla, palabras = revisar_oferta(cv, leer_json(base / "oferta.json"), hechos,
                                                   tx.read_text(encoding="utf-8-sig") if tx.is_file() else None)
            errores += e
            avisos += w
        if (base / "carta.json").is_file():
            carta = leer_json(base / "carta.json")
            validar_carta(carta)
            e, w = revisar_carta(carta, hechos)
            errores += e
            avisos += w
        if (base / "guia.json").is_file():
            guia = leer_json(base / "guia.json")
            validar_guia(guia)
            errores += revisar_guia(guia, hechos)
        if o.carpeta:
            nombre = nombre_archivo(cv)
            pdfs = [p for p in (Path(o.carpeta) / f"{nombre}.pdf", Path(o.carpeta) / f"{nombre}_portal.pdf") if p.is_file()]
            if not pdfs:
                raise ErrorCV(f"No encuentro {nombre}.pdf en {o.carpeta}. Genera primero")
            for p in pdfs:
                errores += [f"{p.name}: {x}" for x in revisar_pdf(cv, p)]
    except ErrorCV as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 2

    if tabla:
        print("REQUISITOS DE LA OFERTA")
        for tipo, estado, visible, texto in tabla:
            print(f"  {estado:<9} {'en el CV' if visible else '-':<9} {tipo:<11} {texto}")
        exc = [f for f in tabla if f[0] == "excluyente"]
        print(f"  Excluyentes cumplidos: {sum(f[1] == 'cumple' for f in exc)} de {len(exc)}\n")
        ciertas = [p for p in palabras if p[1]]
        print("PALABRAS CLAVE")
        for termino, cierta, zona in palabras:
            print(f"  {termino:<28} {', '.join(zona) if zona else ('FALTA EN EL CV' if cierta else 'la persona no la tiene')}")
        print(f"  De las que son verdad, {sum(bool(p[2]) for p in ciertas)} de {len(ciertas)} están en el CV\n")
    for titulo, items in (("ERRORES (hay que corregirlos)", errores), ("AVISOS (revisa y decide)", avisos)):
        if items:
            print(titulo)
            for x in items:
                print(f"  - {x}")
            print()
    print("RESULTADO: " + (f"{len(errores)} error(es)" if errores else "sin errores") + f", {len(avisos)} aviso(s)")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
