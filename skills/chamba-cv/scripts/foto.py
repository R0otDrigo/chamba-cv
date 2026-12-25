#!/usr/bin/env python3
"""Recorta la foto del CV centrada en la cara. No retoca nada: solo gira, recorta y cambia el tamaño.

Uso:  python foto.py foto.jpg --ver vista.png [--centro 0.5,0.38] [--zoom 1.2]

Si está OpenCV, encuentra la cara sola. Si no, mira la foto y pasa --centro (0,0 es arriba a la izquierda).
"""
import argparse
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ErrorCV, consola_utf8  # noqa: E402

PROPORCION = {"circulo": 1.0, "cuadrado": 1.0, "redondeado": 1.0, "retrato": 4 / 5, "alto": 3 / 4}
# Qué parte del alto del recorte ocupa la cara, y a qué altura queda su centro.
CARA = {"circulo": (0.5, 0.48), "cuadrado": (0.52, 0.45), "redondeado": (0.52, 0.45), "retrato": (0.46, 0.42), "alto": (0.42, 0.42)}


def abrir(ruta):
    try:
        from PIL import Image, ImageOps
    except ImportError:
        raise ErrorCV("Falta Pillow. Instálalo con: pip install pillow")
    if not Path(ruta).is_file():
        raise ErrorCV(f"No encuentro la foto: {ruta}")
    try:
        img = ImageOps.exif_transpose(Image.open(ruta))
        if img.mode in ("RGBA", "LA", "P"):
            capa = img.convert("RGBA")
            fondo = Image.new("RGB", capa.size, "white")
            fondo.paste(capa, mask=capa.getchannel("A"))
            return fondo
        return a_srgb(img).convert("RGB")
    except ErrorCV:
        raise
    except Exception as e:
        raise ErrorCV(f"No pude abrir la foto {Path(ruta).name}: {e}. Prueba con un JPG o PNG")


def a_srgb(img):
    """Las fotos de celular suelen traer Display P3; sin esto la piel sale apagada."""
    perfil = img.info.get("icc_profile")
    if not perfil:
        return img
    try:
        from PIL import ImageCms
        return ImageCms.profileToProfile(img, ImageCms.ImageCmsProfile(io.BytesIO(perfil)),
                                         ImageCms.createProfile("sRGB"), outputMode="RGB")
    except Exception:
        return img


def buscar_cara(img):
    """(centro_x, centro_y, alto) de la cara más grande, en fracciones de la imagen; None si no se puede."""
    try:
        import cv2
        import numpy as np
        ruta = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        if not ruta.is_file():
            return None
        gris = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2GRAY)
        esc = 640 / max(gris.shape)
        if esc < 1:
            gris = cv2.resize(gris, None, fx=esc, fy=esc, interpolation=cv2.INTER_AREA)
        lado = min(gris.shape) // 8
        caras = cv2.CascadeClassifier(str(ruta)).detectMultiScale(gris, 1.1, 6, minSize=(lado, lado))
        if len(caras) == 0:
            return None
        x, y, w, h = max(caras, key=lambda c: c[2] * c[3])
        al, an = gris.shape
        return (x + w / 2) / an, (y + h / 2) / al, h * 1.18 / al
    except Exception:
        return None


def recortar(img, forma, centro=None, zoom=1.0, alto_px=720):
    w, h = img.size
    prop = PROPORCION[forma]
    cara = None if centro else buscar_cara(img)
    if cara:
        cx, cy, ch = cara
        ocupa, altura = CARA[forma]
        ah = min(ch * h / ocupa / zoom, h, w / prop)
        cx, arriba = cx * w, cy * h - ah * altura
    else:
        ah = min(h, w / prop) / max(zoom, 1)  # alejar más que la foto entera dejaría bordes negros
        fx, fy = centro or (0.5, 0.4)
        cx, arriba = fx * w, fy * h - ah * (0.45 if centro else 0.4)
    aw = ah * prop
    izq = min(max(cx - aw / 2, 0), w - aw)
    arriba = min(max(arriba, 0), h - ah)
    from PIL import Image
    rec = img.crop((round(izq), round(arriba), round(izq + aw), round(arriba + ah)))
    return rec.resize((round(alto_px * prop), alto_px), Image.LANCZOS)


def con_forma(img, forma, fondo=None, radio=0.13):
    """PNG con las esquinas transparentes (o del color de fondo), para Word y vistas previas."""
    from PIL import Image, ImageDraw
    if forma not in ("circulo", "redondeado"):
        return img
    w, h = img.size
    m = Image.new("L", (w * 3, h * 3), 0)
    d = ImageDraw.Draw(m)
    if forma == "circulo":
        d.ellipse((0, 0, w * 3 - 1, h * 3 - 1), fill=255)
    else:
        d.rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), radius=int(w * 3 * radio), fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    if fondo:
        base = Image.new("RGB", (w, h), fondo)
        base.paste(img, mask=m)
        return base
    sal = img.convert("RGBA")
    sal.putalpha(m)
    return sal


def revisar(img):
    """Avisos sobre la calidad de la foto. Nunca opina sobre la persona."""
    avisos = []
    w, h = img.size
    if min(w, h) < 400:
        avisos.append(f"La foto es chica ({w}×{h}); se verá borrosa impresa. Pide una de al menos 600×750")
    gris = img.convert("L").resize((64, 64))
    media = sum(gris.tobytes()) / 4096
    if media < 60:
        avisos.append("La foto está muy oscura")
    elif media > 225:
        avisos.append("La foto está muy clara, casi quemada")
    if w > h * 1.25:
        avisos.append("Es una foto horizontal: revisa que el recorte no corte la cabeza")
    return avisos


def leer_config(datos):
    """datos.foto puede ser «foto.jpg» o {"archivo": ..., "centro": [x, y], "zoom": 1.2}."""
    f = datos.get("foto")
    if not f:
        return None
    if isinstance(f, str):
        f = {"archivo": f}
    return f["archivo"], tuple(f["centro"]) if f.get("centro") else None, float(f.get("zoom") or 1)


def main():
    consola_utf8()
    a = argparse.ArgumentParser(description="Previsualiza el recorte de la foto del CV")
    a.add_argument("foto")
    a.add_argument("--ver", default="vista_foto.png")
    a.add_argument("--centro", help="x,y de la cara, de 0 a 1")
    a.add_argument("--zoom", type=float, default=1.0)
    o = a.parse_args()
    try:
        if not 0.5 <= o.zoom <= 4:
            raise ErrorCV("--zoom: un número entre 0.5 y 4")
        img = abrir(o.foto)
        centro = None
        if o.centro:
            try:
                centro = tuple(float(x) for x in o.centro.split(","))
                assert len(centro) == 2 and all(0 <= x <= 1 for x in centro)
            except (ValueError, AssertionError):
                raise ErrorCV("--centro va así: 0.5,0.38 (los dos números entre 0 y 1)")
        from PIL import Image
        hoja, x = Image.new("RGB", (1600, 440), "white"), 20
        for forma in ("circulo", "redondeado", "retrato", "alto"):
            r = con_forma(recortar(img, forma, centro, o.zoom, 400), forma, "white")
            hoja.paste(r, (x, 20))
            x += r.width + 20
        hoja.crop((0, 0, x, 440)).save(o.ver)
        if centro:
            print("Cara: centro indicado a mano")
        else:
            print("Cara: encontrada" if buscar_cara(img) else "Cara: no la pude ubicar; mira la foto y usa --centro")
        for av in revisar(img):
            print(f"AVISO: {av}")
        print(f"Vista previa: {o.ver}")
    except ErrorCV as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
