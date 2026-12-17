<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Habilidades de análisis de negocio para tu agente de programación.<br />
  De notas sueltas a funcionalidades, tareas, decisiones y diagramas claros, guardados en Markdown simple.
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

---

> **Plainstory es la versión reducida de [specwright](https://github.com/jonaskahn/specwright), centrada en el análisis de negocio.**
> specwright incluye además los roles de desarrollo y de pruebas. Plainstory los deja fuera y se queda
> solo con el trabajo del analista: tú das forma a las funcionalidades, las acuerdas con tu equipo y
> las pasas al gestor de incidencias.

## Instalación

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

Los instaladores no necesitan Python ni Node. Preguntan para qué agentes quieres instalar y, por
defecto, instalan para todos tus proyectos; añade `--project` (o `-Project` en Windows) para
instalar solo en el proyecto actual. Vuelve a ejecutarlos para actualizar. Las versiones fijas, las
ramas y los plugins de Claude Code están en [docs/install.md](docs/install.md).

**Para usar las habilidades** necesitas Python 3.10 o superior (solo biblioteca estándar). Git es
opcional. La consola requiere Node 24 o superior, y `ps-start` se ofrece a instalarlo cuando apruebes
el plan.

## Las cuatro habilidades

Se usan en orden, pero puedes volver atrás en cualquier momento.

| Habilidad | Qué hace por ti |
| --- | --- |
| `ps-start` | Encuentra la carpeta del proyecto o crea una, recoge tus hitos o te propone un conjunto y te dice cuál es el siguiente paso. `continue` retoma el proyecto donde se quedó. |
| `ps-craft` | Importa notas, documentos y tickets, acuerda contigo el propósito y lo divide en funcionalidades con criterios de aceptación. Las funcionalidades aceptadas reciben sus tareas. Los puntos abiertos pasan a ser preguntas, las elecciones se convierten en decisiones y un cambio sobre trabajo terminado se registra como solicitud de cambio. |
| `ps-ship` | Publica las funcionalidades y tareas aceptadas en Jira, GitHub o GitLab, solo cuando tú lo pides, tras una simulación y tu confirmación expresa. Si lo pides, trae de vuelta los estados. |
| `ps-view` | Abre una consola local en `http://127.0.0.1:4173`: Inicio, Funcionalidades con una pestaña de trazabilidad, cada funcionalidad y Decisiones. Desde ahí puedes responder preguntas, aceptar funcionalidades y confirmar tareas. |

Las cuestiones técnicas se explican con palabras sencillas, con un enfoque sugerido y su motivo.
Tú decides: si sigues adelante, queda registrado como decisión; si lo dejas para más tarde, sigue
como pregunta abierta.

## Una sesión

Abre tu repositorio y dile a tu agente de programación:

```text
empieza una especificación para el flujo de reembolsos
```

Después, sigue hablando con naturalidad:

```text
importa estos documentos
continúa
acepta FEAT-001
cambia FEAT-001: permitir reembolsos hasta 30 días
abre la consola
publica FEAT-001 en Jira
sincroniza el estado desde Jira
```

Los comandos `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` y `/ps-continue` hacen lo mismo.

## Trabajar con un gestor de incidencias

- **Publicar** siempre muestra primero una simulación y espera tu confirmación.
- **Los diagramas** se dibujan en SVG. Antes de publicar, cada uno recibe una copia en PNG:
  adjunta en Jira, o en una lista para que la subas tú a otra plataforma.
- **Los estados** solo vuelven cuando lo pides. Si hay un estado del gestor que el kit no sabe
  asignar, te lo pregunta una vez y lo guarda en `project.yaml`, en `tracker.status_map`.
- **Cambios tras publicar**: un elemento que aún no está terminado se actualiza en su sitio en la
  siguiente publicación. Si ya está terminado, se propone una solicitud de cambio, que solo se abre
  con tu visto bueno y queda enlazada con la funcionalidad en ambos sentidos.

## La carpeta del proyecto

Un proyecto, una carpeta normal. Tú eliges el nombre del proyecto; la carpeta toma ese nombre en
minúsculas y con las palabras unidas por `-` (un proyecto llamado «Refund Portal» vive en
`refund-portal/`):

```text
<your-project>/
├── project.yaml          # nombre, clave, ajustes, grupos, hitos
├── INDEX.md              # tablero de trabajo y próximos pasos (generado)
├── GUIDE.md              # cómo leer esta carpeta
├── inputs/               # lo que aportaste: fuentes, recursos, copias
├── analysis/             # lo que se aprendió: mapa de material, ideas
├── features/<group>/
│   └── FEAT-001.md       # la funcionalidad y, bajo ## Tasks, sus tareas
├── diagrams/             # FEAT-001.flow.svg y FEAT-001.flow.png
├── review/FEAT-001/      # paquete de revisión y resumen
├── questions/            # Q-001--<slug>.md
├── decisions/            # DEC-001--<slug>.md
├── changes/              # CR-001.md
└── .metadata/            # registro, logs, datos generados
```

Tus ajustes personales viven en `~/.plainstory`. Cada paso termina con un commit y, si hay un
remoto configurado, con un push. Di `mantén la especificación en local` o `haz el proceso más
ligero` para cambiarlo.

## Documentación

[Instalación](docs/install.md) · [Glosario](docs/glossary.md) · [Convenciones](docs/conventions.md) ·
[Seguridad](docs/security.md) · [Fuentes](docs/sources.md) · [Registro de cambios](CHANGELOG.md)

## Trabajar en Plainstory

```sh
make lint      # formato, Ruff, comprobaciones de código y de paquete
make test      # pruebas unitarias y de la biblioteca de habilidades
make console   # tipos y pruebas de la consola (Node 24)
```

El código compartido está en `skills/_shared/` y `make format` lo copia en cada habilidad.

## Licencia

MIT. Consulta [LICENSE](LICENSE) y [NOTICE](NOTICE).
