# Los 12 formatos

Mira la columna «cuándo» y decide tú. Si dudas entre dos, gana el más sobrio. Si la persona quiere ver opciones: `generar.py cv.json --galeria`.

| Formato | Cuándo | Foto | Cómo es |
|---|---|---|---|
| `harvard` | Estudiantes, egresados, becas, consultoría, finanzas | No | Centrado, serif, institución antes que el cargo |
| `oxford` | Reino Unido, derecho, sector público, dos páginas | No | Cargo y lugar en una línea, fecha a la derecha, pie con página |
| `tech` | Software, datos, ciberseguridad, ingeniería | No | Denso; las tecnologías van junto a cada proyecto |
| `academico` | Investigación, docencia universitaria, posgrado | No | Fechas a la izquierda, publicaciones numeradas, sin límite de páginas |
| `moderno` | Casi todo: administración, salud, ventas, oficios | Opcional | Limpio, una columna, un color |
| `suizo` | Diseño, arquitectura, producto, empresas remotas | Opcional | Nombre enorme, títulos en una columna aparte |
| `ejecutivo` | Jefaturas, gerencias, banca, ventas corporativas | Sí | Barra oscura con foto, contacto y competencias |
| `marketing` | Marketing, publicidad, ventas, redes, contenido | Sí | Cabecera de color y una franja con tus mejores números |
| `creativo` | Diseño, moda, cultura, comunicación, gastronomía | Sí | Editorial: nombre en dos líneas y foto grande |
| `berlin` | Alemania, Austria, Suiza | Opcional | Lebenslauf: ficha de datos, foto arriba a la derecha, fechas a la izquierda |
| `retrato` | Latinoamérica cuando piden foto; salud, educación, Estado | Sí | Clásico, foto con marco, títulos en franja |
| `linea` | Trayectorias con historia, cambio de rubro, proyectos sociales | Opcional | Línea de tiempo |

`harvard` y `oxford` siguen lo que recomiendan esas universidades. No son plantillas oficiales ni tienen relación con ellas; no digas lo contrario.

## Detalles que cambian lo que escribes

**`harvard`**
- Orden: Formación, Experiencia, Liderazgo y actividades, Habilidades e intereses. Con años de trabajo, Experiencia sube.
- Sin resumen, sin foto, sin «yo». Omite `resumen` en `cv.json`, salvo que la persona cambie de rubro y haga falta explicarlo.
- Cada punto empieza con un verbo y, si se puede, termina en un número.
- Fuente: [guía de Harvard](https://careerservices.fas.harvard.edu/resources/create-a-strong-resume).

**`oxford`**
- Una o dos páginas llenas; media página suelta se ve mal.
- Titula «Experiencia» y no «Empleo», para que entren prácticas y voluntariado. Se pueden usar títulos a medida: «Experiencia docente».
- Puntos en orden contexto, acción, resultado. Intereses al final si dicen algo.
- Fuente: [guía de Oxford](https://www.ox.ac.uk/careers/job-search-and-applications/writing-applications/cvs).

**`tech`**
- Llena `tecnologias` en proyectos y trabajos. Repositorio o demo en `enlace`.
- Habilidades agrupadas: Lenguajes, Datos, Infraestructura, Seguridad.

**`marketing`**
- Llena `cifras` con 2 a 4 números que un gerente entienda sin explicación: presupuesto, costo, ventas, crecimiento con su «antes».
- Portafolio en los enlaces. Una sección de campañas con enlace vale más que otro trabajo viejo.
- Si la persona no tiene números confiables, usa `moderno`: una franja con cifras flojas resta.

**`ejecutivo`**
- El resumen dice tamaño de equipo, presupuesto y tipo de empresa. Hasta dos páginas.
- La columna angosta lleva competencias, idiomas y cursos. Que no pase de lo que mide la hoja.

**`berlin`**
- Fechas `MM/AAAA – MM/AAAA`, sin huecos sin explicar. Máximo dos páginas.
- `cierre` con lugar y fecha. La foto es opcional; una mala resta más que ninguna.
- Fuente: [guía de la Agencia Federal de Empleo](https://www.arbeitsagentur.de/bildung/bewerbung/lebenslauf).

**`academico`**
- Titula la lista «Publicaciones» para que se numere. Cita completa y siempre con el mismo estilo.
- Pon `paginas_max` en 4 o más.

## Dos versiones

Los formatos con barra lateral o con foto generan además `…_portal`: la misma información en una columna y sin foto, para formularios de empleo.

- **Correo, WhatsApp, impreso, contacto directo:** la versión con diseño.
- **Portal que pide subir el CV y llena los campos solo:** la versión `_portal`. Si acepta Word, prueba con Word cuando el PDF llene mal.

En los de dos columnas el texto se guarda en orden (primero la columna principal completa, luego la angosta), que es lo que más ayuda a que un lector automático lo entienda. Aun así, cada sistema es distinto y nadie puede garantizarlo.
