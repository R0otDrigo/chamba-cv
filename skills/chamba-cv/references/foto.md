# La foto

## ¿Va o no va?

1. La oferta la pide: va.
2. El país no la usa (Estados Unidos, Canadá, Reino Unido, Irlanda, Australia): no va, aunque la persona la haya subido. Explícale por qué.
3. Lo demás: pregúntale. En Perú y casi toda Latinoamérica es opcional.

Si no la quiere, no insistas y elige un formato que se vea bien sin ella.

## Recorte

```bash
python <skill>/scripts/foto.py foto.jpg --ver vista_foto.png
```

Busca la cara, la centra y muestra los cuatro recortes que usan los formatos. **Abre `vista_foto.png` y mírala.** Si la cara queda descentrada o cortada, o el script dice que no la encontró, mira la foto original, calcula dónde está el centro de la cara y pásalo:

```bash
python <skill>/scripts/foto.py foto.jpg --centro 0.52,0.36 --zoom 1.3 --ver vista_foto.png
```

`0,0` es arriba a la izquierda y `1,1` abajo a la derecha. Cuando quede bien, copia esos valores en `datos.foto` de `cv.json`.

## Qué pedir

«De frente, de la mitad del pecho para arriba, con luz de ventana, fondo liso y la ropa que llevarías a la entrevista. Con el celular está bien. Que no sea selfie de cerca ni recorte de una foto grupal.»

Avísale si la foto está oscura, borrosa o muy chica. Habla de la foto, nunca de su cara, su cuerpo o su edad.

## Lo que no se hace

- No retoques, no «mejores» y no cambies fondo, ropa ni rasgos. La foto tiene que parecerse a quien llega a la entrevista.
- No generes una foto con IA.
- Si en la foto hay otra persona o parece ser de alguien más, pregunta antes de usarla.
