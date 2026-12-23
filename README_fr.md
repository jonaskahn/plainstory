<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Des compétences d'analyse métier pour votre agent de code.<br />
  De simples notes à des fonctionnalités que votre équipe peut construire, validées d'abord avec vous, conservées en Markdown brut.
</p>

<p align="center">
  <a href="#pourquoi">Pourquoi</a> ·
  <a href="#dans-quels-cas">Quand</a> ·
  <a href="#où-il-fonctionne">Où</a> ·
  <a href="#utilisation">Comment</a> ·
  <a href="#les-quatre-skills">Skills</a> ·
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
  <img src="docs/diagrams/traditional-vs-plainstory.svg" alt="La méthode habituelle : une idée, des réunions et du chat, un ticket, l'équipe devine, la revue trouve le manque, on refait, et encore. Avec Plainstory : des notes, Discover, l'objectif validé, des fonctionnalités avec critères, vous acceptez, les tâches, l'outil de suivi ou le Markdown." width="100%" />
</p>

## Démo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

La démo est enregistrée avec [Specwright](https://github.com/jonaskahn/specwright), le kit plus complet dont
Plainstory est tiré. Plainstory en garde la partie analyse métier et laisse de côté les rôles de développeur et
de testeur.

## Pourquoi

- **Ce qui a été convenu se perd.** Cela vit dans les réunions et le chat, et le ticket n'en garde qu'un résumé.
  Plainstory consigne chaque réponse, chaque décision et chaque question ouverte dans un fichier.
- **L'équipe qui construit devine les trous.** Ici, une fonctionnalité a des critères d'acceptation, des règles
  avec des exemples et plus aucune question métier ouverte avant que quiconque la construise.
- **Personne ne sait ce qui a été accepté.** Vous acceptez le texte exact. Une modification ultérieure apparaît
  comme un changement, et chaque tâche remonte à un critère.

## Dans quels cas

- Vous avez une idée, des notes, des documents, des tickets ou des maquettes, et il vous faut des fonctionnalités
  qu'une équipe peut construire.
- Un produit doit évoluer, et vous voulez que le changement soit écrit, relu et tracé, pas perdu dans un fil de
  discussion.
- Votre équipe travaille avec Jira, GitHub ou GitLab et veut que les éléments y soient rédigés.
- Vous voulez une image d'un parcours, d'un groupe de fonctionnalités ou d'un plan, tirée de ce qui a été convenu.

Pas pour une correction d'une ligne, ni pour écrire du code : Plainstory s'arrête aux tâches confirmées.

## Où il fonctionne

- **Dans votre agent de code** (Claude Code, Codex, Cursor et les autres que l'installateur trouve), sous forme
  de quatre skills auxquels vous parlez avec vos propres mots.
- **Dans un dossier de projet** en Markdown brut, à côté de vos documents, jamais dans un dépôt de code. Avec
  Git, chaque étape est commitée.
- **Sur votre machine.** La console s'ouvre sur `http://127.0.0.1:4173`, et rien n'est envoyé nulle part sauf si
  vous publiez dans un outil de suivi.

## Utilisation

### Installation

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

Les installateurs n'ont besoin ni de Python ni de Node, et demandent pour quels agents installer. Relancez-les
pour mettre à jour. Les skills exigent Python 3.10 ou plus récent ; la console exige aussi Node 24, que
`ps-start` propose d'installer une fois que vous avez donné votre accord. Versions, branches et plugins :
[docs/install.md](docs/install.md).

### Une première session

```text
démarre une spécification pour le parcours de remboursement
```

`ps-start` crée le dossier du projet et vous demande de quels documents vous disposez. `ps-craft` explore ensuite
l'idée avec vous : l'objectif, les personnes concernées et les questions ouvertes, quelques-unes à la fois,
chacune avec une réponse suggérée. Vous validez l'objectif, puis le découpage en fonctionnalités et en jalons.
Chaque fonctionnalité est rédigée, vérifiée par un relecteur indépendant et acceptée par vous ; ses tâches
suivent.

### Phrases du quotidien

| Vous dites | Ce qui se passe |
| --- | --- |
| `continue` | Reprend là où en est le projet et avance jusqu'à ce que vous ayez à décider. |
| `importe ces documents` | Lit les documents par lots et en dresse une carte. |
| `accepte FEAT-001` | Accepte le texte exact que vous avez relu ; ses tâches sont confirmées ensuite. |
| `modifie FEAT-001 : autoriser les remboursements jusqu'à 30 jours` | Le modifie sur place, ou propose une demande de changement s'il est terminé. |
| `dessine FEAT-001`, `fais un diagramme du groupe remboursements` | En dessine une image ; vous choisissez s'il faut la garder et où. |
| `qu'y a-t-il dans m1` | Montre les fonctionnalités du jalon et où en est chacune. |
| `ouvre la console` | Ouvre la console locale : répondre aux questions, accepter, confirmer des tâches. |
| `publie FEAT-001 dans Jira` | Montre une simulation, puis publie après votre nouvel accord. |
| `synchronise les statuts depuis Jira` | Rapatrie les statuts, uniquement quand vous le demandez. |

Les commandes `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` et `/ps-continue` font la même chose.
Un point technique est expliqué simplement, avec une approche suggérée : si vous allez de l'avant, il devient une
décision ; si vous le mettez de côté, il reste une question ouverte.

## Les quatre skills

| Skill | Ce qu'il fait pour vous |
| --- | --- |
| `ps-start` | Trouve le dossier du projet ou en crée un, reprend vos jalons ou en propose, et oriente chaque demande vers le skill qui en est responsable. |
| `ps-craft` | Importe les documents, mène Discover, découpe le périmètre, rédige et relit les fonctionnalités, rédige leurs tâches, consigne questions, décisions et changements, et dessine des images. |
| `ps-ship` | Publie les fonctionnalités et tâches acceptées dans Jira, GitHub ou GitLab, uniquement quand vous le demandez, après une simulation et votre accord. Il rapatrie les statuts sur demande. |
| `ps-view` | Ouvre la console locale : Accueil, Fonctionnalités avec un onglet de traçabilité, chaque fonctionnalité et Décisions. |

## Le dossier du projet

```text
refund-portal/
├── project.yaml          # nom, clé, paramètres, groupes, jalons
├── INDEX.md              # tableau de travail et prochaines étapes (généré)
├── inputs/               # ce que vous avez fourni : sources, ressources, instantanés
├── analysis/             # ce qui a été compris : carte des documents, fiches d'idée
├── features/<group>/
│   └── FEAT-001.md       # la fonctionnalité, puis ses tâches sous ## Tasks
├── diagrams/             # FEAT-001.flow.svg, et sa copie PNG pour l'outil de suivi
├── review/FEAT-001/      # dossier de revue et synthèse
├── questions/  decisions/  changes/
└── .metadata/            # registre, journaux, données générées
```

Chaque étape se termine par un commit, et par un push si un dépôt distant est configuré.

## Paramètres

| Paramètre | Par défaut | Dites |
| --- | --- | --- |
| Profondeur de revue | `light` : un relecteur critique | `passe au processus complet` |
| Déroulement | `auto` : avance jusqu'à ce que vous décidiez | `demande-moi avant chaque étape` |
| Validation | `optional` : votre acceptation suffit | `exige une validation formelle` |
| Historique de la spécification | `shared` : commité et poussé | `garde la spécification en local` |
| Style des diagrammes | Field | `montre-moi les styles de dessin` |

## Documentation

[Installation](docs/install.md) · [Glossaire](docs/glossary.md) · [Conventions](docs/conventions.md) ·
[Sécurité](docs/security.md) · [Sources](docs/sources.md) · [Développement](docs/develop.md) ·
[Journal des modifications](CHANGELOG.md)

## Licence

MIT. Voir [LICENSE](LICENSE) et [NOTICE](NOTICE).
