<p align="center"><img src="docs/img/formatos.gif" width="100%" alt="The same CV in twelve formats"></p>

<p align="center"><a href="README.md">Español</a></p>

![Three steps: download it, paste the job post, send the CV, letter and message](docs/img/steps.png)

*Chamba* means "job" in Peru and much of Latin America. The guides inside are in Spanish, but it talks to you in your language and writes the CV in the language of the job post.

## 1. Download it

**Claude app:** get [`chamba-cv.skill`](https://github.com/R0otDrigo/chamba-cv/releases/latest) and upload it as a skill in settings.

**Claude Code:**

```text
/plugin marketplace add R0otDrigo/chamba-cv
/plugin install chamba-cv@chamba-cv
```

**Another agent:** `npx skills add R0otDrigo/chamba-cv`

## 2. Use it

> I want to apply to this, make my CV: *(paste the job post, add your photo if you want)*

If something is missing, it asks.

## 3. Send it

| You get | For |
|---|---|
| Designed CV, PDF and Word | Email or print |
| One-column CV, no photo | Application forms |
| Cover letter and message | Copy and paste |
| Interview guide | You: what they will ask and what to say |

![The twelve formats](docs/img/galeria.jpg)

## What it does for you

- Pulls the keywords from the job post and tells you which ones you have.
- Researches the company and similar jobs.
- Crops your photo around your face.
- Checks that every number in the CV comes from something you said.

It doesn't invent experience or promise you the job.

[MIT](LICENSE). Bundled fonts are free (OFL and Apache). The `harvard` and `oxford` formats follow those universities' public advice and have no affiliation with them.
