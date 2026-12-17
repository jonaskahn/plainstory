<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Des compétences d'analyse métier pour votre agent de code.<br />
  De simples notes à des fonctionnalités, des tâches, des décisions et des diagrammes clairs, le tout conservé en Markdown brut.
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

> **Plainstory est la version allégée de [specwright](https://github.com/jonaskahn/specwright), centrée sur l'analyse métier.**
> specwright inclut aussi les rôles de développeur et de testeur. Plainstory les laisse de côté et ne garde que le
> travail de l'analyste : vous façonnez les fonctionnalités, vous les validez avec votre équipe, puis vous les
> transmettez à l'outil de suivi.

## Installation

macOS et Linux :

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows (PowerShell) :

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

Avec Node, via la CLI skills :

```sh
npx skills add jonaskahn/plainstory -g
```

Les installateurs n'ont besoin ni de Python ni de Node. Ils demandent pour quels agents installer et, par défaut,
installent pour tous vos projets ; ajoutez `--project` (ou `-Project` sous Windows) pour ne cibler que le projet
courant. Relancez-les pour mettre à jour. Les versions épinglées, les branches et les plugins Claude Code sont
détaillés dans [docs/install.md](docs/install.md).

**Pour exécuter les skills**, il vous faut Python 3.10 ou plus récent (bibliothèque standard uniquement). Git est
facultatif. La console exige Node 24 ou plus récent, et `ps-start` propose de l'installer une fois que vous avez
approuvé le plan.

## Les quatre skills

Ils s'enchaînent dans l'ordre, et vous pouvez revenir en arrière à tout moment.

| Skill | Ce qu'il fait pour vous |
| --- | --- |
| `ps-start` | Trouve le dossier du projet ou en crée un, reprend vos jalons ou en propose, et vous indique la prochaine étape. `continue` reprend là où en est le projet. |
| `ps-craft` | Importe notes, documents et tickets, valide l'objectif avec vous puis le découpe en fonctionnalités assorties de critères d'acceptation. Les fonctionnalités acceptées reçoivent leurs tâches. Les points ouverts deviennent des questions, les choix des décisions, et une modification d'un travail terminé une demande de changement. |
| `ps-ship` | Publie les fonctionnalités et tâches acceptées dans Jira, GitHub ou GitLab, uniquement quand vous le demandez, après une simulation et votre nouvel accord. Il rapatrie les statuts sur demande. |
| `ps-view` | Ouvre une console locale sur `http://127.0.0.1:4173` : Accueil, Fonctionnalités avec un onglet de traçabilité, chaque fonctionnalité et Décisions. Vous pouvez y répondre aux questions, accepter des fonctionnalités et confirmer des tâches. |

Les points techniques sont expliqués simplement, avec une approche suggérée et sa raison. C'est vous qui tranchez :
si vous allez de l'avant, cela devient une décision ; si vous le mettez de côté, cela reste une question ouverte.

## Une session

Ouvrez votre dépôt et dites à votre agent de code :

```text
démarre une spécification pour le parcours de remboursement
```

Puis continuez la conversation avec vos propres mots :

```text
importe ces documents
continue
accepte FEAT-001
modifie FEAT-001 : autoriser les remboursements jusqu'à 30 jours
ouvre la console
publie FEAT-001 dans Jira
synchronise les statuts depuis Jira
```

Les commandes `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` et `/ps-continue` font la même chose.

## Travailler avec un outil de suivi

- **La publication** affiche toujours une simulation d'abord, puis attend votre accord.
- **Les diagrammes** sont dessinés en SVG. Avant la publication, chacun reçoit une copie PNG : jointe dans Jira,
  ou listée pour que vous la téléversiez ailleurs.
- **Les statuts** ne reviennent que si vous le demandez. Un statut de l'outil de suivi que le kit ne sait pas
  associer vous est demandé une seule fois, puis enregistré dans `project.yaml` sous `tracker.status_map`.
- **Les changements après publication** : un élément pas encore terminé est mis à jour sur place à la publication
  suivante. Pour un élément déjà terminé, une demande de changement est proposée ; elle n'est ouverte qu'avec votre
  accord et liée à la fonctionnalité dans les deux sens.

## Le dossier du projet

Un projet, un dossier ordinaire. Vous choisissez le nom du projet ; le dossier le reprend en minuscules, avec les
mots reliés par `-` (un projet nommé « Refund Portal » se trouve dans `refund-portal/`) :

```text
<your-project>/
├── project.yaml          # nom, clé, paramètres, groupes, jalons
├── INDEX.md              # tableau de travail et prochaines étapes (généré)
├── GUIDE.md              # comment lire ce dossier
├── inputs/               # ce que vous avez fourni : sources, ressources, instantanés
├── analysis/             # ce qui a été compris : carte des documents, idées
├── features/<group>/
│   └── FEAT-001.md       # la fonctionnalité, puis ses tâches sous ## Tasks
├── diagrams/             # FEAT-001.flow.svg et FEAT-001.flow.png
├── review/FEAT-001/      # dossier de revue et synthèse
├── questions/            # Q-001--<slug>.md
├── decisions/            # DEC-001--<slug>.md
├── changes/              # CR-001.md
└── .metadata/            # registre, journaux, données générées
```

Vos réglages personnels se trouvent dans `~/.plainstory`. Chaque étape se termine par un commit, et par un push
si un dépôt distant est configuré. Dites `garde la spécification en local` ou `allège le processus` pour changer
ce comportement.

## Documentation

[Installation](docs/install.md) · [Glossaire](docs/glossary.md) · [Conventions](docs/conventions.md) ·
[Sécurité](docs/security.md) · [Sources](docs/sources.md) · [Journal des modifications](CHANGELOG.md)

## Contribuer à Plainstory

```sh
make lint      # vérification du format, Ruff, contrôles du code source et du paquet
make test      # tests unitaires et tests de la bibliothèque de skills
make console   # vérification des types et tests de la console (Node 24)
```

Le code partagé se trouve dans `skills/_shared/` et `make format` le copie dans chaque skill.

## Licence

MIT. Voir [LICENSE](LICENSE) et [NOTICE](NOTICE).
