<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Aus verstreuten Notizen werden Features, die dein Team bauen kann, vorher mit dir abgestimmt.<br />
  Business-Analyse für deinen Coding-Agenten oder einen KI-Chat, als schlichtes Markdown.
</p>

<p align="center">
  <a href="#anwendungsfälle">Anwendungsfälle</a> ·
  <a href="#loslegen">Loslegen</a> ·
  <a href="#die-fünf-skills">Skills</a> ·
  <a href="#der-projektordner">Projektordner</a> ·
  <a href="docs/install.md">Doku</a>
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
  <img src="docs/diagrams/plainstory-banner.svg" alt="Wann: eine Idee soll zu Features werden, eine Änderung soll festgehalten und nachverfolgt werden, oder ein Team arbeitet mit Jira, GitHub oder GitLab. Warum: jede Entscheidung steht in einer Datei, nichts wird auf einer offenen Frage gebaut, und du gibst genau den Text frei, der ausgeliefert wird. Wie: Notizen teilen, Discover, Ziel abstimmen, schreiben und prüfen, Text freigeben, Aufgaben übergeben." width="100%" />
</p>

Du sprichst; Plainstory hört zu, stellt die richtigen Fragen und schreibt alles auf. Du entscheidest: Nichts gilt, bevor du den genauen Wortlaut freigibst.

## Anwendungsfälle

<p align="center">
  <img src="docs/diagrams/plainstory-use-cases.svg" alt="Vier Einstiege. Eine neue Idee formen: sag starte eine Spezifikation für Rückerstattungen. Dokumente verstehen: sag importiere diesen Ordner. Vereinbartes ändern: sag ändere FEAT-004: Rückerstattung bis 30 Tage. Arbeit ans Team geben: sag veröffentliche FEAT-004 in Jira." width="100%" />
</p>

### Eine neue Idee formen

Du hast eine grobe Idee und eine Frist. Sag `starte eine Spezifikation für den Rückerstattungsablauf`. Plainstory fragt nach Ziel, Beteiligten und dem, was noch offen ist, ein paar Fragen auf einmal, jede mit einer vorgeschlagenen Antwort. Du stimmst das Ziel und die Aufteilung in Meilensteine ab; es schreibt jedes Feature mit Akzeptanzkriterien und lässt es prüfen, bevor es bei dir ankommt.

**Du bekommst** Features, die ein Team ohne Raten bauen kann, und Aufgaben, die auf jedes Kriterium zurückführen.

### Einen Stapel Dokumente verstehen

Spezifikationen, Tickets, E-Mails und Mockups liegen verstreut in Ordnern. Sag `importiere diesen Ordner`. Plainstory liest sie in Stapeln, prüft sie auf Geheimnisse und erstellt eine Karte dessen, was sie sagen, wo sie übereinstimmen und wo sie sich widersprechen. Ein Widerspruch wird zu einer Frage an dich, nie zu einer stillen Wahl.

**Du bekommst** ein Gesamtbild des Materials, und jede Aussage in einem Feature mit Quelle.

### Vereinbartes ändern

Die Rückerstattungsfrist steigt von 14 auf 30 Tage. Sag `ändere FEAT-004: Rückerstattung bis 30 Tage`. Plainstory prüft, wo das Feature steht. Noch nicht erledigt, wird es direkt geändert; schon erledigt, schlägt es einen Änderungsantrag vor und öffnet ihn nach deinem Ja. Eine Änderung erreicht jedes betroffene Feature, und du gibst sie einmal frei.

**Du bekommst** eine klare Spur, was sich geändert hat, warum und wann du es freigegeben hast.

### Arbeit ans Team übergeben

Dein Team arbeitet mit Jira, GitHub oder GitLab. Sag `veröffentliche FEAT-004 in Jira`. Plainstory zeigt zuerst einen Probelauf und schreibt nichts ohne dein erneutes Ja. Später holt `synchronisiere den Status aus Jira` die Status zurück.

**Du bekommst** Tracker-Einträge aus dem freigegebenen Text, mit ihren Features verknüpft.

### Als Bild sehen

Ein Ablauf lässt sich leichter abstimmen, wenn man ihn sieht. Sag `zeichne FEAT-004` oder `zeichne ein Diagramm der Gruppe Rückerstattungen`. Plainstory zeichnet es aus dem abgestimmten Text, im Stil deiner Wahl, und fragt, ob und wo es gespeichert werden soll.

**Du bekommst** jedes Bild, das du behältst, als sauberes SVG und als PNG, fertig für eine Seite, eine Folie oder ein Ticket.

### Im Browser prüfen und freigeben

Sag `öffne die Konsole`. Eine lokale Seite zeigt jedes Feature, seine Nachverfolgung und die offenen Entscheidungen. Dort kannst du Fragen beantworten, Features abnehmen und Aufgaben bestätigen; nichts verlässt deinen Rechner.

## Loslegen

Plainstory gibt es in zwei Editionen. Beide folgen denselben Regeln und schreiben dieselben Dateien.

|  | Core | Full |
| --- | --- | --- |
| **Wo** | in einem Chat: Claude, ChatGPT oder Gemini | in einem Coding-Agenten: Claude Code, Codex, Cursor und andere |
| **Was es ist** | ein kleiner Skill als ZIP zum Hochladen | fünf Skills, mit einem Befehl installiert |
| **Was es kann** | Material lesen, fragen, aufteilen, schreiben, prüfen, Aufgaben ableiten, Änderungen verfolgen, erklären, zeichnen | dasselbe, dazu Jira, GitHub und GitLab, die Konsole, Git-Verlauf, große Dokumentmengen, gründlichere Prüfungen und 20 Bildtypen |
| **Dein Projekt** | ein ZIP, das du herunterlädst und beim nächsten Mal wieder anhängst | ein Ordner neben deinen Dokumenten |

Unsicher? Fang mit Core an. Full öffnet ein ZIP aus Core unverändert, beim Wechsel geht also nichts verloren.

### Core: in einem Chat

1. Lade `plainstory-core-<version>.zip` vom [neuesten Release](https://github.com/jonaskahn/plainstory/releases/latest) herunter. Nicht entpacken.
2. Füge es in den Skill-Einstellungen der App hinzu.
3. Hänge deine Notizen an oder beschreibe die Idee und sag `nutze plainstory: starte eine Spezifikation für den Rückerstattungsablauf`.

Du bekommst das Projekt als ZIP und jedes Bild als SVG und PNG. Hänge das ZIP in einem neuen Chat an und sag `weiter`.

### Full: mit deinem Coding-Agenten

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

Die Installer brauchen weder Python noch Node und fragen, für welche Agenten installiert wird (Claude Code, Codex, Cursor und alle weiteren, die sie finden). Zum Aktualisieren einfach erneut ausführen. Die Skills brauchen Python 3.10 oder neuer; die Konsole braucht zusätzlich Node 24, das `ps-start` nach deiner Zustimmung installiert. Versionen, Branches und Plugins: [docs/install.md](docs/install.md).

Öffne dann deinen Coding-Agenten in dem Ordner mit deinen Dokumenten und sag:

```text
starte eine Spezifikation für den Rückerstattungsablauf
```

`weiter` macht immer dort weiter, wo das Projekt steht. Die Slash-Befehle `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view`, `/ps-explain` und `/ps-continue` tun dasselbe.

## Die fünf Skills

| Skill | Was er für dich tut |
| --- | --- |
| `ps-start` | Findet oder erstellt den Projektordner, übernimmt deine Meilensteine oder schlägt welche vor und leitet jede Anfrage an den zuständigen Skill. |
| `ps-craft` | Importiert Material, führt Discover durch, teilt den Umfang auf, schreibt und prüft Features, schreibt ihre Aufgaben, hält Fragen, Entscheidungen und Änderungen fest und zeichnet Bilder. |
| `ps-ship` | Veröffentlicht freigegebene Features und Aufgaben in Jira, GitHub oder GitLab, nur auf Wunsch, nach einem Probelauf und deinem Ja. |
| `ps-view` | Öffnet die lokale Konsole: Start, Features mit Trace-Tab, jedes Feature und Entscheidungen. |
| `ps-explain` | Beantwortet Was, Warum oder Was-wäre-wenn zu einem Element: wo es steht, was als Nächstes kommt, was eine Änderung berühren würde. Ändert nichts. |

Ein technisches Thema wird in einfachen Worten erklärt, mit einem vorgeschlagenen Weg. Gehst du ihn, wird daraus eine Entscheidung; parkst du es, bleibt es eine offene Frage.

## Der Projektordner

```text
refund-portal/
├── project.yaml          # Name, Kürzel, Einstellungen, Gruppen, Meilensteine
├── INDEX.md              # Arbeitsboard und nächste Schritte (generiert)
├── inputs/               # was du gegeben hast: Quellen, Assets, Snapshots
├── analysis/             # was gelernt wurde: Materialkarte, Ideen-Briefs
├── features/<group>/
│   └── FEAT-001.md       # das Feature, darunter seine Aufgaben unter ## Tasks
├── diagrams/             # FEAT-001.flow.svg und .png, samt ihrer Vorlage
├── review/FEAT-001/      # Review-Paket und Brief
├── questions/  decisions/  changes/
└── .metadata/            # Register, Logs, generierte Daten
```

Er liegt neben deinen Dokumenten, nie in einem Code-Repository. Mit Git wird jeder Schritt committet und gepusht, sobald ein Remote eingerichtet ist.

## Einstellungen

| Einstellung | Standard | Sag |
| --- | --- | --- |
| Prüftiefe | `light`: ein kritischer Prüfer | `mach den Prozess vollständig` |
| Ablauf | `auto`: läuft, bis du entscheidest | `frag mich vor jedem Schritt` |
| Freigabe | `optional`: deine Freigabe reicht | `verlange eine formelle Freigabe` |
| Spec-Verlauf | `shared`: committet und gepusht | `halte die Spezifikation lokal` |
| Diagrammstil | Field | `zeig mir die Zeichenstile` |

## Doku

[Installation](docs/install.md) · [Glossar](docs/glossary.md) · [Konventionen](docs/conventions.md) ·
[Sicherheit](docs/security.md) · [Quellen](docs/sources.md) · [Entwicklung](docs/develop.md) ·
[Pflege](docs/maintaining.md) · [Changelog](CHANGELOG.md)

## Lizenz

MIT. Siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).
