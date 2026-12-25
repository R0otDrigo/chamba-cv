"""Funciones compartidas por todos los scripts."""
import json
import re
import sys
import unicodedata
from pathlib import Path
from types import SimpleNamespace

TIPOS = ("entradas", "grupos", "lista")


class ErrorCV(Exception):
    """Error que la persona (o el agente) puede corregir en los archivos."""


def consola_utf8():
    # La consola de Windows suele venir en cp1252 y revienta con tildes o símbolos.
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")


def leer_json(ruta):
    ruta = Path(ruta)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ErrorCV(f"No existe el archivo: {ruta}")
    except json.JSONDecodeError as e:
        raise ErrorCV(f"{ruta.name} no es JSON válido (línea {e.lineno}, columna {e.colno}): {e.msg}")
    if not isinstance(datos, dict):
        raise ErrorCV(f"{ruta.name}: el contenido debe ser un objeto {{...}}")
    return datos


def validar_estructura(cv):
    """Devuelve la lista de problemas de formato de cv.json."""
    p = []

    def texto(obj, clave, donde, obligatorio=True):
        v = obj.get(clave)
        if v is None or v == "":
            if obligatorio:
                p.append(f"{donde}: falta «{clave}»")
        elif not isinstance(v, str):
            p.append(f"{donde}: «{clave}» debe ser texto")

    def objeto(v, donde):
        if isinstance(v, dict):
            return True
        p.append(f"{donde}: debe ser un objeto {{...}}")
        return False

    def lista(v, donde):
        if isinstance(v, list):
            return v
        p.append(f"{donde}: debe ser una lista [...]")
        return []

    texto(cv, "idioma", "cv", False)
    texto(cv, "puesto_objetivo", "cv", False)
    datos = cv.get("datos")
    if objeto(datos, "datos"):
        texto(datos, "nombre", "datos")
        for c in ("titular", "email", "telefono", "ubicacion"):
            texto(datos, c, "datos", False)
        validar_foto(datos.get("foto"), p)
        for i, e in enumerate(lista(datos.get("enlaces", []), "datos.enlaces")):
            if objeto(e, f"datos.enlaces[{i}]"):
                texto(e, "texto", f"datos.enlaces[{i}]")
                texto(e, "url", f"datos.enlaces[{i}]")
        for i, e in enumerate(lista(datos.get("extra", []), "datos.extra")):
            if not isinstance(e, str):
                p.append(f"datos.extra[{i}]: debe ser texto")

    from plantillas import FORMATOS, nombre_formato
    if nombre_formato(cv.get("plantilla") or "moderno") not in FORMATOS:
        p.append(f"plantilla: usa una de {', '.join(FORMATOS)}")
    if cv.get("plantilla_portal") and not FORMATOS.get(nombre_formato(cv["plantilla_portal"]), {}).get("portal"):
        p.append(f"plantilla_portal: usa una de {', '.join(n for n, f in FORMATOS.items() if f['portal'])}")
    if cv.get("papel", "A4") not in ("A4", "carta"):
        p.append("papel: usa «A4» o «carta»")
    if cv.get("color") and not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(cv["color"])):
        p.append("color: usa el formato #RRGGBB")
    pm = cv.get("paginas_max", 1)
    if not isinstance(pm, int) or isinstance(pm, bool) or pm < 1:
        p.append("paginas_max: debe ser un entero mayor que 0")

    if cv.get("resumen") is not None and objeto(cv["resumen"], "resumen"):
        texto(cv["resumen"], "texto", "resumen")

    for i, c in enumerate(lista(cv.get("cifras", []), "cifras")):
        if objeto(c, f"cifras[{i}]"):
            texto(c, "numero", f"cifras[{i}]")
            texto(c, "texto", f"cifras[{i}]")
    if len(cv.get("cifras") or []) > 4:
        p.append("cifras: máximo 4, las mejores")
    texto(cv, "cierre", "cv", False)

    secciones = lista(cv.get("secciones"), "secciones")
    if not secciones:
        p.append("secciones: el CV necesita al menos una")
    for i, s in enumerate(secciones):
        d = f"secciones[{i}]"
        if not objeto(s, d):
            continue
        texto(s, "titulo", d)
        if s.get("tipo") not in TIPOS:
            p.append(f"{d}: «tipo» debe ser uno de {', '.join(TIPOS)}")
            continue
        items = lista(s.get("items"), f"{d}.items")
        if not items:
            p.append(f"{d}: no tiene items; borra la sección si está vacía")
        for j, it in enumerate(items):
            dj = f"{d}.items[{j}]"
            if not objeto(it, dj):
                continue
            if s["tipo"] == "entradas":
                texto(it, "cargo", dj)
                for c in ("lugar", "ubicacion", "inicio", "fin", "enlace"):
                    texto(it, c, dj, False)
                if not all(isinstance(v, str) and v for v in lista(it.get("tecnologias", []), f"{dj}.tecnologias")):
                    p.append(f"{dj}: «tecnologias» debe ser una lista de textos")
                for k, b in enumerate(lista(it.get("puntos", []), f"{dj}.puntos")):
                    if objeto(b, f"{dj}.puntos[{k}]"):
                        texto(b, "texto", f"{dj}.puntos[{k}]")
            elif s["tipo"] == "grupos":
                texto(it, "etiqueta", dj, False)
                vals = lista(it.get("valores"), f"{dj}.valores")
                if not vals or not all(isinstance(v, str) and v for v in vals):
                    p.append(f"{dj}: «valores» debe ser una lista de textos")
            else:
                texto(it, "texto", dj)
                texto(it, "fecha", dj, False)
    return p


def validar_foto(foto, p):
    if not foto or isinstance(foto, str):
        return
    if not isinstance(foto, dict) or not isinstance(foto.get("archivo"), str):
        p.append('datos.foto: usa "foto.jpg" o {"archivo": "foto.jpg", "centro": [0.5, 0.4], "zoom": 1}')
        return
    c = foto.get("centro")
    if c is not None and not (isinstance(c, list) and len(c) == 2
                              and all(isinstance(x, (int, float)) and 0 <= x <= 1 for x in c)):
        p.append("datos.foto.centro: dos números entre 0 y 1, por ejemplo [0.5, 0.4]")
    z = foto.get("zoom")
    if z is not None and not (isinstance(z, (int, float)) and 0.5 <= z <= 4):
        p.append("datos.foto.zoom: un número entre 0.5 y 4")


def cargar_cv(ruta):
    cv = leer_json(ruta)
    problemas = validar_estructura(cv)
    if problemas:
        raise ErrorCV("cv.json tiene problemas de formato:\n  - " + "\n  - ".join(problemas))
    return cv


HECHO = re.compile(r"^\s*[-*]\s*\[([A-Za-z0-9][\w-]*)\]\s*(.+)$")
CAMPO = re.compile(r"^\s*(nombre|correo|tel[eé]fono|ciudad|enlaces?|foto|idioma)\s*:\s*(.*)$", re.I)


def leer_perfil(ruta):
    """perfil.md → datos de contacto, hechos {id: texto}, lo que la persona no tiene e ids repetidos."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise ErrorCV(f"No existe el archivo: {ruta}")
    todos, repetidos, datos, ultimo = {}, [], {}, None
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        m = HECHO.match(linea)
        if m:
            if m[1] in todos:
                repetidos.append(m[1])
            todos[m[1]] = m[2].strip()
            ultimo = m[1]
        elif ultimo and linea.startswith("  ") and linea.strip():
            todos[ultimo] += " " + linea.strip()  # el hecho continúa en la línea siguiente
        else:
            ultimo = None
            c = CAMPO.match(linea)
            if c and c[2].strip():
                datos[normalizar(c[1]).rstrip("s") if normalizar(c[1]).startswith("enlace") else normalizar(c[1])] = c[2].strip()
    if not todos:
        raise ErrorCV(f"{ruta.name} no tiene hechos. Cada uno va así:  - [id] lo que hizo la persona")
    # Los ids «no-…» anotan lo que la persona NO sabe o no tiene: nunca respaldan nada.
    no = {k: v for k, v in todos.items() if k.lower().startswith("no-")}
    return SimpleNamespace(hechos={k: v for k, v in todos.items() if k not in no}, no_tiene=no, datos=datos,
                           idioma=datos.get("idioma", "es").lower()[:2], repetidos=repetidos)


def idioma_base(cv):
    """«es-PE» y «ES» son español igual que «es»."""
    return (cv.get("idioma") or "es").lower()[:2]


def como_lista(v):
    """Acepta un texto suelto donde se espera una lista de textos."""
    return [v] if isinstance(v, str) else (v or [])


def fechas(item):
    return " – ".join(x for x in (item.get("inicio"), item.get("fin")) if x)


def normalizar(s):
    """Minúsculas, sin tildes y con espacios simples, para comparar textos."""
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip()


def contiene(termino, texto):
    """¿Aparece el término completo? «Java» no cuenta dentro de «JavaScript»."""
    t = normalizar(termino)
    if not t:
        return False
    return re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9+#])", normalizar(texto)) is not None


def contacto(datos):
    """Lista de (clave, texto, url o None), en el orden en que se muestra."""
    c = []
    if datos.get("email"):
        c.append(("correo", datos["email"], "mailto:" + datos["email"]))
    if datos.get("telefono"):
        c.append(("telefono", datos["telefono"], None))
    if datos.get("ubicacion"):
        c.append(("ubicacion", datos["ubicacion"], None))
    c += [("enlace", e["texto"], e["url"]) for e in datos.get("enlaces", [])]
    c += [("extra", x, None) for x in datos.get("extra", [])]
    return c


def textos(cv):
    """Todo el texto visible del CV, para revisar caracteres."""
    d = cv["datos"]
    yield d["nombre"]
    yield d.get("titular") or ""
    yield cv.get("cierre") or ""
    for _, x, _ in contacto(d):
        yield x
    if cv.get("resumen"):
        yield cv["resumen"].get("titulo") or ""
        yield cv["resumen"]["texto"]
    for c in cv.get("cifras", []):
        yield c["numero"]
        yield c["texto"]
    for s in cv["secciones"]:
        yield s["titulo"]
        for it in s["items"]:
            for c in ("cargo", "lugar", "ubicacion", "inicio", "fin", "etiqueta", "texto", "fecha"):
                yield it.get(c) or ""
            yield from it.get("valores", [])
            yield from it.get("tecnologias", [])
            for b in it.get("puntos", []):
                yield b["texto"]


def afirmaciones(cv):
    """Todo lo que el CV afirma: (dónde, texto, evidencia)."""
    if cv.get("resumen"):
        yield "Resumen", cv["resumen"]["texto"], cv["resumen"].get("evidencia")
    for c in cv.get("cifras", []):
        yield f"Cifra «{c['numero']}»", f"{c['numero']} {c['texto']}", c.get("evidencia")
    for s in cv["secciones"]:
        for it in s["items"]:
            if s["tipo"] == "entradas":
                quien = f"{s['titulo']} › {it['cargo']}"
                yield quien, " ".join([it["cargo"], it.get("lugar") or "", fechas(it)]), it.get("evidencia")
                for n, b in enumerate(it.get("puntos", []), 1):
                    yield f"{quien} › punto {n}", b["texto"], b.get("evidencia")
            elif s["tipo"] == "lista":
                yield f"{s['titulo']} › {it['texto'][:40]}", f"{it['texto']} {it.get('fecha') or ''}", it.get("evidencia")


def zonas(cv):
    """El texto del CV por zona, para saber dónde aparece cada palabra clave."""
    z = {"titular": cv["datos"].get("titular") or "", "perfil": (cv.get("resumen") or {}).get("texto") or "",
         "experiencia": "", "habilidades": "", "otros": " ".join(cv["datos"].get("extra", []))}
    for s in cv["secciones"]:
        for it in s["items"]:
            if s["tipo"] == "entradas":
                z["experiencia"] += "\n" + "\n".join([it["cargo"], it.get("lugar") or "", " , ".join(it.get("tecnologias", [])),
                                                     *(b["texto"] for b in it.get("puntos", []))])
            elif s["tipo"] == "grupos":
                z["habilidades"] += f"\n{it.get('etiqueta') or ''}: {' , '.join(it['valores'])}"
            else:
                z["otros"] += "\n" + it["texto"]
    return z


def texto_cv(cv):
    return "\n".join(zonas(cv).values())


def nombre_archivo(cv, prefijo="CV"):
    base = cv["datos"]["nombre"]
    if cv.get("puesto_objetivo"):
        base += " " + cv["puesto_objetivo"]
    base = unicodedata.normalize("NFKD", base)
    base = "".join(c for c in base if not unicodedata.combining(c))
    return prefijo + "_" + re.sub(r"[^A-Za-z0-9]+", "_", base).strip("_")[:80]
