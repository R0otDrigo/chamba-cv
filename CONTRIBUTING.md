# Aportar

## Sin programar

- **Tu carrera u oficio:** edita [`carreras.md`](skills/chamba-cv/references/carreras.md). Qué se mira primero, qué demuestra que alguien sabe trabajar y qué conviene preguntar. Cinco líneas bastan.
- **Tu país:** edita [`paises.md`](skills/chamba-cv/references/paises.md). Si es una regla y no una costumbre, pon el enlace.
- **Un CV que salió mal:** abre un issue con datos cambiados. Nunca subas datos reales de nadie.

## Un formato nuevo

1. Copia la ficha más parecida en [`plantillas.py`](skills/chamba-cv/scripts/plantillas.py) y cambia los valores.
2. Agrégalo a la tabla de [`formatos.md`](skills/chamba-cv/references/formatos.md).
3. Genera los ejemplos y míralos en PDF y en Word. Las pruebas revisan el texto, no la vista.

Que tenga un motivo para existir: un rubro, un país o una situación que los demás no cubren. Sin iconos que reemplacen palabras ni barras de nivel.

## Con código

```bash
pip install -r skills/chamba-cv/scripts/requirements.txt
python -m unittest discover tests
```

Si corriges un error del verificador, agrega la prueba que lo habría detectado.

## Lo que no entra

Puntajes ATS, texto oculto, retoque o generación de fotos, ni nada que ayude a poner en el CV algo que la persona no hizo.
