#!/usr/bin/env python3
"""Red de seguridad: saca términos de la oferta para que ninguna palabra clave se quede fuera de oferta.json.

Uso:  python palabras.py oferta.txt [--oferta oferta.json] [--perfil perfil.md]

No decide qué es importante. Lista candidatos; tú eliges cuáles son requisitos y cuáles son relleno.
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ErrorCV, como_lista, consola_utf8, contiene, leer_json, leer_perfil, normalizar  # noqa: E402

VACIAS = set("""a al algo ante antes años año aqui asi aunque bajo bien buen buena buscamos busca cada con como contar contamos crecer cual cuando
cumplir de del desde donde dos el ella ellos en enviar entre equipo es esa ese eso esta estar este esto etc experiencia experto funciones fue gran
grupo ha hacer hasta hay importante incluye indispensable interesados la laboral las lima arequipa lo los manejo mas mayor me mes meses mi minima
minimo muy no nos nuestra nuestro nuevo o ofrecemos otro otros para parte pero persona personas poder por porque postular principales profesional
puesto que quien realizar requisito requisitos responsabilidades se sea segun ser si sin sobre solo son su sus tambien tener todo todos trabajar trabajo
tu un una uno unos valorara valoramos ya you your we our the and for with of to in on is are be will an or as at from that this have has must nice
years year plus strong work working team role job about what who how can need needs looking experience requirements responsibilities deseable deseado
excluyente conocimiento conocimientos nivel basico intermedio avanzado empresa area areas vacante jornada completa horario sueldo beneficios
""".split())


def candidatos(texto):
    """[(término, veces)] de más a menos probable."""
    c, forma = Counter(), {}

    def suma(t, peso):
        t = t.strip(" .,:;()/-")
        n = normalizar(t)
        if len(n) < 2 or n in VACIAS or n.isdigit():
            return
        c[n] += peso
        forma.setdefault(n, t)

    for linea in texto.splitlines():
        if linea.strip() and linea.strip() == linea.strip().upper() and len(linea.split()) > 3:
            linea = linea.lower()  # un título en mayúsculas no es una lista de siglas
        # Nombres propios, siglas y herramientas: Power BI, SAP, Google Ads, C++, A-IIIc
        for m in re.finditer(r"(?<![\w.])(?:[A-ZÁÉÍÓÚÑ][\w+#]*(?:-[A-Z][\w]*)?|[a-z]+[A-Z]\w*)(?:\s+(?:[A-ZÁÉÍÓÚÑ][\w+#]*|\d{1,4}\b))*", linea):
            t = m[0]
            inicio = not linea[:m.start()].strip(" -*•·\t") or linea[:m.start()].rstrip().endswith((".", ":"))
            simple = re.fullmatch(r"[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+", t)
            if inicio and simple:
                continue  # solo es la mayúscula de comienzo de frase
            if inicio and " " in t and re.fullmatch(r"[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+", t.split()[0]) and normalizar(t.split()[0]) in VACIAS:
                t = t.split(" ", 1)[1]
            suma(t, 3)
        for w in re.findall(r"[a-záéíóúüñ]{5,}", linea.lower()):
            suma(w, 1)
        for w in re.findall(r"\b([a-záéíóúüñ]{4,} (?:de |en |del )?[a-záéíóúüñ]{4,})\b", linea.lower()):
            if not set(normalizar(w).split()) - {"de", "en", "del"} & VACIAS:
                suma(w, 1)
    return [(forma[n], v) for n, v in c.most_common() if v >= 2]


def main():
    consola_utf8()
    a = argparse.ArgumentParser(description="Candidatos a palabra clave de una oferta")
    a.add_argument("texto")
    a.add_argument("--oferta", help="oferta.json, para marcar lo que ya está")
    a.add_argument("--perfil")
    o = a.parse_args()
    try:
        ruta = Path(o.texto)
        if not ruta.is_file():
            raise ErrorCV(f"No existe el archivo: {ruta}")
        lista = candidatos(ruta.read_text(encoding="utf-8-sig"))
        ya = ""
        if o.oferta:
            of = leer_json(o.oferta)
            ya = "\n".join([x for r in of.get("requisitos", []) for x in [r.get("texto", ""), *como_lista(r.get("terminos"))]]
                           + [x for k in of.get("palabras_clave", []) for x in [k.get("termino") or "", *como_lista(k.get("variantes"))]] + [of.get("puesto", "")])
        pf = "\n".join(leer_perfil(o.perfil).hechos.values()) if o.perfil else ""
    except ErrorCV as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    sueltos = [(t, v) for t, v in lista if not contiene(t, ya)]
    print("TÉRMINOS DE LA OFERTA" + (" QUE AÚN NO ESTÁN EN oferta.json" if o.oferta else ""))
    for t, _ in sueltos[:40]:
        print(f"  {t}" + ("   (está en el perfil)" if pf and contiene(t, pf) else ""))
    if not sueltos:
        print("  Ninguno: está todo cubierto.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
