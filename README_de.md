<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Business-Analyse-Skills für deinen Coding-Agenten.<br />
  Aus losen Notizen werden Features, die dein Team bauen kann, zuerst mit dir abgestimmt und als schlichtes Markdown gespeichert.
</p>

<p align="center">
  <a href="#warum">Warum</a> ·
  <a href="#wann-es-passt">Wann</a> ·
  <a href="#wo-es-läuft">Wo</a> ·
  <a href="#so-nutzt-du-es">Wie</a> ·
  <a href="#die-vier-skills">Skills</a> ·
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
  <img src="docs/diagrams/traditional-vs-plainstory.svg" alt="Der übliche Weg: eine Idee, Meetings und Chat, ein Ticket, das Team rät, das Review findet die Lücke, Nacharbeit, und noch einmal. Mit Plainstory: Notizen, Discover, das Ziel abgestimmt, Features mit Kriterien, du nimmst ab, Aufgaben, der Tracker oder Markdown." width="100%" />
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

Die Demo wurde mit [Specwright](https://github.com/jonaskahn/specwright) aufgenommen, dem größeren Kit, aus dem
Plainstory entstanden ist. Plainstory behält dessen Business-Analyse-Teil und lässt die Rollen Entwickler und
Tester weg.

## Warum

- **Was vereinbart wurde, geht verloren.** Es steckt in Meetings und Chats, und im Ticket steht nur eine
  Zusammenfassung. Plainstory schreibt jede Antwort, jede Entscheidung und jede offene Frage in eine Datei.
- **Wer baut, rät die Lücken.** Ein Feature hat hier Akzeptanzkriterien, Regeln mit Beispielen und keine offene
  fachliche Frage mehr, bevor jemand es baut.
- **Niemand weiß, was abgenommen wurde.** Du nimmst den genauen Text ab. Eine spätere Bearbeitung erscheint als
  Änderung, und jede Aufgabe lässt sich auf ein Kriterium zurückführen.

## Wann es passt

- Du hast eine Idee, Notizen, Dokumente, Tickets oder Mockups und brauchst Features, die ein Team bauen kann.
- Ein Produkt braucht eine Änderung, und du willst sie aufgeschrieben, geprüft und nachverfolgbar haben, statt
  dass sie in einem Thread untergeht.
- Dein Team arbeitet mit Jira, GitHub oder GitLab und will die Einträge dafür geschrieben haben.
- Du willst ein Bild von einem Ablauf, einer Gruppe von Features oder einem Plan, gezeichnet aus dem, was
  vereinbart wurde.

Nicht für einen Einzeiler-Fix und nicht zum Programmieren: Plainstory hört bei bestätigten Aufgaben auf.

## Wo es läuft

- **In deinem Coding-Agenten** (Claude Code, Codex, Cursor und die anderen, die der Installer findet), als vier
  Skills, mit denen du in normalen Sätzen sprichst.
- **In einem Projektordner** aus schlichtem Markdown, neben deinen Dokumenten, nie in einem Code-Repository.
  Mit Git wird jeder Schritt committet.
- **Auf deinem Rechner.** Die Konsole öffnet sich unter `http://127.0.0.1:4173`, und nichts wird irgendwohin
  gesendet, außer du veröffentlichst in einen Tracker.

## So nutzt du es

### Installation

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

Die Installer brauchen weder Python noch Node und fragen, für welche Agenten installiert werden soll. Für ein
Upgrade führst du sie einfach erneut aus. Die Skills brauchen Python 3.10 oder neuer; die Konsole braucht
zusätzlich Node 24, das `ps-start` nach deiner Zustimmung zu installieren anbietet. Versionen, Branches und
Plugins: [docs/install.md](docs/install.md).

### Eine erste Sitzung

```text
starte eine Spezifikation für den Erstattungsablauf
```

`ps-start` legt den Projektordner an und fragt, welches Material du hast. Danach geht `ps-craft` die Idee mit dir
durch: das Ziel, die beteiligten Menschen und die offenen Fragen, ein paar auf einmal, jede mit einer
vorgeschlagenen Antwort. Du stimmst dem Ziel zu, dann der Aufteilung in Features und Meilensteine. Jedes Feature
wird geschrieben, von einem unabhängigen Reviewer geprüft und von dir abgenommen; danach folgen seine Aufgaben.

### Sätze für jeden Tag

| Du sagst | Was passiert |
| --- | --- |
| `weiter` | Macht dort weiter, wo das Projekt steht, bis du etwas entscheiden musst. |
| `importiere diese Dokumente` | Liest das Material in Portionen und erstellt eine Übersicht daraus. |
| `nimm FEAT-001 ab` | Nimmt genau den Text ab, den du geprüft hast; als Nächstes werden seine Aufgaben bestätigt. |
| `ändere FEAT-001: Erstattungen bis 30 Tage erlauben` | Ändert es an Ort und Stelle oder schlägt einen Change Request vor, wenn es erledigt ist. |
| `zeichne FEAT-001`, `mach ein Diagramm der Erstattungsgruppe` | Zeichnet ein Bild davon; du entscheidest, ob und wo es gespeichert wird. |
| `was ist in m1` | Zeigt die Features des Meilensteins und wo jedes steht. |
| `öffne die Konsole` | Öffnet die lokale Konsole: Fragen beantworten, abnehmen, Aufgaben bestätigen. |
| `veröffentliche FEAT-001 in Jira` | Zeigt einen Probelauf und veröffentlicht erst nach deinem erneuten Ja. |
| `hole die Status aus Jira` | Holt die Status zurück, nur wenn du darum bittest. |

Die Slash-Befehle `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` und `/ps-continue` leisten dasselbe.
Technische Bedenken werden in einfachen Worten erklärt, samt Lösungsvorschlag: Gehst du weiter, wird daraus eine
Entscheidung; stellst du es zurück, bleibt es eine offene Frage.

## Die vier Skills

| Skill | Was er für dich übernimmt |
| --- | --- |
| `ps-start` | Findet den Projektordner oder legt einen an, nimmt deine Meilensteine entgegen oder schlägt welche vor und leitet jede Anfrage an den Skill weiter, der dafür zuständig ist. |
| `ps-craft` | Importiert Material, führt Discover durch, teilt den Umfang auf, schreibt und prüft Features, schreibt ihre Aufgaben, hält Fragen, Entscheidungen und Änderungen fest und zeichnet Bilder. |
| `ps-ship` | Veröffentlicht abgenommene Features und Aufgaben in Jira, GitHub oder GitLab, nur auf Zuruf, nach einem Probelauf und deinem Ja. Auf Wunsch holt er die Status zurück. |
| `ps-view` | Öffnet die lokale Konsole: Start, Features mit einem Trace-Tab, jedes einzelne Feature und Entscheidungen. |

## Der Projektordner

```text
refund-portal/
├── project.yaml          # Name, Kürzel, Einstellungen, Gruppen, Meilensteine
├── INDEX.md              # Arbeitsübersicht und nächste Schritte (generiert)
├── inputs/               # was du geliefert hast: Quellen, Assets, Snapshots
├── analysis/             # was erarbeitet wurde: Materialübersicht, Ideenskizzen
├── features/<group>/
│   └── FEAT-001.md       # das Feature, darunter unter ## Tasks seine Aufgaben
├── diagrams/             # FEAT-001.flow.svg und seine PNG-Kopie für den Tracker
├── review/FEAT-001/      # Review-Paket und Kurzfassung
├── questions/  decisions/  changes/
└── .metadata/            # Registry, Logs, generierte Daten
```

Jeder Schritt endet mit einem Commit und, sofern ein Remote gesetzt ist, mit einem Push.

## Einstellungen

| Einstellung | Standard | Sag |
| --- | --- | --- |
| Review-Tiefe | `light`: ein kritischer Reviewer | `mach den Ablauf vollständig` |
| Ablauf | `auto`: läuft weiter, bis du entscheidest | `frag mich vor jedem Schritt` |
| Freigabe | `optional`: deine Abnahme genügt | `verlange eine formelle Freigabe` |
| Spezifikationsverlauf | `shared`: committet und gepusht | `halte die Spezifikation lokal` |
| Diagrammstil | Field | `zeig mir die Zeichenstile` |

## Dokumentation

[Installation](docs/install.md) · [Glossar](docs/glossary.md) · [Konventionen](docs/conventions.md) ·
[Sicherheit](docs/security.md) · [Quellen](docs/sources.md) · [Entwicklung](docs/develop.md) ·
[Changelog](CHANGELOG.md)

## Lizenz

MIT. Siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).
