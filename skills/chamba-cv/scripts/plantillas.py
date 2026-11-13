"""Los 12 formatos. Cada uno es una ficha de medidas y decisiones; los motores de PDF y Word la leen.

Medidas en puntos. Para crear uno nuevo: copia la ficha más parecida, cambia valores y mira el resultado.
"""

import re

# foto: "no" (el formato no la lleva), "opcional" o "si" (el diseño la espera, pero funciona sin ella)
# portal: True si es una sola columna, lo más seguro para formularios de empleo
FORMATOS = {
    "harvard": dict(
        para="Estudiantes, recién egresados, becas, consultoría y finanzas", foto="no", portal=True,
        fuente="EB Garamond", suplente="Garamond", tam=11.3, alto=13.5, margen=(56, 46, 56, 42), color="#111111",
        cabecera="centrada", nombre=21, contacto="linea", separador="•",
        seccion="centrada", sec=12.6, aire=8.5, entrada="organizacion"),
    "oxford": dict(
        para="Reino Unido, derecho, sector público y perfiles con dos páginas", foto="no", portal=True,
        fuente="Source Serif 4", suplente="Cambria", tam=10.1, alto=13.8, margen=(54, 50, 54, 46), color="#14294D",
        cabecera="partida", nombre=25, contacto="derecha",
        seccion="regla", sec=12.4, aire=11.5, entrada="corrida", pie=True),
    "tech": dict(
        para="Software, datos, ciberseguridad e ingeniería: mucho contenido en una página", foto="no", portal=True,
        fuente="Instrument Sans", suplente="Arial", tam=9.6, alto=12.6, margen=(46, 40, 46, 36), color="#0B6E4F",
        cabecera="izquierda", nombre=23, contacto="linea", separador="|",
        seccion="linea_lado", sec=10.8, aire=8.5, entrada="tecnica"),
    "academico": dict(
        para="Investigación, docencia universitaria y posgrado, sin límite de páginas", foto="no", portal=True,
        fuente="Source Serif 4", suplente="Cambria", tam=10.2, alto=14, margen=(58, 54, 58, 50), color="#2F4858",
        cabecera="izquierda", nombre=22, contacto="linea", separador="|",
        seccion="regla_arriba", sec=11.6, aire=13, entrada="cargo", fecha_izq=84, numerar=True, pie=True),
    "moderno": dict(
        para="Casi cualquier rubro: administración, salud, ventas, oficios", foto="opcional", portal=True,
        fuente="Albert Sans", suplente="Calibri", tam=10, alto=13.6, margen=(50, 44, 50, 40), color="#0F5C6E",
        cabecera="foto_izquierda", nombre=27, contacto="linea", separador="|", forma="circulo", lado=72,
        seccion="regla", sec=13, aire=10.5, entrada="cargo"),
    "suizo": dict(
        para="Diseño, arquitectura, producto y empresas remotas", foto="opcional", portal=True,
        fuente="Hanken Grotesk", suplente="Helvetica", tam=9.8, alto=13.8, margen=(50, 48, 50, 42), color="#D0211C",
        cabecera="gigante", nombre=40, contacto="linea", separador="   ", forma="cuadrado", lado=88,
        seccion="columna", sec=10.2, col=112, aire=15, entrada="cargo"),
    "ejecutivo": dict(
        para="Jefaturas, gerencias, banca, administración y ventas corporativas", foto="si", portal=False,
        fuente="Work Sans", suplente="Segoe UI", titulo="Work Sans Light", tam=9.4, alto=13.4,
        margen=(34, 46, 40, 40), color="#1F2D3A", acento="#96692A",
        cabecera="principal", nombre=30, contacto="lateral", forma="circulo", lado=112,
        lateral="izquierda", ancho_lat=182, fondo_lat="#1F2D3A", tinta_lat="#F2F4F6", valores="lineas",
        seccion="barra_corta", sec=12.4, aire=12.5, entrada="cargo"),
    "marketing": dict(
        para="Marketing, publicidad, ventas, redes y contenido: los números van arriba", foto="si", portal=False,
        fuente="DM Sans", suplente="Arial", titulo="Bricolage Grotesque", tam=9.4, alto=13.2,
        margen=(42, 34, 42, 36), color="#2B2BC8", acento="#FFE15A", tinta="#17163B",
        cabecera="banda", nombre=38, contacto="linea", separador="  ", forma="redondeado", lado=112,
        lateral="derecha", ancho_lat=150, fondo_lat=None, tinta_lat="#17163B", valores="fichas", ficha="#E8E8FB",
        seccion="resaltada", sec=14.5, aire=12, entrada="cargo", cifras=True),
    "creativo": dict(
        para="Diseño, moda, cultura, comunicación y gastronomía", foto="si", portal=False,
        fuente="DM Sans", suplente="Arial", titulo="Instrument Serif", tam=9.4, alto=13.6,
        margen=(42, 38, 42, 38), color="#33205C", acento="#E6DEF6", tinta="#241742",
        cabecera="editorial", nombre=56, contacto="lateral", forma="alto", lado=150,
        lateral="izquierda", ancho_lat=150, fondo_lat=None, tinta_lat="#241742", valores="lineas",
        seccion="titular", sec=20, aire=13, entrada="cargo"),
    "berlin": dict(
        para="Alemania, Austria y Suiza (Lebenslauf), y perfiles donde importa la cronología", foto="opcional", portal=True,
        fuente="Archivo", suplente="Arial", tam=9.7, alto=13.6, margen=(56, 50, 50, 44), color="#24506F",
        cabecera="ficha", nombre=24, contacto="tabla", forma="retrato", lado=96,
        seccion="regla", sec=11.8, aire=12, entrada="cargo", fecha_izq=104),
    "retrato": dict(
        para="Latinoamérica cuando piden foto: salud, educación, administración, sector público", foto="si", portal=True,
        fuente="Caladea", suplente="Cambria", tam=10.1, alto=13.6, margen=(52, 44, 52, 40), color="#7A1F33",
        cabecera="foto_izquierda", nombre=24, contacto="pila", forma="retrato", lado=86, marco=True,
        seccion="franja", sec=11.4, franja="#F4EAEC", aire=9.5, entrada="cargo"),
    "linea": dict(
        para="Trayectorias que cuentan una historia: educación, proyectos sociales, cambio de rubro", foto="opcional", portal=False,
        fuente="Figtree", suplente="Calibri", tam=9.9, alto=13.6, margen=(50, 44, 50, 40), color="#A92C63",
        cabecera="foto_derecha", nombre=29, contacto="linea", separador="|", forma="circulo", lado=86,
        seccion="simple", sec=13.6, aire=11.5, entrada="cargo", fecha_izq=88, tiempo=True),
}

# Nombres de la versión 1, para que un cv.json antiguo siga funcionando.
ALIAS = {"clasico": "harvard", "compacto": "tech", "margen": "berlin"}

ETIQUETAS = {
    "es": dict(perfil="Perfil", contacto="Contacto", correo="Correo", telefono="Teléfono", ubicacion="Ubicación",
               herramientas="Herramientas", pagina="página"),
    "en": dict(perfil="Summary", contacto="Contact", correo="Email", telefono="Phone", ubicacion="Location",
               herramientas="Tools", pagina="page"),
    "pt": dict(perfil="Perfil", contacto="Contato", correo="E-mail", telefono="Telefone", ubicacion="Localização",
               herramientas="Ferramentas", pagina="página"),
    "de": dict(perfil="Kurzprofil", contacto="Kontakt", correo="E-Mail", telefono="Telefon", ubicacion="Ort",
               herramientas="Werkzeuge", pagina="Seite"),
    "fr": dict(perfil="Profil", contacto="Contact", correo="E-mail", telefono="Téléphone", ubicacion="Lieu",
               herramientas="Outils", pagina="page"),
    "it": dict(perfil="Profilo", contacto="Contatti", correo="E-mail", telefono="Telefono", ubicacion="Luogo",
               herramientas="Strumenti", pagina="pagina"),
}


def nombre_formato(nombre):
    return ALIAS.get(nombre, nombre)


def ficha(cv, plantilla=None, holgura=0.0):
    """La ficha del formato con los cambios del cv.json y la holgura aplicada.

    holgura > 0 agranda letra y espacios cuando sobra página; < 0 solo junta espacios, nunca achica la letra.
    """
    f = dict(FORMATOS[nombre_formato(plantilla or cv.get("plantilla") or "moderno")])
    f["nombre_formato"] = nombre_formato(plantilla or cv.get("plantilla") or "moderno")
    if cv.get("color") and not plantilla:
        if f.get("fondo_lat") == f["color"]:
            f["fondo_lat"] = cv["color"]
        f["color"] = cv["color"]
    f.setdefault("tinta", "#1B1B1D")
    f.setdefault("titulo", f["fuente"])
    f.setdefault("acento", f["color"])
    f["tam"] += 0.8 * max(holgura, 0)
    f["alto"] *= 1 + (0.16 if holgura > 0 else 0.12) * holgura
    f["aire"] *= 1 + (0.9 if holgura > 0 else 0.6) * holgura
    f["aire_punto"] = 1.6 + 1.6 * holgura
    f["et"] = ETIQUETAS.get((cv.get("idioma") or "es")[:2], ETIQUETAS["en"])
    return f


def marcas(cv):
    """Las fechas que van en la columna izquierda."""
    from comun import fechas
    for s in cv["secciones"]:
        for it in s["items"]:
            yield fechas(it)
            yield it.get("fecha") or ""


def etiquetas(cv, f):
    """Los rótulos en negrita que comparten esa columna."""
    for s in cv["secciones"]:
        for it in s["items"]:
            yield it.get("etiqueta") or ""


def es_publicacion(seccion):
    return bool(re.search(r"public|papers?|art[ií]culos|ponencias", seccion["titulo"], re.I))


def va_al_lado(seccion):
    """¿Esta sección va en la columna angosta? Se puede forzar con «lateral» en cv.json."""
    if isinstance(seccion.get("lateral"), bool):
        return seccion["lateral"]
    if seccion["tipo"] == "lista":
        its = seccion["items"]
        return not es_publicacion(seccion) and len(its) <= 5 and all(len(i["texto"]) <= 80 for i in its)
    return seccion["tipo"] == "grupos"


def lugar_primero(seccion):
    """En Harvard la institución va antes que el cargo, menos en los proyectos."""
    return not re.search(r"proye[ck]t|projet|project|projeto|progett", seccion["titulo"], re.I)
