"""Rules that read only the text of one document: criteria, wording, measures, unknowns, tasks.

They look at no other file and need no project, so every reader of a feature applies the same
ones: the lint gate (ps_lint.py), the feature compiler, the task check and the core edition
(core/plainstory). A rule that needs the project around the text stays with its caller.

Each check calls `emit(rule, message, line, subject)`; the caller decides what a finding does.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from kitlib import cite, featdoc, frontmatter, ids, markdown, schema

# Findings to weigh, never a reason to refuse a text; the second set only while it is reviewed.
ADVICE = frozenset({"L-009", "L-015", "L-090"})
ADVICE_IN_REVIEW = frozenset({"L-012"})

# Artifact titles that name nothing.
PLACEHOLDER_TITLES = {
    "reserved feature",
    "tbd",
    "tba",
    "todo",
    "untitled",
    "placeholder",
    "title",
    "n/a",
    "none",
}


def placeholder_title(title, identity=""):
    plain = str(title).strip().strip("()[]<>.").casefold()
    return not plain or plain in PLACEHOLDER_TITLES or plain == str(identity).casefold()


BANNED = (
    "fast",
    "quick",
    "slow",
    "efficient",
    "responsive",
    "scalable",
    "robust",
    "reliable",
    "flexible",
    "modern",
    "seamless",
    "user-friendly",
    "intuitive",
    "easy",
    "simple",
    "straightforward",
    "clean",
    "nice",
    "some",
    "many",
    "few",
    "several",
    "most",
    "various",
    "a lot",
    "minimal",
    "large",
    "small",
    "soon",
    "asap",
    "quickly",
    "real-time",
    "near real-time",
    "immediately",
    "periodically",
    "should",
    "may",
    "might",
    "could",
    "ideally",
    "preferably",
    "where possible",
    "if possible",
    "as appropriate",
    "as needed",
    "where applicable",
    "etc.",
    "and so on",
    "and/or",
    "tbd",
    "tbc",
    "appropriate",
    "adequate",
    "reasonable",
    "sufficient",
    "best practice",
    "industry standard",
    "state of the art",
    "compliant",
    "handle errors gracefully",
    "ensure",
    "support",
    "handle",
    "manage",
    "process",
    "provide",
    "allow",
    "enable",
    "optimize",
    "improve",
    "enhance",
    "minimize",
    "maximize",
)
IMPL = (
    "sql",
    "endpoint",
    "microservice",
    "kafka",
    "redis",
    "react",
    "database table",
    "json",
    "http 500",
)
# Exact limits (all, always, never, every, any, 100%) are not in BANNED: they state a bound.
# Two phrases hold a banned word without its vague sense: "at most" is a limit, and
# "support agent" names a role, not a verb.
PRECISE_PHRASE = re.compile(
    r"\bat\s+most\b|\bsupport\s+(?:agent|team|staff|role|desk|ticket)s?\b", re.I
)
REQUIREMENTS = {
    "Goal",
    "Acceptance criteria",
    "Business rules",
    "Non-functional",
    "Edge cases and error behavior",
    "UI/UX",
}


def visible(body):
    """Blank fenced material without shifting source positions."""
    lines, fence = [], None
    for line in body.splitlines():
        m = re.match(r"^\s*(\x60{3,}|~{3,})", line)
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            lines.append("")
        else:
            lines.append("" if fence else line)
    return "\n".join(lines)


@dataclass
class Doc:
    path: str
    raw: str
    parsed: frontmatter.Parsed
    # A feature or change request file holds its tasks under `## Tasks` (kitlib/featdoc.py):
    # the task check reads them; every document rule reads the part above.
    tasks_raw: str = ""

    @classmethod
    def read(cls, path, base):
        return cls.from_text(str(path.relative_to(base)), path.read_text(encoding="utf-8"))

    @classmethod
    def from_text(cls, path, raw):
        parsed = frontmatter.parse(raw)
        tasks_raw = ""
        if parsed.fm and str(parsed.fm.get("type")) in ("feature", "cr"):
            tasks_raw = featdoc.tasks_doc(raw) or ""
            if tasks_raw:
                raw = featdoc.without_tasks(raw)
                parsed = frontmatter.parse(raw)
        return cls(path, raw, parsed, tasks_raw)

    @property
    def fm(self):
        return self.parsed.fm or {}

    @property
    def spec_id(self):
        return str(self.fm.get("id", ""))

    @property
    def snapshot(self):
        return self.fm.get("type") == "snapshot" and self.fm.get("source_kind") == "jira-issue"

    @property
    def feature_doc(self):
        return self.snapshot or self.fm.get("type") == "feature"

    @property
    def body(self):
        return visible(self.parsed.body)

    @property
    def sec(self):
        return markdown.sections(self.body, first_line=self.parsed.body_line)

    @property
    def ac(self):
        return markdown.ac_blocks(self.sec.get("Acceptance criteria"))

    def text(self, section):
        sec = self.sec.get(section)
        return sec.text if sec else ""

    def line(self, section):
        sec = self.sec.get(section)
        return sec.line if sec else self.parsed.body_line


# ---- acceptance criteria ------------------------------------------------------------------------


def rules_without_example(rules: str, criteria: str) -> list[str]:
    """Rules nobody can check by example: no `Example:` on the rule, and no criterion, table row
    or table heading that names it. Each is returned as its first words."""
    found = []
    for item in re.split(r"\n(?=\s*[-*] (?:\*\*)?BR-)", rules):
        text = item.strip().lstrip("-* ").replace("**", "")
        if not text or text.lower().startswith("none") or re.search(r"\bExample:\s*\S", text, re.I):
            continue
        rule = re.match(r"BR-\d{3}", text)
        if rule is None or not re.search(rf"\b{rule.group(0)}\b", criteria):
            found.append(" ".join(text.split()[:6]))
    return found


# Lint L-006 counts the same way, so a feature is not refused only at the accept.
MIN_CRITERIA = 2


def criteria(doc, feat, emit):
    """L-006, L-003, L-017, L-007 and L-008 for the criteria of one feature."""
    if len(doc.ac) < MIN_CRITERIA:
        emit(
            "L-006",
            f"provide at least {MIN_CRITERIA} active acceptance criteria",
            doc.line("Acceptance criteria"),
        )
    acsec = doc.sec.get("Acceptance criteria")
    headings = markdown.iter_sections(doc.body, level=3, first_line=doc.parsed.body_line)
    acid_list = [s.name.split()[0] for s in headings if s.name.startswith("AC-")]
    tables = markdown.ac_tables(acsec)
    acid_list += [row[0].strip("*") for t in tables for _, row, _ in t.rows if row]
    if len(acid_list) != len(set(acid_list)):
        emit("L-003", "acceptance criterion ID is repeated", doc.line("Acceptance criteria"))
    numbers = []
    for acid in [*doc.ac, *markdown.ac_tombstones(acsec)]:
        parsed = ids.parse_ac(acid)
        if parsed and feat == f"FEAT-{parsed[0]:03}" and parsed[1] > 0:
            numbers.append(parsed[1])
        else:
            emit(
                "L-017",
                f"{acid} must match {feat} and use a positive ordinal",
                doc.line("Acceptance criteria"),
                acid,
            )
    if numbers and (
        len(numbers) != len(set(numbers)) or min(numbers) != 1 or len(set(numbers)) != max(numbers)
    ):
        emit(
            "L-017",
            "keep withdrawn ordinals as tombstones; do not reuse them",
            doc.line("Acceptance criteria"),
        )
    for table in tables:
        for number, row, _ in table.rows:
            gone = bool(row) and row[0].startswith("~~")
            if not gone and len(row) != len(table.header):
                wanted = len(table.header)
                emit("L-007", f"row has {len(row)} cells, its table has {wanted}", number)
    if acsec:
        grouped = {number for table in tables for number, _ in table.lead}
        for number, line in acsec.lines:
            if number in grouped:
                continue  # the heading of a criteria table names no criterion
            if line.startswith("### ") and not re.match(r"### AC-\d{3}-\d+\b", line):
                emit("L-017", "acceptance heading needs a numbered AC ID", number)
    for acid, ac in doc.ac.items():
        # A step opens its line; the same word inside a sentence is only a word.
        positions = [
            re.search(rf"^\s*(?:[-*]\s+)?(?:\*\*)?{word}\b", ac.text, re.I | re.M)
            or re.search(rf"\b{word}\b", ac.text)
            for word in ("Given", "When", "Then")
        ]
        unanswered = schema.UNKNOWN_MARKER.search(ac.text)
        if unanswered and positions[1] is None:
            positions[1] = unanswered
        if any(p is None for p in positions) or [p.start() for p in positions if p] != sorted(
            p.start() for p in positions if p
        ):
            emit("L-007", f"{acid}: put Given, When, Then in order", ac.line, acid)
        if not unanswered and not re.search(
            r'\d|"[^"\n]+"|“[^”\n]+”|(?<!\w)\x27[^\x27\n]+\x27|\x60[^\x60\n]+\x60', ac.text
        ):
            emit("L-008", f"{acid}: add a number or observable literal", ac.line, acid)


# ---- sections -----------------------------------------------------------------------------------


def ui_states(doc, emit):
    """L-012: a UI/UX section names the four states."""
    # Only Goal and Acceptance criteria are required: an absent section is not checked.
    ui = doc.text("UI/UX")
    if ui.strip() and not all(
        re.search(rf"\b{s}\b", ui, re.I) for s in ("default", "empty", "loading", "error")
    ):
        emit("L-012", "list the four UI states, or drop the section", doc.line("UI/UX"))


def exclusions(doc, emit):
    """L-013 and L-018: each exclusion has a reason; an accepted feature has no open question."""
    fm = doc.fm
    scope_out = doc.text("Out of scope")
    if scope_out.strip():
        items = [line for line in scope_out.splitlines() if re.match(r"\s*[-*] ", line)]
        if not items or any(not re.search(r"reason:\s*\S", line, re.I) for line in items):
            emit(
                "L-013",
                "give each exclusion a reason:, or drop the section",
                doc.line("Out of scope"),
            )
    questions = doc.text("Open questions").strip()
    if fm["status"] in {"ready-to-publish", "published", "ready-for-dev"} and questions:
        emit("L-018", "resolve the questions, then drop the section", doc.line("Open questions"))


def unknowns(doc, emit):
    """The number of unknowns a text still holds; L-014 names each one written another way."""
    fm = doc.fm
    markers = doc.body.count("[NEEDS CLARIFICATION")
    if doc.feature_doc or fm["type"] in {"br", "nfr"}:
        # A feature writes an unknown one way; another spelling counts and is named.
        body = re.sub(r"\x60[^\x60\n]*\x60|\"[^\"\n]*\"|“[^”\n]*”", "", doc.body)
        for match in schema.FOREIGN_UNKNOWN.finditer(body):
            markers += 1
            line = doc.parsed.body_line + body.count("\n", 0, match.start())
            emit("L-014", f"write '{match.group(0)}' as [NEEDS CLARIFICATION: Q-NNN]", line)
    return markers


_RULE_LINE = re.compile(r"^\s*[-*]\s+(?:\*\*)?((?:BR|NFR|FR)-(?:[A-Z]+-)?\d+)\b")


def rule_texts(body: str) -> dict[str, str]:
    """Rules a feature states itself: ID -> its line under Business rules or Non-functional."""
    found: dict[str, str] = {}
    sections = markdown.sections(body)
    for name in ("Business rules", "Non-functional"):
        for _, line in sections[name].lines if name in sections else []:
            match = _RULE_LINE.match(line)
            if match:
                found.setdefault(match.group(1), line.strip().lstrip("-* ").strip())
    return found


# ---- a whole feature ----------------------------------------------------------------------------

_FILLER = (
    re.compile(r"<[^>\n]+>"),
    re.compile(r"is exercised", re.I),
    re.compile(r"the context of", re.I),
    re.compile(r"per-AC result", re.I),
    re.compile(r"observable:", re.I),
)
_OPTIONAL = tuple(n for n in schema.FEATURE_SECTIONS if n not in schema.FEATURE_REQUIRED)
# A run of words this long, in two places, was copied (L-090). Shorter runs are how people name
# the same thing twice.
COPIED_WORDS = 14
WORD = re.compile(r"[^\W_]+(?:[-.,/][^\W_]+)*", re.U)
_CITATION = re.compile(r"\([^()]*\b[A-Z]{2,}-\d{3,}[^()]*\)|\b[A-Z]{2,}-\d{3}(?:-\d+)*\b")


def _clause(text: str, word: str) -> str:
    match = re.search(rf"(?im)^\s*-?\s*\*\*{word}\*\*\s*(.+)$", text)
    if match:
        return match.group(1).strip()
    match = re.search(rf"(?im)^\s*{word}\s+(.+)$", text)
    return match.group(1).strip() if match else ""


def _prefixed(text: str, prefix: str) -> set[str]:
    return {ref.id for ref in ids.find_refs(text) if ref.id.startswith(prefix)}


def _listed(value, prefix: str) -> set[str]:
    values = value if isinstance(value, list) else []
    return {
        str(item).split(":")[-1] for item in values if str(item).split(":")[-1].startswith(prefix)
    }


def line_of(text: str, offset: int) -> int:
    return text[:offset].count("\n") + 1


def plain(line: str) -> str:
    return _CITATION.sub(" ", line.replace("**", "").replace("`", ""))


def filler(text: str, doc, emit) -> None:
    for pattern in _FILLER:
        match = pattern.search(text)
        if match:
            emit(
                "L-074",
                f"template filler {match.group(0)!r}",
                line_of(text, match.start()),
                doc.spec_id,
            )


def then_repeats_given(doc, emit) -> None:
    for acid, ac in doc.ac.items():
        given, then = _clause(ac.text, "Given"), _clause(ac.text, "Then")
        if given and then and (given in then or re.search(r"\bGiven\b", then)):
            emit("L-075", f"{acid}: Then repeats Given", ac.line, acid)


def listed_ids(doc, emit) -> None:
    fm = doc.fm
    for key in schema.DROPPED_FEATURE_KEYS:
        if key in fm:
            emit(
                "L-077",
                f"drop stored {key}; publish derives it or aliases already hold it",
                1,
                doc.spec_id,
            )
    pairs = (
        ("br", "Business rules", "BR-"),
        ("nfr", "Non-functional", "NFR-"),
        ("assets", "UI/UX", "ASSET-"),
    )
    for key, section, prefix in pairs:
        body_ids = _prefixed(doc.text(section) + "\n" + doc.text("Context"), prefix)
        fm_ids = _listed(fm.get(key), prefix)
        if body_ids != fm_ids:
            emit(
                "L-077",
                f"{key}: {sorted(fm_ids) or '[]'} disagrees with {sorted(body_ids) or '[]'}",
                doc.line(section),
                doc.spec_id,
            )
    cited = {item.source for item in cite.find(doc.raw)}
    listed = {str(item).split(":")[-1] for item in (fm.get("sources") or [])}
    if cited != listed:
        emit(
            "L-077",
            f"sources: {sorted(listed) or '[]'} does not match citations {sorted(cited) or '[]'}",
            1,
            doc.spec_id,
        )


def empty_sections(doc, emit) -> None:
    """L-078: a section with nothing to say is left out, never written as None."""
    for name in _OPTIONAL:
        if name in doc.sec and doc.text(name).strip().lower().startswith("none"):
            emit("L-078", f"{name} says None; drop the section", doc.line(name), doc.spec_id)


def _units(body: str, first_line: int) -> list[tuple[str, int, list[str]]]:
    """(section, line, words) of every prose line; pictures, code and links are left out."""
    out = []
    for section in markdown.iter_sections(body, first_line=first_line):
        for number, line in section.lines:
            if line.lstrip().startswith(("#", "![", "- diagram", ">")):
                continue
            words = [w.lower() for w in WORD.findall(plain(line))]
            if len(words) >= COPIED_WORDS:
                out.append((section.name, number, words))
    return out


def repeats(doc, emit) -> None:
    """L-090: the same long wording in two sections of a feature."""
    if not doc.feature_doc or doc.snapshot:
        return
    seen: dict[tuple[str, ...], str] = {}
    for section, number, words in _units(doc.body, doc.parsed.body_line):
        runs = [tuple(words[i : i + COPIED_WORDS]) for i in range(len(words) - COPIED_WORDS + 1)]
        hit = next((seen[r] for r in runs if seen.get(r, section) != section), None)
        if hit:
            emit("L-090", f"repeats {hit}; keep one and name its ID", number)
        for run in runs:
            seen.setdefault(run, section)


# ---- wording ------------------------------------------------------------------------------------


def wording(doc, emit):
    """L-009 and L-015: vague words, unclear pronouns and implementation choices."""
    fm = doc.fm
    requirement_lines = []
    for section in doc.sec.values():
        if section.name in REQUIREMENTS or fm["type"] in {"bo", "br", "fr", "nfr"}:
            requirement_lines.extend((section.name, n, text) for n, text in section.lines)
    if fm["type"] in {"bo", "br", "fr", "nfr"} and not doc.sec:
        requirement_lines = [
            ("Requirement", n, text)
            for n, text in enumerate(doc.body.splitlines(), doc.parsed.body_line)
        ]
    for section, number, text in requirement_lines:
        if text.startswith(("#", ">")):
            continue
        prose = re.sub(
            r'"[^"\n]*"|“[^”\n]*”|(?<!\w)\x27[^\x27\n]*\x27|\x60[^\x60\n]*\x60', "", text
        )
        prose = re.sub(r"\b(?:Must|Should|Could|Won't) have\b", "", prose, flags=re.I)
        scanned = PRECISE_PHRASE.sub("", prose)
        for word in BANNED:
            if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", scanned, re.I):
                emit(
                    "L-009",
                    f"replace vague '{word}' with actor, threshold and condition",
                    number,
                )
        if re.match(
            r"^\s*(?:[-*]\s+)?(?:(?:\*\*)?(?:Given|When|Then)(?:\*\*)?\s+)?(?:it|they|this|that)\s+"
            r"(?:shall|must|will|is|are|can)\b",
            prose,
            re.I,
        ):
            emit("L-009", "name the subject instead of an ambiguous pronoun", number)
        if re.search(r"\bsecure\b", prose, re.I) and not re.search(
            r"\b(tls|encrypt\w*|role|mfa|owasp)\b", prose, re.I
        ):
            emit("L-009", "qualify secure with a control and measurable scope", number)
        if section in {"Goal", "Acceptance criteria", "Business rules"} or fm["type"] in {
            "bo",
            "br",
        }:
            for word in IMPL:
                if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", prose, re.I):
                    emit("L-015", f"move implementation choice '{word}' to design", number)


def measures(doc, emit):
    """L-010 and L-011: an NFR can be measured, a rule can be checked by example."""
    fm = doc.fm
    nfr_text = (
        doc.text("Non-functional") if doc.feature_doc else doc.body if fm["type"] == "nfr" else ""
    )
    nfr_items = [s for s in re.split(r"\n(?=\s*[-*] )", nfr_text) if s.strip()]
    for item in nfr_items:
        metric = re.search(
            r"\b(response|latency|time|uptime|availability|throughput|contrast|wcag|retain|retention|rto|rpo|error|rate|records|requests|percentile|p\d+)\b",
            item,
            re.I,
        )
        threshold = re.search(r"\d", re.sub(r"NFR-[A-Z]{2,5}-\d{3}", "", item))
        condition = re.search(
            r"\b(under|at|during|when|per|over|within|for|measured|verified)\b", item, re.I
        )
        if not (metric and threshold and condition):
            emit(
                "L-010",
                "NFR needs a named metric, numeric threshold and condition",
                doc.line("Non-functional"),
            )
    br_text = (
        doc.text("Business rules") if doc.feature_doc else doc.body if fm["type"] == "br" else ""
    )
    for rule in rules_without_example(br_text, doc.text("Acceptance criteria")):
        emit(
            "L-011",
            f"'{rule}…' has no worked Example: and no criterion names it",
            doc.line("Business rules"),
        )


# ---- tasks --------------------------------------------------------------------------------------


# A task says what must happen in business words; which code changes is the team's call. A
# code file name in a task is a sign the two are mixed up.
CODE_FILE = re.compile(
    r"\b[\w./-]+\.(?:py|ts|tsx|js|jsx|java|kt|go|rs|dart|rb|php|cs|swift|cpp|c|h|vue|svelte"
    r"|css|scss|sql|yaml|yml|json|toml|gradle)\b"
)


def task_layer(tid, block) -> list[str]:
    """A task title opens with one known `[layer]`."""
    layer = markdown.task_layer(block.title)
    if layer is None:
        return [f"{tid}: title needs a layer prefix, one of [{'], ['.join(schema.TASK_LAYERS)}]"]
    if layer not in schema.TASK_LAYERS:
        return [f"{tid}: unknown layer [{layer}]; use one of {', '.join(schema.TASK_LAYERS)}"]
    return []


def task_traces(tid, block, acs, scope) -> tuple[set[str], list[str]]:
    """The criteria a task names, and what is wrong with its `Traces to:` line."""
    refs = ids.find_refs(block.field_line("Traces to"))
    findings = [] if refs else [f"{tid}: Traces to is empty"]
    traced = {ref.id for ref in refs if ref.id.startswith("AC-")}
    for ref in refs:
        if ref.id.startswith("AC-") and (ref.id not in acs or (ref.scope and ref.scope != scope)):
            findings.append(f"{tid}: traces to {ref}, which is not an active criterion")
    return traced, findings


def task_text(tid, block, body) -> list[str]:
    """What one task says: steps, no files or technology, a known status."""
    findings = []
    if not block.field_line("Do"):
        findings.append(f"{tid}: Do is empty; list the steps that complete this piece")
    for line in body.splitlines()[block.line - 1 : block.end]:
        retired = markdown.RETIRED_TASK_FIELDS.match(line)
        if retired:
            findings.append(
                f"{tid}: {retired.group(1)} is no part of a task (files and technology "
                "are the team's call); remove it"
            )
    for name in ("Do", "Done when"):
        hit = CODE_FILE.search(block.field_line(name))
        if hit:
            findings.append(
                f"{tid}: {name} names the code file {hit.group(0)}; say what must happen "
                "and leave files to the team"
            )
    said = block.field_line("Status") or ""
    if said.strip() and markdown.status_word(said) not in markdown.TASK_PROGRESS:
        findings.append(
            f"{tid}: Status {said.split()[0]!r} is not a status, so it reads as not-started; "
            "use one of not-started, in-progress, done, blocked"
        )
    return findings
