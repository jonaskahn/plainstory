<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Transformez des notes éparses en fonctionnalités que votre équipe peut construire, validées avec vous d’abord.<br />
  L’analyse métier pour votre agent de code ou un chat IA, en Markdown simple.
</p>

<p align="center">
  <a href="#cas-dusage">Cas d’usage</a> ·
  <a href="#démarrer">Démarrer</a> ·
  <a href="#les-cinq-skills">Skills</a> ·
  <a href="#le-dossier-du-projet">Dossier du projet</a> ·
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
  <img src="docs/diagrams/plainstory-banner.svg" alt="Quand : une idée doit devenir des fonctionnalités, un changement doit être écrit et tracé, ou une équipe travaille avec Jira, GitHub ou GitLab. Pourquoi : chaque décision vit dans un fichier, rien n’est construit sur une question ouverte, et vous approuvez le texte exact qui sera livré. Comment : partager vos notes, Discover, s’accorder sur l’objectif, écrire et relire, approuver le texte, transmettre les tâches." width="100%" />
</p>

Vous parlez ; Plainstory écoute, pose les bonnes questions et met tout par écrit. Vous restez celui ou celle qui décide : rien ne compte tant que vous n’avez pas approuvé le texte exact.

## Cas d’usage

<p align="center">
  <img src="docs/diagrams/plainstory-use-cases.svg" alt="Quatre façons de commencer. Façonner une idée : dites lance une spec pour les remboursements. Comprendre des documents : dites importe ce dossier. Changer ce qui a été convenu : dites modifie FEAT-004 : remboursements jusqu’à 30 jours. Confier le travail à l’équipe : dites publie FEAT-004 dans Jira." width="100%" />
</p>

### Façonner une nouvelle idée

Vous avez une idée encore floue et une échéance. Dites `lance une spec pour le parcours de remboursement`. Plainstory vous interroge sur l’objectif, les personnes concernées et ce qui reste inconnu, quelques questions à la fois, chacune avec une réponse suggérée. Vous validez l’objectif et le découpage en jalons ; il rédige chaque fonctionnalité avec ses critères d’acceptation et la fait relire avant qu’elle vous parvienne.

**Vous obtenez** des fonctionnalités qu’une équipe peut construire sans deviner, et des tâches reliées à chaque critère.

### Comprendre une pile de documents

Spécifications, tickets, e-mails et maquettes sont dispersés dans des dossiers. Dites `importe ce dossier`. Plainstory les lit par lots, y cherche les secrets et dresse une carte de ce qu’ils disent, de leurs accords et de leurs contradictions. Une contradiction devient une question pour vous, jamais un choix silencieux.

**Vous obtenez** une vue d’ensemble du matériau, et chaque affirmation d’une fonctionnalité reliée à sa source.

### Changer ce qui a été convenu

Le délai de remboursement passe de 14 à 30 jours. Dites `modifie FEAT-004 : remboursements jusqu’à 30 jours`. Plainstory vérifie où en est la fonctionnalité. Pas encore terminée, elle est modifiée sur place ; déjà terminée, il propose une demande de changement et l’ouvre sur votre accord. Un changement atteint chaque fonctionnalité concernée, et vous l’approuvez une seule fois.

**Vous obtenez** une trace claire de ce qui a changé, pourquoi, et quand vous l’avez approuvé.

### Confier le travail à votre équipe

Votre équipe travaille avec Jira, GitHub ou GitLab. Dites `publie FEAT-004 dans Jira`. Plainstory montre d’abord un essai à blanc et n’écrit rien sans votre nouvel accord. Ensuite, `synchronise les statuts depuis Jira` rapatrie les statuts.

**Vous obtenez** des éléments dans votre outil de suivi, rédigés à partir du texte approuvé et liés à leurs fonctionnalités.

### Le voir en image

Un parcours se valide plus facilement quand on le voit. Dites `dessine FEAT-004` ou `fais un schéma du groupe remboursements`. Plainstory le dessine à partir du texte validé, dans le style de votre choix, et vous demande s’il faut le garder et où.

**Vous obtenez** chaque image que vous gardez en SVG net et en PNG, prête pour une page, une diapositive ou un ticket.

### Relire et approuver dans le navigateur

Dites `ouvre la console`. Une page locale montre chaque fonctionnalité, sa traçabilité et les décisions en attente. Vous pouvez y répondre aux questions, accepter des fonctionnalités et confirmer des tâches ; rien ne quitte votre machine.

## Démarrer

Plainstory existe en deux éditions. Elles suivent les mêmes règles et écrivent les mêmes fichiers.

|  | Core | Full |
| --- | --- | --- |
| **Où** | dans un chat : Claude, ChatGPT ou Gemini | dans un agent de code : Claude Code, Codex, Cursor et d’autres |
| **Ce que c’est** | un petit skill dans un ZIP à importer | cinq skills, installés en une commande |
| **Ce qu’elle fait** | lit votre matériau, questionne, découpe, rédige, relit, liste les tâches, suit les changements, explique, dessine | la même chose, plus Jira, GitHub et GitLab, la console, l’historique Git, les grands lots de documents, des relectures plus poussées et 20 types d’images |
| **Votre projet** | un ZIP que vous téléchargez et joignez la fois suivante | un dossier à côté de vos documents |

Vous hésitez ? Commencez par core. Full ouvre tel quel un ZIP de core : rien ne se perd quand vous passez à l’autre.

### Core : dans un chat

1. Téléchargez `plainstory-core-<version>.zip` depuis la [dernière version](https://github.com/jonaskahn/plainstory/releases/latest). Ne le décompressez pas.
2. Ajoutez-le dans les réglages de skills de l’application.
3. Joignez vos notes ou décrivez l’idée, puis dites `utilise plainstory : lance une spec pour le parcours de remboursement`.

Vous recevez le projet dans un ZIP, et chaque image en SVG et en PNG. Dans un nouveau chat, joignez ce ZIP et dites `continue`.

### Full : avec votre agent de code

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

Les installeurs n’ont besoin ni de Python ni de Node, et demandent pour quels agents installer (Claude Code, Codex, Cursor et les autres qu’ils trouvent). Relancez-les pour mettre à jour. Les skills nécessitent Python 3.10 ou plus ; la console a aussi besoin de Node 24, que `ps-start` propose d’installer avec votre accord. Versions, branches et plugins : [docs/install.md](docs/install.md).

Ouvrez ensuite votre agent de code dans le dossier où se trouvent vos documents et dites :

```text
lance une spec pour le parcours de remboursement
```

`continue` reprend toujours là où en est le projet. Les commandes `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view`, `/ps-explain` et `/ps-continue` font de même.

## Les cinq skills

| Skill | Ce qu’il fait pour vous |
| --- | --- |
| `ps-start` | Trouve ou crée le dossier du projet, reprend vos jalons ou en suggère, et oriente chaque demande vers le skill responsable. |
| `ps-craft` | Importe le matériau, mène Discover, découpe le périmètre, rédige et fait relire les fonctionnalités, écrit leurs tâches, consigne questions, décisions et changements, et dessine des images. |
| `ps-ship` | Publie les fonctionnalités et tâches approuvées dans Jira, GitHub ou GitLab, seulement à votre demande, après un essai à blanc et votre accord. |
| `ps-view` | Ouvre la console locale : Accueil, Fonctionnalités avec un onglet Trace, chaque fonctionnalité, et Décisions. |
| `ps-explain` | Répond aux quoi, pourquoi et et-si sur un élément : où il en est, la suite, ce qu’un changement toucherait. Ne modifie rien. |

Un sujet technique est expliqué simplement, avec une approche suggérée. Vous la retenez et elle devient une décision ; vous la mettez de côté et elle reste une question ouverte.

## Le dossier du projet

```text
refund-portal/
├── project.yaml          # nom, clé, réglages, groupes, jalons
├── INDEX.md              # tableau de travail et prochaines étapes (généré)
├── inputs/               # ce que vous avez fourni : sources, ressources, instantanés
├── analysis/             # ce qui a été compris : carte du matériau, notes d’idée
├── features/<group>/
│   └── FEAT-001.md       # la fonctionnalité, puis ses tâches sous ## Tasks
├── diagrams/             # FEAT-001.flow.svg et .png, avec leur source
├── review/FEAT-001/      # dossier de relecture et brief
├── questions/  decisions/  changes/
└── .metadata/            # registre, journaux, données générées
```

Il vit à côté de vos documents, jamais dans un dépôt de code. Avec Git, chaque étape est commitée, et poussée quand un dépôt distant est configuré.

## Réglages

| Réglage | Par défaut | Dites |
| --- | --- | --- |
| Profondeur de relecture | `light` : un relecteur critique | `fais le processus complet` |
| Déroulé | `auto` : avance jusqu’à votre décision | `demande-moi avant chaque étape` |
| Validation | `optional` : votre accord suffit | `exige une validation formelle` |
| Historique de la spec | `shared` : commité et poussé | `garde la spec en local` |
| Style des schémas | Field | `montre-moi les styles de dessin` |

## Docs

[Installation](docs/install.md) · [Glossaire](docs/glossary.md) · [Conventions](docs/conventions.md) ·
[Sécurité](docs/security.md) · [Sources](docs/sources.md) · [Développement](docs/develop.md) ·
[Maintenance](docs/maintaining.md) · [Changelog](CHANGELOG.md)

## Licence

MIT. Voir [LICENSE](LICENSE) et [NOTICE](NOTICE).
