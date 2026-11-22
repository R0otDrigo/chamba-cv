#!/usr/bin/env python3
"""Genera la postulación completa: CV con diseño, versión para portales, carta y guía.

    python generar.py cv.json --salida postulacion

Junto a cv.json busca oferta.json, carta.json y guia.json; usa los que encuentre.

    --plantilla marketing     prueba otro formato sin tocar cv.json
    --galeria                 tu CV en los 12 formatos, en una sola imagen, para elegir
    --vista                   guarda una imagen de cada página, para revisarla a ojo
    --formatos                lista los formatos
"""
import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ErrorCV, cargar_cv, consola_utf8, leer_json, nombre_archivo  # noqa: E402
from plantillas import ALIAS, FORMATOS, ficha, nombre_formato  # noqa: E402


def a_imagenes(pdf, ancho=1000):
    try:
        import pypdfium2
    except ImportError:
        raise ErrorCV("Para ver imágenes falta pypdfium2: pip install pypdfium2")
    doc = pypdfium2.PdfDocument(str(pdf))
    try:
        return [p.render(scale=ancho / p.get_width()).to_pil().convert("RGB") for p in doc]
    finally:
        doc.close()


def galeria(cv, base, destino, columnas=4, ancho=470):
    from motor_pdf import FUENTES, calcular_holgura, generar_pdf
    from PIL import Image, ImageDraw, ImageFont
    letra = ImageFont.truetype(str(FUENTES / "Figtree-Bold.ttf"), 26)
    hojas = []
    with tempfile.TemporaryDirectory() as tmp:
        for f in FORMATOS:
            pdf = Path(tmp) / f"{f}.pdf"
            generar_pdf(cv, pdf, base, f, calcular_holgura(cv, base, f))
            hojas.append((f, a_imagenes(pdf, ancho)[0]))
    alto = max(h.height for _, h in hojas)
    filas = -(-len(hojas) // columnas)
    lienzo = Image.new("RGB", (columnas * (ancho + 30) + 30, filas * (alto + 74) + 20), "#E4E7EA")
    d = ImageDraw.Draw(lienzo)
    for i, (nombre, h) in enumerate(hojas):
        x, y = 30 + (i % columnas) * (ancho + 30), 58 + (i // columnas) * (alto + 74)
        d.text((x, y - 38), nombre, font=letra, fill="#1D242B")
        lienzo.paste(h, (x, y))
    lienzo.save(destino)


def opcional(base, nombre):
    r = Path(base) / nombre
    return leer_json(r) if r.is_file() else None


def informe(r, cv):
    maximo = cv.get("paginas_max", 1)
    print(f"      {r['paginas']} página(s) de {maximo}; la última está llena al {r['ultima_llena']:.0%}")
    if r["paginas"] > maximo:
        print(f"      SE PASA: sobran unas {r['lineas_ultima']} líneas. Quita lo que menos le importe a esta oferta.")
    elif r["paginas"] == 1 and r["ultima_llena"] < 0.7:
        print("      Queda bastante blanco: ¿falta contar algo que sirva para esta oferta?")
    elif r["paginas"] > 1 and r["ultima_llena"] < 0.35:
        print("      La última página va casi vacía: recorta un poco o complétala.")


def main():
    consola_utf8()
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("cv", nargs="?")
    a.add_argument("--salida", default="postulacion")
    a.add_argument("--plantilla", choices=[*FORMATOS, *ALIAS])
    a.add_argument("--solo", choices=["pdf", "docx"], help="genera el CV en un solo tipo de archivo")
    a.add_argument("--sin-portal", action="store_true", help="no crear la versión para portales")
    a.add_argument("--galeria", action="store_true")
    a.add_argument("--vista", action="store_true")
    a.add_argument("--formatos", action="store_true")
    o = a.parse_args()
    if o.formatos:
        for n, f in FORMATOS.items():
            print(f"{n:<11} foto: {f['foto']:<9} {f['para']}")
        return 0
    if not o.cv:
        a.error("falta cv.json")
    try:
        from motor_pdf import calcular_holgura, generar_pdf
        cv = cargar_cv(o.cv)
        base, sal = Path(o.cv).resolve().parent, Path(o.salida)
        sal.mkdir(parents=True, exist_ok=True)
        if o.galeria:
            galeria(cv, base, sal / "galeria.png")
            print(f"Tu CV en {len(FORMATOS)} formatos: {sal / 'galeria.png'}")
            return 0
        plantilla = nombre_formato(o.plantilla or cv.get("plantilla") or "moderno")
        f, foto = FORMATOS[plantilla], cv["datos"].get("foto")
        if foto and f["foto"] == "no":
            print(f"Nota: el formato «{plantilla}» no lleva foto, así que no la puse.")
        if not foto and f["foto"] == "si":
            print(f"Nota: «{plantilla}» luce más con foto. Pídesela a la persona o usa otro formato.")
        if cv.get("cifras") and not f.get("cifras"):
            print(f"Nota: «{plantilla}» no muestra la franja de cifras; que estén también en los puntos.")
        nombre, vistas = nombre_archivo(cv), []

        def hacer(plant, archivo, rotulo, datos_cv):
            h = calcular_holgura(datos_cv, base, plant)
            if o.solo != "docx":
                r = generar_pdf(datos_cv, sal / f"{archivo}.pdf", base, plant, h)
                print(f"{rotulo} PDF:  {sal / (archivo + '.pdf')}")
                informe(r, datos_cv)
                vistas.append(sal / f"{archivo}.pdf")
            if o.solo != "pdf":
                from motor_word import generar_docx
                generar_docx(datos_cv, sal / f"{archivo}.docx", base, plant, h)
                print(f"{rotulo} Word: {sal / (archivo + '.docx')}")

        hacer(o.plantilla, nombre, "CV", cv)
        if not o.sin_portal and (not f["portal"] or (foto and f["foto"] != "no")):
            # Misma información y mismo color, en una sola columna y sin foto.
            limpio = {**cv, "plantilla": cv.get("plantilla_portal") or "moderno", "color": ficha(cv, o.plantilla)["color"],
                      "datos": {k: v for k, v in cv["datos"].items() if k != "foto"}}
            hacer(None, nombre + "_portal", "Para portales,", limpio)
        carta, guia, oferta = (opcional(base, x) for x in ("carta.json", "guia.json", "oferta.json"))
        if carta:
            from extras import carta_docx, carta_pdf, validar_carta
            validar_carta(carta)
            n = nombre_archivo(cv, "Carta")
            pag = carta_pdf(cv, carta, sal / f"{n}.pdf", o.plantilla)
            carta_docx(cv, carta, sal / f"{n}.docx", o.plantilla)
            print(f"Carta: {sal / (n + '.pdf')} y .docx" + ("" if pag == 1 else f"  (ocupa {pag} páginas: recórtala a una)"))
            vistas.append(sal / f"{n}.pdf")
        if guia:
            from extras import guia_pdf, validar_guia
            validar_guia(guia)
            guia_pdf(cv, guia, oferta, sal / "Guia_postulacion.pdf", guia.get("idioma", "es"))
            print(f"Guía (es para ti, no se envía): {sal / 'Guia_postulacion.pdf'}")
            vistas.append(sal / "Guia_postulacion.pdf")
            if guia.get("mensaje"):
                m = guia["mensaje"]
                (sal / "mensaje.txt").write_text((f"Asunto: {m['asunto']}\n\n" if m.get("asunto") else "") + m["cuerpo"] + "\n", encoding="utf-8")
                print(f"Mensaje para copiar: {sal / 'mensaje.txt'}")
        if o.vista:
            carpeta = sal / "vistas"
            carpeta.mkdir(exist_ok=True)
            for v in vistas:
                for i, img in enumerate(a_imagenes(v), 1):
                    img.save(carpeta / f"{v.stem}_{i}.png")
            print(f"Imágenes para revisar: {carpeta}")
    except ErrorCV as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
