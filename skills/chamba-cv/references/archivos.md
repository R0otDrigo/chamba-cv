# Formatos de archivo

## perfil.md

Markdown libre. Por programa solo se leen dos cosas:

- **Los datos de arriba**, uno por línea: `nombre`, `correo`, `telefono`, `ciudad`, `enlaces`, `foto`, `idioma`.
- **Los hechos**: `- [id] texto`. El id lleva letras, números y guiones, y no se repite. Un hecho puede seguir en la línea siguiente si empieza con dos espacios.

Numera cada experiencia desde 0: `alm-0` dice qué fue, dónde y de cuándo a cuándo; `alm-1`, `alm-2`… lo que hizo ahí. Con eso `faltantes.py` sabe qué preguntar.

```markdown
# Perfil de Valeria Quispe
idioma: es
nombre: Valeria Quispe Ramos
correo: valeria@example.com
telefono: +51 900 000 000
ciudad: Arequipa, Perú
enlaces: linkedin.com/in/ejemplo

## Formación
- [edu-1] Ingeniería Industrial, Universidad Ejemplo, Arequipa, 2021 a 2025, egresada

## Trabajo
- [alm-0] Practicante de almacén en Textiles Andinos, Arequipa, de marzo 2025 a diciembre 2025
- [alm-1] En Textiles Andinos pasé el control de stock de cuaderno a Excel, con 1200 códigos
- [alm-2] El conteo mensual bajó de 3 días a 1 (lo sabe porque ella lo hacía)

## Herramientas
- [her-1] Excel con tablas dinámicas y Power Query, lo usa cada semana

## Cursos
- [cur-1] Gestión de inventarios, Instituto Ejemplo, 2025, 40 horas

## No sabe o no tiene
- [no-sap] SAP: solo lo vio en una charla, no lo ha usado
```

Los ids que empiezan con `no-` anotan lo que la persona **no** sabe o no tiene. Sirven para no volver a preguntar, y el verificador nunca los acepta como respaldo.

Anota el nivel real de cada herramienta: decide qué entra al CV y qué se puede defender en la entrevista.

## oferta.json

```json
{
  "puesto": "Asistente de Logística",
  "empresa": "Distribuidora Ejemplo",
  "requisitos": [
    {
      "texto": "Manejo de Excel intermedio",
      "tipo": "excluyente",
      "estado": "cumple",
      "terminos": ["Excel", "tablas dinámicas"],
      "evidencia": ["her-1"]
    },
    {
      "texto": "Experiencia con SAP MM",
      "tipo": "deseable",
      "estado": "falta",
      "terminos": ["SAP MM"],
      "nota": "Solo lo vio en una charla"
    }
  ],
  "palabras_clave": [
    {"termino": "control de stock", "variantes": ["stock"], "origen": "oferta", "evidencia": ["alm-1"]},
    {"termino": "conteo", "variantes": ["inventario cíclico"], "origen": "puestos similares", "evidencia": ["alm-2"]},
    {"termino": "montacargas", "origen": "oferta"}
  ]
}
```

- `tipo`: `excluyente` o `deseable`.
- `estado`: `cumple`, `parcial`, `falta` o `preguntar`. Los dos primeros exigen `evidencia`. Con `preguntar` no se puede entregar.
- `terminos`: cómo lo dice la oferta. El verificador avisa si la persona cumple y el CV no usa ninguno, y da error si el CV usa uno marcado como `falta`.
- `palabras_clave`: lo que no es un requisito pero se repite en la oferta (funciones, jerga del rubro) o en puestos similares. Con `evidencia`, el CV debería usarla. Sin `evidencia`, la persona no la tiene y el CV no puede usarla.

## cv.json

```json
{
  "idioma": "es",
  "plantilla": "moderno",
  "paginas_max": 1,
  "puesto_objetivo": "Asistente de Logística",
  "datos": {
    "nombre": "Valeria Quispe Ramos",
    "titular": "Egresada de Ingeniería Industrial | Logística y almacenes",
    "email": "valeria@example.com",
    "telefono": "+51 900 000 000",
    "ubicacion": "Arequipa, Perú",
    "enlaces": [{"texto": "linkedin.com/in/ejemplo", "url": "https://linkedin.com/in/ejemplo"}]
  },
  "resumen": {
    "titulo": "Perfil",
    "texto": "Egresada de Ingeniería Industrial con prácticas en almacén textil.",
    "evidencia": ["edu-1", "alm-0"]
  },
  "cifras": [
    {"numero": "1200", "texto": "códigos en control de stock", "evidencia": ["alm-1"]}
  ],
  "secciones": [
    {
      "titulo": "Experiencia",
      "tipo": "entradas",
      "items": [
        {
          "cargo": "Practicante de almacén",
          "lugar": "Textiles Andinos",
          "ubicacion": "Arequipa",
          "inicio": "mar. 2025",
          "fin": "dic. 2025",
          "evidencia": ["alm-0"],
          "puntos": [
            {
              "texto": "Pasé el control de stock de cuaderno a Excel (1200 códigos) y el conteo mensual bajó de 3 días a 1.",
              "evidencia": ["alm-1", "alm-2"]
            }
          ]
        }
      ]
    },
    {
      "titulo": "Herramientas",
      "tipo": "grupos",
      "items": [{"etiqueta": "Datos", "valores": ["Excel", "Power Query"]}]
    },
    {
      "titulo": "Cursos",
      "tipo": "lista",
      "items": [{"texto": "Gestión de inventarios, Instituto Ejemplo", "fecha": "2025", "evidencia": ["cur-1"]}]
    }
  ]
}
```

### Campos

| Campo | Valores |
|---|---|
| `idioma` | Código del CV: `es`, `en`, `pt`… (`es-PE` cuenta como `es`). Si difiere del `idioma:` del perfil, las habilidades que no coinciden salen como aviso y no como error, porque pueden ser traducciones |
| `plantilla` | Uno de los 12 de [formatos.md](formatos.md) |
| `plantilla_portal` | Opcional. El formato de la versión para portales; por defecto `moderno` |
| `color` | Opcional, `#RRGGBB`. Que se lea bien sobre blanco |
| `papel` | `A4` (por defecto) o `carta` |
| `paginas_max` | 1 por defecto |
| `puesto_objetivo` | Opcional; solo se usa en el nombre del archivo |
| `datos.extra` | Lista de textos para la línea de contacto: colegiatura, licencia de conducir, disponibilidad. Sus cifras, y las del `titular`, deben estar en algún hecho del perfil |
| `datos.foto` | Opcional: `"foto.jpg"`, o `{"archivo": "foto.jpg", "centro": [0.5, 0.38], "zoom": 1.2}` si hay que ayudar al recorte. Ruta relativa a `cv.json` |
| `cifras` | Opcional, máximo 4. Solo se ven en `marketing`; los demás formatos las ignoran, así que deben estar también en un punto |
| `cierre` | Opcional, última línea. En Alemania, lugar y fecha |

### Tipos de sección

- `entradas`: trabajos, proyectos, estudios, voluntariado. `cargo` es lo único obligatorio. Los `puntos` son opcionales (en estudios suelen sobrar). `enlace` hace clicable el cargo. `tecnologias` es una lista opcional que se verifica igual que las habilidades.
- `grupos`: habilidades e idiomas. Cada valor debe aparecer en el perfil. Lo que va entre paréntesis no se compara, así que revisa a mano «Inglés (intermedio)».
- `lista`: certificados, publicaciones, premios.

El orden de `secciones` es el orden en el papel. Usa títulos convencionales (Experiencia, Formación, Habilidades): los lectores automáticos los reconocen y las personas también.

En los formatos de dos columnas, `grupos` y las `lista` cortas van a la columna angosta. Para cambiarlo pon `"lateral": true` o `false` en la sección.

## carta.json

```json
{
  "destinatario": ["Equipo de Selección", "Distribuidora Ejemplo"],
  "asunto": "Postulación a Asistente de Logística",
  "saludo": "Hola, equipo:",
  "parrafos": [
    {"texto": "En mis prácticas pasé 1200 códigos de un cuaderno a Excel, y el conteo mensual bajó de 3 días a 1.", "evidencia": ["alm-1", "alm-2"]},
    {"texto": "Leí que este año abren 2 almacenes. Me gustaría ayudar a que arranquen ordenados.", "fuente": "https://example.com/noticia"}
  ],
  "despedida": "Saludos,"
}
```

Las cifras de cada párrafo necesitan `evidencia` (lo que hizo la persona) o `fuente` (lo que se sabe de la empresa). La fecha se pone sola; para fijarla usa `lugar_fecha`.

## guia.json

```json
{
  "veredicto": "Postula. Cumples lo indispensable; SAP MM es deseable y no lo tienes.",
  "huecos": [{"falta": "SAP MM", "responder": "No lo he usado. Llevo el stock en Excel con 1200 códigos."}],
  "preguntas": [
    {"pregunta": "¿Cómo ordenaste el almacén?", "ideas": ["Qué había: un cuaderno.", "Qué hiciste.", "Qué cambió: de 3 días a 1."], "evidencia": ["alm-1", "alm-2"]}
  ],
  "para_ellos": ["¿Qué es lo primero que quisieran ver resuelto?"],
  "empresa": [{"dato": "Abre 2 almacenes este año.", "fuente": "https://example.com/noticia"}],
  "mensaje": {"asunto": "Asistente de Logística, Valeria Quispe", "cuerpo": "Hola:\n\nLes escribo por el puesto."},
  "antes_de_enviar": ["Revisa los campos que el portal llenó solo."]
}
```

Todo es opcional. Cada dato de la empresa necesita su enlace. La tabla de palabras clave se arma sola con `oferta.json`. El mensaje sale también en `mensaje.txt`, para copiar y pegar.
