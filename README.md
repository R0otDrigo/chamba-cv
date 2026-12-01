<p align="center"><img src="docs/img/formatos.gif" width="100%" alt="El mismo CV en doce formatos: harvard, oxford, tech, academico, moderno, suizo, ejecutivo, marketing, creativo, berlin, retrato y linea"></p>

<p align="center">
<a href="https://github.com/R0otDrigo/chamba-cv/actions/workflows/pruebas.yml"><img src="https://github.com/R0otDrigo/chamba-cv/actions/workflows/pruebas.yml/badge.svg" alt="pruebas"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/licencia-MIT-2B2BC8" alt="licencia MIT"></a>
<a href="README.en.md">English</a>
</p>

![Tres pasos: descárgalo, úsalo pegando la oferta, envía el CV, la carta y el mensaje](docs/img/pasos.png)

## 1. Descárgalo

**App de Claude:** baja [`chamba-cv.skill`](https://github.com/R0otDrigo/chamba-cv/releases/latest) y súbelo como skill en la configuración.

**Claude Code:**

```text
/plugin marketplace add R0otDrigo/chamba-cv
/plugin install chamba-cv@chamba-cv
```

**Otro agente:** `npx skills add R0otDrigo/chamba-cv`

## 2. Úsalo

> Quiero postular a esto, ármame el CV: *(pega la oferta y sube tu foto si quieres)*

Si le falta algo, te lo pregunta.

## 3. Envíalo

| Te da | Para |
|---|---|
| CV con diseño, en PDF y Word | Correo, WhatsApp, impreso |
| CV de una columna, sin foto | Formularios de empleo |
| Carta y mensaje | Copiar y pegar |
| Guía de entrevista | Ti: qué te van a preguntar y qué decir |

## Formatos

Elige el que le conviene a tu puesto. También puedes pedirle uno: «hazlo estilo Harvard».

![Los doce formatos](docs/img/galeria.jpg)

## Qué hace por ti

- Saca las palabras clave de la oferta y te dice cuáles tienes y cuáles no.
- Investiga la empresa y puestos parecidos.
- Recorta tu foto centrada en la cara.
- Revisa que cada cifra del CV salga de algo que tú contaste. Si no, no pasa.

No inventa experiencia ni te promete el trabajo.

## Más

[Ejemplos completos](ejemplos), con personas ficticias: [marketing](ejemplos/marketing-digital), [enfermera](ejemplos/enfermera-uci), [operador de excavadora](ejemplos/operador-maquinaria), [datos](ejemplos/analista-datos-junior) y [diseño, en inglés](ejemplos/product-designer-remote).

¿Falta tu carrera o tu país? [Cuéntanos cómo se contrata ahí](CONTRIBUTING.md); se agrega sin programar.

Los archivos se crean en el equipo donde corre tu agente. Los scripts no mandan nada a ningún lado.

[MIT](LICENSE). Las letras incluidas son libres (OFL y Apache). Los formatos `harvard` y `oxford` siguen las recomendaciones públicas de esas universidades y no tienen relación con ellas.
