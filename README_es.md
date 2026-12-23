<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Habilidades de análisis de negocio para tu agente de programación.<br />
  De notas en bruto a funcionalidades que tu equipo puede construir, acordadas antes contigo y guardadas en Markdown simple.
</p>

<p align="center">
  <a href="#por-qué">Por qué</a> ·
  <a href="#cuándo-usarlo">Cuándo</a> ·
  <a href="#dónde-funciona">Dónde</a> ·
  <a href="#cómo-usarlo">Cómo</a> ·
  <a href="#las-cuatro-habilidades">Habilidades</a> ·
  <a href="docs/install.md">Documentación</a>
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
  <img src="docs/diagrams/traditional-vs-plainstory.svg" alt="La forma habitual: una idea, reuniones y chat, un ticket, quien construye adivina, la revisión encuentra el hueco, se rehace, y otra vez. Con Plainstory: notas, Discover, el propósito acordado, funcionalidades con criterios, tú aceptas, tareas, el gestor de incidencias o Markdown." width="100%" />
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

La demo está grabada con [Specwright](https://github.com/jonaskahn/specwright), el kit más amplio
del que sale Plainstory. Plainstory conserva su parte de análisis de negocio y deja fuera los roles
de desarrollo y de pruebas.

## Por qué

- **Lo acordado se pierde.** Vive en reuniones y chats, y el ticket solo guarda un resumen.
  Plainstory escribe cada respuesta, decisión y pregunta abierta en un archivo.
- **Quien construye adivina los huecos.** Aquí una funcionalidad tiene criterios de aceptación,
  reglas con ejemplos y ninguna pregunta de negocio abierta antes de que nadie la construya.
- **Nadie sabe qué se aceptó.** Tú aceptas el texto exacto. Una edición posterior aparece como un
  cambio, y cada tarea se puede rastrear hasta un criterio.

## Cuándo usarlo

- Tienes una idea, notas, documentos, tickets o maquetas, y necesitas funcionalidades que un equipo pueda construir.
- Un producto necesita un cambio y quieres que quede escrito, revisado y trazado, no perdido en un hilo.
- Tu equipo trabaja con Jira, GitHub o GitLab y quiere los elementos redactados para esa herramienta.
- Quieres un dibujo de un flujo, de un grupo de funcionalidades o de un plan, hecho a partir de lo acordado.

No sirve para un arreglo de una línea ni para escribir código: Plainstory se detiene en las tareas confirmadas.

## Dónde funciona

- **En tu agente de programación** (Claude Code, Codex, Cursor y los demás que encuentre el
  instalador), como cuatro habilidades con las que hablas con palabras sencillas.
- **En una carpeta de proyecto** de Markdown simple, junto a tus documentos y nunca dentro de un
  repositorio de código. Con Git, cada paso queda en un commit.
- **En tu máquina.** La consola se abre en `http://127.0.0.1:4173` y no se envía nada a ninguna
  parte salvo que publiques en un gestor de incidencias.

## Cómo usarlo

### Instalación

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

Los instaladores no necesitan Python ni Node, y preguntan para qué agentes quieres instalar. Vuelve
a ejecutarlos para actualizar. Las habilidades necesitan Python 3.10 o superior; la consola necesita
además Node 24, y `ps-start` se ofrece a instalarlo cuando lo apruebes. Versiones, ramas y plugins:
[docs/install.md](docs/install.md).

### Una primera sesión

```text
empieza una especificación para el flujo de reembolsos
```

`ps-start` crea la carpeta del proyecto y te pregunta qué material tienes. Después `ps-craft` repasa
la idea contigo: el propósito, las personas y las preguntas abiertas, unas pocas cada vez y cada una
con una respuesta sugerida. Acuerdas el propósito y luego la división en funcionalidades e hitos.
Cada funcionalidad se redacta, la comprueba un revisor independiente y la aceptas tú; después vienen
sus tareas.

### Frases del día a día

| Dices | Qué pasa |
| --- | --- |
| `continúa` | Retoma el proyecto donde está y sigue hasta que necesites decidir. |
| `importa estos documentos` | Lee el material por lotes y construye un mapa de él. |
| `acepta FEAT-001` | Acepta el texto exacto que revisaste; a continuación se confirman sus tareas. |
| `cambia FEAT-001: permitir reembolsos hasta 30 días` | La edita en su sitio, o propone una solicitud de cambio si ya está terminada. |
| `dibuja FEAT-001`, `haz un diagrama del grupo de reembolsos` | Dibuja una imagen; tú eliges si guardarla y dónde. |
| `qué hay en m1` | Muestra las funcionalidades del hito y en qué punto está cada una. |
| `abre la consola` | Abre la consola local: responder preguntas, aceptar, confirmar tareas. |
| `publica FEAT-001 en Jira` | Muestra una simulación y publica tras un nuevo sí tuyo. |
| `sincroniza el estado desde Jira` | Trae de vuelta los estados, solo cuando lo pides. |

Los comandos `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` y `/ps-continue` hacen lo mismo.
Una cuestión técnica se explica con palabras sencillas y con un enfoque sugerido: si sigues
adelante, queda como decisión; si la dejas para más tarde, sigue como pregunta abierta.

## Las cuatro habilidades

| Habilidad | Qué hace por ti |
| --- | --- |
| `ps-start` | Encuentra o crea la carpeta del proyecto, recoge tus hitos o te propone un conjunto, y dirige cada petición a la habilidad que se encarga de ella. |
| `ps-craft` | Importa material, ejecuta Discover, divide el alcance, redacta y revisa funcionalidades, redacta sus tareas, registra preguntas, decisiones y cambios, y dibuja diagramas. |
| `ps-ship` | Publica las funcionalidades y tareas aceptadas en Jira, GitHub o GitLab, solo cuando tú lo pides, tras una simulación y tu sí. Trae de vuelta los estados si lo pides. |
| `ps-view` | Abre la consola local: Inicio, Funcionalidades con una pestaña de trazabilidad, cada funcionalidad y Decisiones. |

## La carpeta del proyecto

```text
refund-portal/
├── project.yaml          # nombre, clave, ajustes, grupos, hitos
├── INDEX.md              # tablero de trabajo y próximos pasos (generado)
├── inputs/               # lo que aportaste: fuentes, recursos, copias
├── analysis/             # lo que se aprendió: mapa de material, resúmenes de ideas
├── features/<group>/
│   └── FEAT-001.md       # la funcionalidad y, bajo ## Tasks, sus tareas
├── diagrams/             # FEAT-001.flow.svg y su copia en PNG para el gestor
├── review/FEAT-001/      # paquete de revisión y resumen
├── questions/  decisions/  changes/
└── .metadata/            # registro, logs, datos generados
```

Cada paso termina con un commit y, si hay un remoto configurado, con un push.

## Ajustes

| Ajuste | Valor por defecto | Di |
| --- | --- | --- |
| Profundidad de revisión | `light`: un revisor crítico | `haz el proceso completo` |
| Flujo | `auto`: sigue hasta que decides | `pregúntame antes de cada paso` |
| Aprobación | `optional`: basta con que aceptes | `exige una aprobación formal` |
| Historial de la especificación | `shared`: con commit y push | `mantén la especificación en local` |
| Estilo de diagrama | Field | `enséñame los estilos de dibujo` |

## Documentación

[Instalación](docs/install.md) · [Glosario](docs/glossary.md) · [Convenciones](docs/conventions.md) ·
[Seguridad](docs/security.md) · [Fuentes](docs/sources.md) · [Desarrollo](docs/develop.md) ·
[Registro de cambios](CHANGELOG.md)

## Licencia

MIT. Consulta [LICENSE](LICENSE) y [NOTICE](NOTICE).
