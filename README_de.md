<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Business-Analyse-Skills für deinen Coding-Agenten.<br />
  Aus losen Notizen werden klare Features, Aufgaben, Entscheidungen und Diagramme, gespeichert als schlichtes Markdown.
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

> **Plainstory ist die abgespeckte Variante von [specwright](https://github.com/jonaskahn/specwright) mit Fokus auf Business-Analyse.**
> specwright bringt auch die Rollen Entwickler und Tester mit. Plainstory lässt sie weg und behält nur die
> Arbeit der Business-Analyse: Du formst die Features, stimmst sie mit deinem Team ab und übergibst sie an den Tracker.

## Installation

macOS und Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

Mit Node, über die Skills-CLI:

```sh
npx skills add jonaskahn/plainstory -g
```

Die Installer brauchen weder Python noch Node. Sie fragen, für welche Agenten installiert werden soll, und
installieren standardmäßig für alle Projekte; mit `--project` (unter Windows `-Project`) gilt die Installation
nur für das aktuelle Projekt. Für ein Upgrade führst du sie einfach erneut aus. Feste Versionen, Branches und
Claude-Code-Plugins findest du in [docs/install.md](docs/install.md).

**Zum Ausführen der Skills** brauchst du Python 3.10 oder neuer (nur Standardbibliothek). Git ist optional.
Die Konsole benötigt Node 24 oder neuer; `ps-start` bietet an, es zu installieren, sobald du den Plan freigibst.

## Die vier Skills

Sie laufen der Reihe nach, und du kannst jederzeit zurückspringen.

| Skill | Was er für dich übernimmt |
| --- | --- |
| `ps-start` | Findet den Projektordner oder legt einen an, nimmt deine Meilensteine entgegen oder schlägt welche vor und sagt dir, was als Nächstes ansteht. Mit `continue` geht es dort weiter, wo das Projekt steht. |
| `ps-craft` | Importiert Notizen, Dokumente und Tickets, klärt mit dir das Ziel und zerlegt es in Features mit Akzeptanzkriterien. Abgenommene Features bekommen ihre Aufgaben. Offene Punkte werden zu Fragen, Entscheidungen zu Entscheidungsdokumenten, und eine Änderung an fertiger Arbeit wird zum Change Request. |
| `ps-ship` | Veröffentlicht abgenommene Features und Aufgaben in Jira, GitHub oder GitLab, und zwar nur auf Zuruf, nach einem Probelauf und deiner erneuten Zustimmung. Auf Wunsch holt er die Status zurück. |
| `ps-view` | Öffnet eine lokale Konsole unter `http://127.0.0.1:4173`: Start, Features mit einem Trace-Tab, jedes einzelne Feature und Entscheidungen. Dort kannst du Fragen beantworten, Features abnehmen und Aufgaben bestätigen. |

Technische Bedenken werden in einfachen Worten erklärt, samt Lösungsvorschlag und Begründung. Du entscheidest:
Gehst du weiter, wird daraus eine Entscheidung; stellst du es zurück, bleibt es eine offene Frage.

## Eine Sitzung

Öffne dein Repository und sag deinem Coding-Agenten:

```text
starte eine Spezifikation für den Erstattungsablauf
```

Danach redest du einfach in normalen Sätzen weiter:

```text
importiere diese Dokumente
weiter
nimm FEAT-001 ab
ändere FEAT-001: Erstattungen bis 30 Tage erlauben
öffne die Konsole
veröffentliche FEAT-001 in Jira
hole die Status aus Jira
```

Die Slash-Befehle `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` und `/ps-continue` leisten dasselbe.

## Arbeiten mit einem Tracker

- **Veröffentlichen** zeigt immer zuerst einen Probelauf und wartet auf dein Ja.
- **Diagramme** werden als SVG gezeichnet. Vor dem Veröffentlichen bekommt jedes eine PNG-Kopie: in Jira als
  Anhang, andernfalls als Liste, die du selbst hochlädst.
- **Status** kommen nur zurück, wenn du es verlangst. Ein Tracker-Status, den das Kit nicht zuordnen kann,
  wird einmal erfragt und in `project.yaml` unter `tracker.status_map` gespeichert.
- **Änderungen nach der Veröffentlichung**: Ein noch nicht erledigter Eintrag wird bei der nächsten
  Veröffentlichung an Ort und Stelle aktualisiert. Für einen bereits erledigten wird ein Change Request
  vorgeschlagen, der nur mit deinem Ja angelegt und in beide Richtungen mit dem Feature verknüpft wird.

## Der Projektordner

Ein Projekt, ein schlichter Ordner. Den Projektnamen wählst du; der Ordner übernimmt ihn in Kleinbuchstaben,
Wörter durch `-` verbunden (ein Projekt namens „Refund Portal“ liegt in `refund-portal/`):

```text
<your-project>/
├── project.yaml          # Name, Kürzel, Einstellungen, Gruppen, Meilensteine
├── INDEX.md              # Arbeitsübersicht und nächste Schritte (generiert)
├── GUIDE.md              # wie dieser Ordner zu lesen ist
├── inputs/               # was du geliefert hast: Quellen, Assets, Snapshots
├── analysis/             # was erarbeitet wurde: Materialübersicht, Ideen
├── features/<group>/
│   └── FEAT-001.md       # das Feature, darunter unter ## Tasks seine Aufgaben
├── diagrams/             # FEAT-001.flow.svg und FEAT-001.flow.png
├── review/FEAT-001/      # Review-Paket und Kurzfassung
├── questions/            # Q-001--<slug>.md
├── decisions/            # DEC-001--<slug>.md
├── changes/              # CR-001.md
└── .metadata/            # Registry, Logs, generierte Daten
```

Deine persönlichen Einstellungen liegen in `~/.plainstory`. Jeder Schritt endet mit einem Commit und, sofern
ein Remote gesetzt ist, mit einem Push. Sag `halte die Spezifikation lokal` oder `mach den Ablauf schlanker`,
um das zu ändern.

## Dokumentation

[Installation](docs/install.md) · [Glossar](docs/glossary.md) · [Konventionen](docs/conventions.md) ·
[Sicherheit](docs/security.md) · [Quellen](docs/sources.md) · [Changelog](CHANGELOG.md)

## An Plainstory mitarbeiten

```sh
make lint      # Formatprüfung, Ruff, Prüfungen von Quellcode und Bundle
make test      # Unit-Tests und Tests der Skill-Bibliothek
make console   # Typprüfung und Tests der Konsole (Node 24)
```

Gemeinsam genutzter Code liegt in `skills/_shared/` und wird von `make format` in jeden Skill kopiert.

## Lizenz

MIT. Siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).
