#!/usr/bin/env python3
"""Dice qué preguntarle a la persona, en orden de importancia, para no pedirle lo que ya dio.

Uso:  python faltantes.py perfil.md [--oferta oferta.json] [--plantilla marketing]
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ErrorCV, consola_utf8, leer_json, leer_perfil, normalizar  # noqa: E402
from plantillas import ALIAS, FORMATOS, nombre_formato  # noqa: E402

ESTUDIO = r"\b(universidad|instituto|bachiller|licenciad|ingenier|egresad|titulad|tecnic|secundaria|colegio|carrera|estudi|maestria|degree|university)"
IDIOMA = r"\b(ingles|english|portugues|quechua|aimara|frances|aleman|espanol|idioma)"


def buscar(perfil, oferta=None, plantilla=None):
    """Devuelve (imprescindibles, mejorarían)."""
    ya, mejor = [], []
    d, hechos = perfil.datos, perfil.hechos
    todo = normalizar(" ".join(hechos.values()))
    faltan = [n for c, n in (("nombre", "nombre como quieres que salga"), ("correo", "correo"), ("telefono", "teléfono con código de país"),
                             ("ciudad", "ciudad y país")) if not d.get(c)]
    if faltan:
        ya.append("Datos de contacto: " + ", ".join(faltan))

    for r in (oferta or {}).get("requisitos", []):
        if r.get("estado") == "preguntar":
            (ya if r.get("tipo", "excluyente") == "excluyente" else mejor).append(
                f"La oferta pide «{r['texto']}». ¿Lo has hecho en un trabajo, un curso o un proyecto? Cuéntame dónde")
        elif r.get("estado") == "falta" and r.get("tipo", "excluyente") == "excluyente" and not r.get("nota"):
            ya.append(f"«{r['texto']}» es excluyente y figura como falta. ¿Seguro que no tienes nada parecido, aunque se llame distinto?")
        elif r.get("estado") == "parcial" and not r.get("nota"):
            mejor.append(f"«{r['texto']}» lo cumples a medias: ¿hasta dónde llegaste y qué te falta?")

    grupos = {}
    for k, v in hechos.items():
        grupos.setdefault(re.sub(r"[-_]?\d+$", "", k), []).append((k, v))
    for g, items in grupos.items():
        entrada = next((v for k, v in items if re.search(r"[-_]0$", k)), None)
        if not entrada:
            continue
        nombre = entrada[:70] + ("…" if len(entrada) > 70 else "")
        if not re.search(r"\b(19|20)\d\d\b", entrada):
            ya.append(f"Fechas (mes y año de inicio y fin) de: {nombre}")
        detalle = [v for k, v in items if not re.search(r"[-_]0$", k)]
        if not detalle:
            mejor.append(f"¿Qué hiciste tú, en concreto, en: {nombre}?")
        elif not any(re.search(r"\d", v) for v in detalle):
            mejor.append(f"¿De qué tamaño era o qué cambió con tu trabajo en: {nombre}? (personas, pedidos, horas, soles; si no lo sabes, no pasa nada)")

    if not re.search(ESTUDIO, todo):
        ya.append("¿Qué estudiaste o estudias, dónde y hasta qué año?")
    if not re.search(IDIOMA, todo) and not any("idioma" in k or "ingles" in k for k in perfil.no_tiene):
        mejor.append("¿Qué idiomas manejas y qué puedes hacer con cada uno?")
    if not d.get("enlace"):
        mejor.append("¿Tienes LinkedIn, portafolio o algún trabajo que se pueda ver en línea?")
    f = FORMATOS.get(nombre_formato(plantilla or ""), {})
    if not d.get("foto"):
        if f.get("foto") == "si":
            ya.append(f"Una foto para el formato «{plantilla}»: de frente, buena luz, fondo liso y ropa de entrevista. Sin foto, uso otro formato")
        elif f.get("foto") == "opcional":
            mejor.append("¿Quieres que lleve foto? Si sí, súbela: de frente, buena luz y fondo liso")
    return ya, mejor


def main():
    consola_utf8()
    a = argparse.ArgumentParser(description="Qué falta preguntar")
    a.add_argument("perfil")
    a.add_argument("--oferta")
    a.add_argument("--plantilla", choices=[*FORMATOS, *ALIAS])
    o = a.parse_args()
    try:
        ya, mejor = buscar(leer_perfil(o.perfil), leer_json(o.oferta) if o.oferta else None, o.plantilla)
    except ErrorCV as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    if not ya and not mejor:
        print("No falta nada: ya puedes escribir el CV.")
    for titulo, xs in (("IMPRESCINDIBLE (pregúntalo antes de escribir)", ya), ("HARÍA EL CV MÁS FUERTE (máximo 3 preguntas, las que más pesen en la oferta)", mejor)):
        if xs:
            print(titulo)
            for x in xs:
                print(f"  - {x}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
