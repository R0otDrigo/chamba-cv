# Leer la oferta y sacar sus palabras clave

## 1. Separa lo que piden

Una oferta mezcla cuatro cosas. Solo las dos primeras van a `oferta.json`:

1. **Excluyentes.** «Indispensable», «requisito», «mínimo», «must have», y todo lo que sea legal: colegiatura, licencia, título habilitante.
2. **Deseables.** «Deseable», «plus», «se valorará», «nice to have».
3. **Funciones.** Dicen qué hará cada día. Sirven para elegir qué experiencias contar y en qué orden.
4. **Relleno.** «Ambiente dinámico», «trabajo en equipo». No lo copies al CV; si importa, se demuestra con un hecho.

Si no queda claro si algo es excluyente, mira cuántas veces aparece y si está en el título. Marca la duda en `nota`.

## 2. Pon estado a cada requisito

| Estado | Cuándo |
|---|---|
| `cumple` | Hay un hecho que lo demuestra y la persona podría hablar de él cinco minutos |
| `parcial` | Lo ha tocado en curso, en menor nivel o con una herramienta parecida |
| `falta` | No hay nada, o solo «lo he escuchado» |
| `preguntar` | El perfil no lo dice. Va a la lista de preguntas |

Pregunta antes de marcar `falta`: a veces solo lo llama con otro nombre.

## 3. Palabras clave

Son las palabras con las que alguien, o un buscador, encontraría este CV. Salen de cuatro sitios, en este orden:

1. **El nombre del puesto.** Va en el titular si describe de verdad lo que la persona es o hace. «Egresada de Industrial, asistente de logística» si aún no ha tenido el cargo.
2. **Los requisitos**: herramientas, títulos, certificados, normas.
3. **Las funciones**: los verbos y cosas que se repiten («recompra», «conciliaciones», «turnos rotativos»).
4. **Ofertas parecidas**: lo que casi todas piden y esta quizá no escribió.

**Usa la palabra de la oferta donde sea verdad.** Si dice «conciliaciones bancarias» y la persona cuenta «cuadraba los bancos», en el CV va «conciliaciones bancarias»: es lo mismo en el idioma del que lee. Si dice «Power BI» y la persona usa Tableau, va Tableau.

**Dónde ponerlas.** Una indispensable debería verse dos veces: arriba (titular o perfil) y dentro de un punto que la demuestre. En la lista de habilidades sola convence poco. Más de seis veces suena a relleno.

**Siglas:** escribe la sigla y el nombre completo la primera vez, porque no sabes cuál van a buscar: «Seguridad y Salud en el Trabajo (SST)».

**Blandas** («proactivo», «trabajo en equipo»): no se copian. Se demuestran con un hecho.

`palabras.py` lista términos de la oferta que no pasaste a `oferta.json`. Es una red de seguridad: tú decides cuáles importan.

## 4. ¿Vale la pena postular?

Da tu opinión sin adornos:

- **Cumple casi todo lo excluyente:** sí, y el CV pone eso arriba.
- **Falta un excluyente que se aprende** (una herramienta, meses de experiencia): sí, sabiendo que preguntarán. Prepara la respuesta.
- **Falta uno legal o que no se suple** (título, colegiatura, licencia): probablemente lo descarten. Dilo y sugiere el puesto cercano al que sí llega.
- **Faltan la mayoría:** cuesta más de lo que rinde. Propón otra búsqueda.

## 5. Señales de estafa

Avisa si la oferta pide pagar por capacitación, uniforme o trámite, pide datos bancarios o fotos del documento antes de entrevistar, ofrece un sueldo muy por encima del mercado sin funciones claras, o escribe desde un correo que no es de la empresa.
