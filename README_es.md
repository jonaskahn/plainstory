<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Convierte notas dispersas en funcionalidades que tu equipo puede construir, acordadas contigo primero.<br />
  Análisis de negocio para tu agente de código o un chat de IA, guardado en Markdown sencillo.
</p>

<p align="center">
  <a href="#casos-de-uso">Casos de uso</a> ·
  <a href="#empezar">Empezar</a> ·
  <a href="#las-cinco-skills">Skills</a> ·
  <a href="#la-carpeta-del-proyecto">Carpeta del proyecto</a> ·
  <a href="docs/install.md">Docs</a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README_zh-CN.md">简体中文</a> ·
  <a href="README_es.md">Español</a> ·
  <a href="README_hi.md">हिन्दी</a> ·
  <a href="README_pt-BR.md">Português (BR)</a> ·
  <a href="README_ru.md">Русский</a> ·
  <a href="README_ja.md">日本語</a> ·
  <a href="README_de.md">Deutsch</a> ·
  <a href="README_fr.md">Français</a> ·
  <a href="README_ko.md">한국어</a> ·
  <a href="README_vi.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="docs/diagrams/plainstory-banner.svg" alt="Cuándo: una idea debe convertirse en funcionalidades, un cambio debe escribirse y trazarse, o un equipo trabaja con Jira, GitHub o GitLab. Por qué: cada decisión vive en un archivo, nada se construye sobre una pregunta abierta y tú apruebas el texto exacto que se entrega. Cómo: comparte tus notas, Discover, acuerda el propósito, escribe y revisa, aprueba el texto, entrega las tareas." width="100%" />
</p>

Tú hablas; Plainstory escucha, hace las preguntas correctas y lo pone todo por escrito. Tú sigues decidiendo: nada cuenta hasta que apruebas el texto exacto.

## Casos de uso

<p align="center">
  <img src="docs/diagrams/plainstory-use-cases.svg" alt="Cuatro formas de empezar. Dar forma a una idea: di empieza una especificación para reembolsos. Entender documentos: di importa esta carpeta. Cambiar lo acordado: di cambia FEAT-004: reembolsos hasta 30 días. Pasar el trabajo al equipo: di publica FEAT-004 en Jira." width="100%" />
</p>

### Dar forma a una idea nueva

Tienes una idea a medio hacer y una fecha límite. Di `empieza una especificación para el flujo de reembolsos`. Plainstory pregunta por el propósito, las personas y lo que aún no se sabe, unas pocas preguntas cada vez, cada una con una respuesta sugerida. Acuerdas el propósito y el reparto en hitos; escribe cada funcionalidad con criterios de aceptación y la hace revisar antes de que llegue a ti.

**Obtienes** funcionalidades que un equipo puede construir sin adivinar, y tareas que se remontan a cada criterio.

### Entender un montón de documentos

Especificaciones, tickets, correos y maquetas están repartidos por carpetas. Di `importa esta carpeta`. Plainstory los lee por lotes, busca secretos y construye un mapa de lo que dicen, en qué coinciden y en qué se contradicen. Una contradicción se convierte en una pregunta para ti, nunca en una elección silenciosa.

**Obtienes** una visión del material, y cada afirmación de una funcionalidad citada con su fuente.

### Cambiar lo acordado

El plazo de reembolso pasa de 14 a 30 días. Di `cambia FEAT-004: reembolsos hasta 30 días`. Plainstory comprueba en qué punto está la funcionalidad. Si aún no está terminada, se edita en el sitio; si ya lo está, propone una solicitud de cambio y la abre cuando dices que sí. Un cambio llega a cada funcionalidad que toca, y lo apruebas una sola vez.

**Obtienes** un registro claro de qué cambió, por qué y cuándo lo aprobaste.

### Pasar el trabajo a tu equipo

Tu equipo trabaja con Jira, GitHub o GitLab. Di `publica FEAT-004 en Jira`. Plainstory muestra primero una prueba en seco y no escribe nada sin tu nuevo sí. Después, `sincroniza el estado desde Jira` trae los estados de vuelta.

**Obtienes** elementos en tu gestor de incidencias, escritos a partir del texto aprobado y enlazados a sus funcionalidades.

### Verlo como imagen

Un flujo se acuerda mejor cuando se ve. Di `dibuja FEAT-004` o `haz un diagrama del grupo de reembolsos`. Plainstory lo dibuja a partir del texto acordado, en el estilo que elijas, y pregunta si guardarlo y dónde.

**Obtienes** cada imagen que guardas como un SVG limpio y un PNG, lista para una página, una diapositiva o un ticket.

### Revisar y aprobar en el navegador

Di `abre la consola`. Una página local muestra cada funcionalidad, su trazabilidad y las decisiones pendientes. Allí puedes responder preguntas, aceptar funcionalidades y confirmar tareas; nada sale de tu equipo.

## Empezar

Plainstory tiene dos ediciones. Siguen las mismas reglas y escriben los mismos archivos.

|  | Core | Full |
| --- | --- | --- |
| **Dónde** | en un chat: Claude, ChatGPT o Gemini | en un agente de código: Claude Code, Codex, Cursor y otros |
| **Qué es** | una skill pequeña en un ZIP que subes | cinco skills, instaladas con un comando |
| **Qué hace** | lee tu material, pregunta, divide, escribe, revisa, prepara tareas, gestiona cambios, explica, dibuja | lo mismo, más Jira, GitHub y GitLab, la consola, historial en Git, grandes conjuntos de documentos, revisiones más a fondo y 20 tipos de imagen |
| **Tu proyecto** | un ZIP que descargas y vuelves a adjuntar la próxima vez | una carpeta junto a tus documentos |

¿No lo tienes claro? Empieza con core. Full abre tal cual un ZIP de core, así que no pierdes nada al cambiar.

### Core: en un chat

1. Descarga `plainstory-core-<version>.zip` de la [última versión](https://github.com/jonaskahn/plainstory/releases/latest). No lo descomprimas.
2. Añádelo en los ajustes de skills de la aplicación.
3. Adjunta tus notas o describe la idea y di `usa plainstory: empieza una especificación para el flujo de reembolsos`.

Recibes el proyecto en un ZIP, y cada imagen en SVG y PNG. En un chat nuevo, adjunta ese ZIP y di `continúa`.

### Full: con tu agente de código

macOS y Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

Con Node, mediante la CLI de skills:

```sh
npx skills add jonaskahn/plainstory -g
```

Los instaladores no necesitan ni Python ni Node, y preguntan para qué agentes instalar (Claude Code, Codex, Cursor y los demás que encuentren). Vuelve a ejecutarlos para actualizar. Las skills necesitan Python 3.10 o posterior; la consola necesita además Node 24, que `ps-start` ofrece instalar cuando lo apruebas. Versiones, ramas y plugins: [docs/install.md](docs/install.md).

Después abre tu agente de código en la carpeta donde están tus documentos y di:

```text
empieza una especificación para el flujo de reembolsos
```

`continúa` siempre retoma donde está el proyecto. Los comandos `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view`, `/ps-explain` y `/ps-continue` hacen lo mismo.

## Las cinco skills

| Skill | Qué hace por ti |
| --- | --- |
| `ps-start` | Encuentra o crea la carpeta del proyecto, toma tus hitos o sugiere un conjunto, y envía cada petición a la skill que la atiende. |
| `ps-craft` | Importa material, conduce Discover, divide el alcance, escribe y revisa funcionalidades, escribe sus tareas, registra preguntas, decisiones y cambios, y dibuja imágenes. |
| `ps-ship` | Publica funcionalidades y tareas aprobadas en Jira, GitHub o GitLab, solo cuando lo pides, tras una prueba en seco y tu sí. |
| `ps-view` | Abre la consola local: Inicio, Funcionalidades con una pestaña de Trazabilidad, cada funcionalidad y Decisiones. |
| `ps-explain` | Responde qué, por qué o qué pasaría si sobre un elemento: en qué punto está, qué sigue y qué tocaría un cambio. No cambia nada. |

Un asunto técnico se explica con palabras sencillas y un enfoque sugerido. Si sigues adelante, se convierte en una decisión; si lo aparcas, queda como pregunta abierta.

## La carpeta del proyecto

```text
refund-portal/
├── project.yaml          # nombre, clave, ajustes, grupos, hitos
├── INDEX.md              # tablero de trabajo y próximos pasos (generado)
├── inputs/               # lo que aportaste: fuentes, recursos, instantáneas
├── analysis/             # lo aprendido: mapa del material, resúmenes de ideas
├── features/<group>/
│   └── FEAT-001.md       # la funcionalidad y, debajo, sus tareas en ## Tasks
├── diagrams/             # FEAT-001.flow.svg y .png, con su origen
├── review/FEAT-001/      # paquete de revisión y resumen
├── questions/  decisions/  changes/
└── .metadata/            # registro, logs, datos generados
```

Vive junto a tus documentos, nunca dentro de un repositorio de código. Con Git, cada paso se confirma, y se sube cuando hay un remoto configurado.

## Ajustes

| Ajuste | Por defecto | Di |
| --- | --- | --- |
| Profundidad de revisión | `light`: un revisor crítico | `haz el proceso completo` |
| Flujo | `auto`: avanza hasta que decides | `pregúntame antes de cada paso` |
| Aprobación | `optional`: tu aprobación basta | `exige aprobación formal` |
| Historial de la especificación | `shared`: confirmado y subido | `guarda la especificación en local` |
| Estilo de diagrama | Field | `muéstrame los estilos de dibujo` |

## Docs

[Instalación](docs/install.md) · [Glosario](docs/glossary.md) · [Convenciones](docs/conventions.md) ·
[Seguridad](docs/security.md) · [Fuentes](docs/sources.md) · [Desarrollo](docs/develop.md) ·
[Mantenimiento](docs/maintaining.md) · [Changelog](CHANGELOG.md)

## Licencia

MIT. Consulta [LICENSE](LICENSE) y [NOTICE](NOTICE).
