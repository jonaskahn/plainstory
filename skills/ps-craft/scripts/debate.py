#!/usr/bin/env python3
"""Independent review before finalizing: a review pack for the owner, a brief for independent
reviewers, and a check of the debate record.

    debate.py pack  --feat FEAT-NNN    what the owner has not reviewed yet (writes review/…pack.md)
    debate.py lenses --feat FEAT-NNN   which extra reviewers this feature calls for, with the
                                       lines that say so (advice; the agent and owner decide)
    debate.py brief --feat FEAT-NNN [--lens NAME ...]
                                       reviewer brief: roles, files to read, output format
    debate.py start --feat FEAT-NNN [--lens NAME ...]
                                       empty debate record bound to the current draft hash
    debate.py rebuttals --feat FEAT-NNN
                                       rebutted blockers and majors still waiting for the
                                       reviewer's one reply, grouped by reviewer

Two roles review every feature at full depth: delivery, quality. At light depth (sign-off
optional) one critic reviews it instead, so no feature skips review. One round: reviewers raise
findings, the author answers, each reviewer replies once to a rebutted blocker or major
(withdrawn or holds), then seal. A lens is one more reviewer this feature needs (critic,
security, privacy, money, compliance, data, experience, operations, performance, integration,
or `domain:<field>`; at most three). A persona (`persona:<role>`, at most two) is a reviewer
who walks the criteria as one of the People named in the agreed idea brief, in their real usage
context. The agent picks lenses and personas from the idea and the feature, never from a fixed
list per project kind.
    debate.py seal  --feat FEAT-NNN    after fixes: bind the record to the current hash
    debate.py check --feat FEAT-NNN    validate the record; finalizable or not, open disputes

An idea brief is reviewed the same way during Discover: give `--idea IDEA-<slug>` in place of
`--feat`, and `--checkpoint gap|intent|synthesis|purpose` (default gap). One `gap` reviewer
reads the brief and its research; critics are `critic:<viewpoint>` reviewers written for this
idea (`critic:sceptical-buyer`, `critic:pre-mortem`), at most three, plus personas from the
brief's People. Files go to review/IDEA-<slug>/IDEA-<slug>.<checkpoint>.*. No pack: disputes
go to the owner before the Purpose card (`discover.py agree`).

Common: --cwd <project> [--scope S]. Files go to features/FEAT-NNN/review/. Nothing here approves:
only `review.py accept` records the owner's finalize, and it requires a passing check.
Exit codes: 0 ok (check: finalizable), 1 check not finalizable, 2 usage or file error.
"""

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_source_shared = _here.parent.parent / "_shared" / "scripts"
_local_shared = _here.parent / "_shared" / "scripts"
_shared = _local_shared if _local_shared.is_dir() else _source_shared
if not (_shared / "kitlib").is_dir():
    sys.exit(f"error: shared library missing at {_shared}/kitlib; reinstall this skill")
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from kitlib import (  # noqa: E402
    frontmatter,
    fsio,
    hashing,
    live,
    markdown,
    paths,
    purpose,
    workspace,
)

# Two lenses every review reads the feature through, from the BA's side of delivery.
ROLES = ("delivery", "quality")
# At light depth (sign-off optional) one critic is the review: lighter, never skipped.
LIGHT_ROLES = ("critic",)
MAX_LENSES = 3
# Personas ask a different question from the viewpoint lenses (does it fit how this person
# really works?), so they have their own cap and do not use up a lens.
MAX_PERSONAS = 2
DOMAIN_LENS = re.compile(r"^domain:[a-z][a-z0-9-]{1,30}$")
# A critic of an idea brief: a viewpoint written for this idea, not taken from a list.
CRITIC_LENS = re.compile(r"^critic:[a-z][a-z0-9-]{1,40}$")
# The reviewer every idea brief gets, and the checkpoints of Discover where one runs.
IDEA_ROLES = ("gap",)
CHECKPOINTS = ("gap", "intent", "synthesis", "purpose")
PERSONA_LENS = re.compile(r"^persona:[a-z][a-z0-9-]{1,40}$")
# Words that open a People line without naming who it is.
_ARTICLES = ("a", "an", "the", "our", "each", "every")
# A lens: what its reviewer asks, and the words that show a feature touches it. The words only
# find evidence in English text; the agent adds a lens they miss and says why.
LENSES: dict[str, tuple[str, tuple[str, ...]]] = {
    "critic": (
        "Find ambiguity, contradictions (in the feature, its sources or the target feature for a "
        "change), hidden assumptions, missing rules or edge cases, scope creep.",
        (),
    ),
    "security": (
        "Act as an attacker and as the person who answers for a breach. Who may do each action, "
        "and what stops everyone else? List missing permission rules, secrets in the wrong "
        "place, and actions with no trace of who did them.",
        (
            "login",
            "log in",
            "sign in",
            "password",
            "token",
            "permission",
            "role",
            "access",
            "admin",
            "secret",
            "encrypt",
            "authenticat",
            "authoriz",
            "session",
            "api key",
        ),
    ),
    "privacy": (
        "Act for the person the data is about. What personal data is collected, who sees it, "
        "how long is it kept, how is it removed? List data with no stated purpose or end.",
        (
            "personal data",
            "email address",
            "phone number",
            "date of birth",
            "consent",
            "gdpr",
            "home address",
            "delete my",
            "anonymi",
            "retention",
            "identity document",
        ),
    ),
    "money": (
        "Act as the person who must explain every amount. Check each calculation, rounding, "
        "currency, tax and limit against a worked example. List amounts that could be charged, "
        "paid or refunded twice, wrongly or not at all.",
        (
            "payment",
            "refund",
            "invoice",
            "price",
            "pricing",
            "tax",
            "currency",
            "balance",
            "fee",
            "discount",
            "charge",
            "payout",
            "billing",
            "wallet",
            "credit",
        ),
    ),
    "compliance": (
        "Act as the auditor. Which rule, contract or policy does this answer to, and where is "
        "the proof kept? List duties the feature states without a source, and steps that leave "
        "no record.",
        (
            "regulat",
            "legal",
            "law",
            "audit",
            "contract",
            "policy",
            "license",
            "licence",
            "terms of",
            "compliance",
            "statutory",
            "obligation",
        ),
    ),
    "data": (
        "Act as the owner of the existing data. What happens to records that already exist, to "
        "duplicates, to a run that stops half way? List changes with no way back.",
        (
            "migrat",
            "import",
            "export",
            "backfill",
            "schema",
            "sync",
            "duplicate",
            "merge",
            "history",
            "archive",
            "restore",
            "existing records",
        ),
    ),
    "experience": (
        "Act as a first-time user on the smallest screen named. For each step: what do I see, "
        "what can go wrong, how do I recover? List missing states, messages and ways back.",
        (
            "screen",
            "button",
            "form",
            "page",
            "mobile",
            "tap",
            "click",
            "navigation",
            "message is shown",
            "empty state",
            "loading",
            "notification",
            "accessib",
        ),
    ),
    "operations": (
        "Act as the person on call. How is this turned on, watched, rolled back and repaired? "
        "List failures nobody would notice and steps only one person knows.",
        (
            "deploy",
            "monitor",
            "alert",
            "backup",
            "rollback",
            "outage",
            "on-call",
            "rate limit",
            "retry",
            "queue",
            "scheduled",
            "cron",
            "downtime",
        ),
    ),
    "performance": (
        "Act as the system under its busiest hour. Is every speed or size claim measurable, "
        "with a load and a method? List limits that are missing or cannot be tested.",
        (
            "p95",
            "latency",
            "concurrent",
            "throughput",
            "per second",
            "response time",
            "timeout",
            "large file",
            "bulk",
            "peak",
        ),
    ),
    "integration": (
        "Act as the other system. What exactly is sent and received, what if it is slow, down "
        "or answers twice? List contracts the feature assumes and does not state.",
        (
            "api",
            "webhook",
            "third-party",
            "third party",
            "external system",
            "partner",
            "provider",
            "gateway",
            "callback",
            "integration",
        ),
    ),
}
SEVERITY = ("blocker", "major", "minor")
RESPONSE = ("accepted", "rebutted", "open")
EVIDENCE = re.compile(
    r"(AC-\d{3}-\d+|BR-\d{3}|N?FR-[A-Z]{2,5}-\d{3}|SRC-\d{4}:L\d+|CODE:\S+|Q-\d{3}|L\d+|§)"
)

ROLE_BRIEF = {
    "delivery": "Read it as the team that must deliver it from this text alone. List every point "
    "where they would have to guess: undefined data, states, errors, limits, integrations, what "
    "the existing system does today.",
    "quality": "Check each AC for edge cases. Could anyone say from the text alone what passes and "
    "what fails? List vague criteria, missing negative cases, unmeasurable NFRs, absent examples.",
    "gap": "Find what the idea brief misses: what similar products all have (table stakes) that "
    "it lacks, people it does not cover (who pays, who operates the other side), what happens on "
    "a bad day, and claims its research does not support. Then a pre-mortem: it is a year later "
    "and the idea failed; list the likeliest reasons the brief does not answer.",
}
# What a reviewer of an idea brief looks at, by Discover checkpoint.
CHECKPOINT_FOCUS = {
    "gap": "The whole brief and its research, before the owner agrees the Purpose card.",
    "intent": "The Intent section: do the job stories and the outcome say one clear thing a "
    "team could build toward, and do they fit the People, Today and Problem sections?",
    "synthesis": "The Research section and the research file: does every claim rest on a cited "
    "source, and does the brief draw only what the evidence supports?",
    "purpose": "The Purpose card: would you agree it as written, knowing everything above it?",
}
# How a reviewer whose rebuttal came back answers it, once. The author's evidence either
# settles the finding (withdrawn) or it does not (holds); the owner reads both sides.
REPLY_RULE = (
    "After the author answers, you get back each blocker or major they rebutted. Reply once in "
    "the Reply column: `withdrawn — <why the evidence settles it>` or `holds — <why it does "
    "not, with evidence>`. No new findings, no second reply; the owner decides what holds."
)


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True, check=False
    )
    return done.stdout if done.returncode == 0 else ""


def is_idea(target: str) -> bool:
    return target.startswith("IDEA-")


def _paths(base: Path, feat: str, checkpoint: str = "gap") -> dict[str, Path]:
    if is_idea(feat):
        folder = paths.review_dir(base, feat)
        return {
            "feature": purpose.brief_path(base, feat),
            "pack": folder / f"{feat}.{checkpoint}.pack.md",
            "brief": folder / f"{feat}.{checkpoint}.brief.md",
            "debate": folder / f"{feat}.{checkpoint}.debate.md",
        }
    return {
        "feature": paths.feature_doc(base, feat),
        "pack": paths.review_dir(base, feat) / f"{feat}.pack.md",
        "brief": paths.review_dir(base, feat) / f"{feat}.brief.md",
        "debate": paths.review_dir(base, feat) / f"{feat}.debate.md",
    }


def _questions(base: Path, feat: str) -> list[str]:
    out = []
    for path in paths.record_files(base, "Q"):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        affects = " ".join(str(x) for x in (fm.get("affects") or []))
        if re.search(rf"\b{feat}\b", affects) and fm.get("status") not in ("answered", "withdrawn"):
            default = f"; default applied: {fm.get('default')}" if fm.get("default") else ""
            out.append(f"{fm.get('id')} [{fm.get('status')}] {fm.get('title')}{default}")
    return out


def _analyses(base: Path, feat: str, fm: dict) -> list[str]:
    """Analysis files for this feature: by target, or cited by path in it or its target."""
    target = str(fm.get("changes") or "").split(":")[-1]
    texts = [_paths(base, f)["feature"] for f in (feat, target) if f]
    cited = " ".join(t.read_text(encoding="utf-8") for t in texts if t.is_file())
    out = []
    for a in sorted((base / paths.ANALYSIS / "as-is").glob("*.analysis.md")):
        rel = a.relative_to(base).as_posix()
        afm = frontmatter.parse(a.read_text(encoding="utf-8")).fm or {}
        if rel in cited or str(afm.get("target", "")).split(":")[-1] in (feat, target):
            out.append(rel)
    return out


def pack(base: Path, feat: str) -> Path:
    p = _paths(base, feat)
    feature_doc = p["feature"].read_text(encoding="utf-8")
    fm = frontmatter.parse(feature_doc).fm or {}
    digest = hashing.draft_hash(feature_doc)
    goal = markdown.sections(frontmatter.parse(feature_doc).body).get("Goal")
    promise = str(fm.get("summary") or "").strip() or (goal.text.strip() if goal else "")
    rel = p["feature"].relative_to(workspace.find_root(base) or base)
    last = _git(base, "log", "-1", "--format=%h", "--grep=^ps-craft", "--", str(p["feature"]))
    last = last.strip()
    lines = [
        f"# Review pack — {feat}: {fm.get('title') or fm.get('jira_summary', '')}",
        "",
        f"Draft hash: {hashing.short(digest)} · kind: {fm.get('kind', 'feature')}"
        + (f" · changes {fm['changes']}" if fm.get("changes") else ""),
        "",
        "## What it promises",
        promise or "No summary or Goal yet — read the feature.",
        "",
        "## Not yet reviewed by you",
    ]
    if last:
        diff = _git(base, "diff", "--unified=1", last, "--", str(p["feature"]))
        changed = [
            ln for ln in diff.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---"))
        ]
        lines.append(f"Changes since your last review (commit {last}): {len(changed)} lines.")
        lines += ["```diff", *changed[:80], "```"]
        if len(changed) > 80:
            lines.append(f"… {len(changed) - 80} more: git diff {last} -- {rel}")
    else:
        lines.append("First review: the whole feature is new to you.")
    qs = _questions(base, feat)
    lines += ["", "## Assumptions and open questions", *(f"- {q}" for q in qs or ["None"])]
    if fm.get("changes") or fm.get("origin") == "as-is":
        lines += ["", "## Existing behaviour", "Read the analysis gap table before finalizing:"]
        lines += [f"- {a}" for a in _analyses(base, feat, fm)] or ["- None found"]
    result = check(base, feat) if p["debate"].is_file() else None
    lines += ["", "## Independent review"]
    if result is None:
        lines.append("Not run yet.")
    else:
        c = result["counts"]
        lines.append(
            f"Findings: {c['total']} · fixed {c['accepted']} · rebutted {c['rebutted']} · "
            f"open {c['open']} · independence: {result['independence']}"
            + (f" · reviewers: {', '.join(result['core'])}" if result.get("core") else "")
            + (f" · lenses: {', '.join(result['lenses'])}" if result.get("lenses") else "")
        )
        for d in result["disputes"]:
            lines.append(f"- {d}")
    fsio.atomic_write(p["pack"], "\n".join(lines) + "\n")
    return p["pack"]


def review_core(root: Path, scope: str) -> tuple[str, ...]:
    """The reviewers every feature of this project gets: one critic at light depth with
    optional sign-off, the delivery and quality roles otherwise."""
    gov = workspace.governance(root, scope)
    light = gov.get("depth") == "light" and gov.get("signoff") == "optional"
    return LIGHT_ROLES if light else ROLES


def is_persona(name: str) -> bool:
    return name.startswith("persona:")


def check_lenses(names: list[str] | None, core: tuple[str, ...] = ROLES) -> list[str]:
    """Lens names as given, validated, without repeats and without a core reviewer again.

    `critic:<viewpoint>` is for an idea brief only (its core is the gap reviewer)."""
    found: list[str] = []
    critics = tuple(core) == IDEA_ROLES
    for raw in names or []:
        name = raw.strip().lower()
        known = name in LENSES or DOMAIN_LENS.match(name) or PERSONA_LENS.match(name)
        if not known and not (critics and CRITIC_LENS.match(name)):
            raise ValueError(
                f"unknown lens '{raw}': choose from {', '.join(LENSES)}, or write "
                "domain:<field> or persona:<role from the idea brief's People>"
                + (", or critic:<viewpoint> for this idea" if critics else "")
            )
        if name not in found and name not in core:
            found.append(name)
    personas = [n for n in found if is_persona(n)]
    if len(found) - len(personas) > MAX_LENSES:
        raise ValueError(f"at most {MAX_LENSES} lenses; keep the ones this feature needs most")
    if len(personas) > MAX_PERSONAS:
        raise ValueError(
            f"at most {MAX_PERSONAS} personas; keep the people whose day the feature changes most"
        )
    return found


def lens_brief(name: str, person: str = "") -> str:
    if name in LENSES:
        return LENSES[name][0]
    if is_persona(name):
        role = name.split(":", 1)[1].replace("-", " ")
        said = f' The idea brief says: "{person}".' if person else ""
        return (
            f"Act as the {role} from the idea brief's People.{said} Use its People and Today "
            "sections for how they really work: the device and place, how often, under what "
            "pressure, what they do today instead. Walk every AC as that person, start to end. "
            "List steps they could not do, would skip or work around, words they would not "
            "understand, and cases from their day the criteria leave out."
        )
    if name == "critic:pre-mortem":
        return (
            "It is a year later and this idea failed. Write the likeliest reasons, each tied to "
            "a line of the brief that does not answer it or to a source that contradicts it."
        )
    if name.startswith("critic:"):
        view = name.split(":", 1)[1].replace("-", " ")
        return (
            f"Act as a {view}. Challenge the idea brief from that viewpoint: what would you "
            "not believe, not pay for, not use, or not allow? List each point with the line "
            "or source it rests on."
        )
    field = name.split(":", 1)[1].replace("-", " ")
    return (
        f"Act as an expert in {field}. Judge the feature against how that field really works: "
        "list rules, terms, cases and limits it gets wrong or leaves out."
    )


def _owner_fm(target: str, fm: dict) -> dict:
    """Front matter that names the idea brief: an idea brief names itself."""
    return {**fm, "idea": target} if is_idea(target) else fm


def _idea_file(base: Path, fm: dict) -> Path | None:
    idea = str(fm.get("idea") or "").split(":")[-1]
    path = base / "analysis" / "ideas" / f"{idea}.md"
    return path if idea and path.is_file() else None


def _persona_slug(text: str) -> str | None:
    """A short role name from a People line ("Ward nurse — on a shared tablet" → ward-nurse)."""
    label = re.split(r":| — | – | - |\(|,|;|\.(?:\s|$)", text, maxsplit=1)[0]
    words = re.findall(r"[a-z0-9]+", label.lower())
    while words and words[0] in _ARTICLES:
        words = words[1:]
    return "-".join(words) if 1 <= len(words) <= 4 else None


def people(base: Path, fm: dict) -> list[dict]:
    """The People of the idea brief this feature was shaped from, one entry per line that
    names someone, each with a suggested persona name when its label is short enough."""
    idea = _idea_file(base, fm)
    if idea is None:
        return []
    parsed = frontmatter.parse(idea.read_text(encoding="utf-8"))
    sec = markdown.sections(parsed.body, 2, parsed.body_line).get("People")
    rel = idea.relative_to(base).as_posix()
    out = []
    for number, line in sec.lines if sec else []:
        text = line.strip()
        if not text or text.startswith(("#", "<", "|---", "| ---", "<!--")):
            continue
        if text.startswith("|"):
            cells = [c.strip() for c in text.strip("|").split("|")]
            if not cells or cells[0].lower() in ("who", "person", "people", "role"):
                continue
            text = " — ".join(c for c in cells if c)
        text = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", text).replace("**", "").replace("`", "")
        if not text or text.startswith("<"):
            # An empty bullet or a template placeholder names nobody yet.
            continue
        slug = _persona_slug(text)
        out.append(
            {
                "persona": f"persona:{slug}" if slug else None,
                "line": f"{rel}:{number}",
                "text": text[:160],
            }
        )
    return out


def _person_for(found: list[dict], name: str) -> dict | None:
    """The People line a persona stands for: every word of its role starts a word there."""
    words = name.split(":", 1)[1].split("-")
    for entry in found:
        if entry["persona"] == name:
            return entry
    for entry in found:
        low = entry["text"].lower()
        if all(re.search(rf"(?<![a-z0-9]){re.escape(w)}", low) for w in words):
            return entry
    return None


def personas_for(base: Path, fm: dict, chosen: list[str]) -> dict[str, dict]:
    """Each chosen persona with its People line; refuse one the idea brief does not name."""
    wanted = [n for n in chosen if is_persona(n)]
    if not wanted:
        return {}
    found = people(base, fm)
    if not found:
        raise ValueError(
            "a persona comes from the People of the agreed idea brief, and this feature has "
            "none to read (no `idea:` in its front matter, or the brief has no People)"
        )
    out = {}
    for name in wanted:
        entry = _person_for(found, name)
        if entry is None:
            listed = ", ".join(e["persona"] for e in found if e["persona"]) or "see People"
            raise ValueError(
                f"{name} is not in the idea brief's People; name someone it lists ({listed})"
            )
        out[name] = entry
    return out


def lenses(base: Path, feat: str, core: tuple[str, ...] = ROLES) -> dict:
    """The lenses this feature's own text calls for, each with the lines that say so.

    Read from the feature and the idea brief it was shaped from: our analysis, not an imported
    source. The result is advice. A lens the words miss (another language, a special field) is
    added by the agent; one the owner does not want is dropped.
    """
    feature_doc = _paths(base, feat)["feature"]
    parsed = frontmatter.parse(feature_doc.read_text(encoding="utf-8"))
    owner = _owner_fm(feat, parsed.fm or {})
    files = [feature_doc]
    idea = _idea_file(base, owner)
    if idea and idea != feature_doc:
        files.append(idea)
    hits: dict[str, list[str]] = {}
    for path in files:
        body = frontmatter.parse(path.read_text(encoding="utf-8"))
        rel = path.relative_to(base).as_posix()
        for number, line in enumerate(body.body.splitlines(), body.body_line):
            low = line.lower()
            if not low.strip() or low.lstrip().startswith(("#", "|---", "<!--")):
                continue
            for name, (_, words) in LENSES.items():
                if any(re.search(rf"(?<![a-z]){re.escape(w)}", low) for w in words):
                    hits.setdefault(name, []).append(f"{rel}:{number}: {line.strip()[:110]}")
    ranked = sorted(hits, key=lambda n: (-len(hits[n]), list(LENSES).index(n)))
    suggested = [
        {"lens": name, "lines": len(hits[name]), "evidence": hits[name][:3]}
        for name in ranked[:MAX_LENSES]
    ]
    found_people = people(base, owner)
    return {
        ("idea" if is_idea(feat) else "feature"): feat,
        "core": list(core),
        "suggested": suggested,
        "also_seen": [{"lens": n, "lines": len(hits[n])} for n in ranked[MAX_LENSES:]],
        "people": found_people,
        "available": [*LENSES, "domain:<field>", "persona:<role>"],
        "max": MAX_LENSES,
        "max_personas": MAX_PERSONAS,
        "note": (
            "Advice from the feature's own words. Add a lens the idea needs and the words "
            "missed (another language, a special field: domain:<field>), drop one that does "
            "not matter here, and say why. No evidence and no need means no lens. A persona "
            "walks the criteria as one of the People above: pick the one or two whose day "
            "this feature changes most."
            + (
                " At light depth the critic is the review: add a lens or persona only when "
                "the feature plainly needs it."
                if tuple(core) == LIGHT_ROLES
                else ""
            )
        ),
    }


def _idea_files(base: Path, idea: str) -> list[str]:
    """The brief, its research and press release if any, and every source either cites."""
    brief_file = purpose.brief_path(base, idea)
    found = [
        brief_file,
        base / paths.ANALYSIS / "research" / f"{idea}.md",
        brief_file.with_name(f"{idea}.prfaq.md"),
    ]
    found = [f for f in found if f.is_file()]
    text = " ".join(f.read_text(encoding="utf-8") for f in found)
    files = [f.relative_to(base).as_posix() for f in found]
    for s in sorted(set(re.findall(r"SRC-\d{4}", text))):
        files += [x.relative_to(base).as_posix() for x in (base / paths.SOURCES).glob(f"{s}--*.md")]
    return files


def idea_brief(
    base: Path, idea: str, checkpoint: str = "gap", chosen: list[str] | None = None
) -> Path:
    """The reviewer brief for an idea brief at one Discover checkpoint."""
    chosen = check_lenses(chosen, IDEA_ROLES)
    p = _paths(base, idea, checkpoint)
    who = personas_for(base, {"idea": idea}, chosen)
    picked = [n for n in chosen if not is_persona(n)]
    lines = [
        f"# Reviewer brief — {idea}, {checkpoint} checkpoint",
        "",
        "You did not write this idea brief. You have no chat history. Judge only the files below.",
        "Report problems only, each with evidence (a quoted line, L<number> of the brief, a SRC",
        "cite or a Q-NNN). No praise, no style nits, at most 8 findings, most severe first.",
        "",
        "## Look at",
        CHECKPOINT_FOCUS[checkpoint],
        "",
        "## Read only",
        *(f"- {f}" for f in _idea_files(base, idea)),
        "",
        "## Reviewer",
        f"- gap: {ROLE_BRIEF['gap']}",
        *(
            ["", "## Critics for this idea (one more reviewer each)"]
            + [f"- {name}: {lens_brief(name)}" for name in picked]
            if picked
            else []
        ),
        *(
            ["", "## Personas from the brief's People (one more reviewer each)"]
            + [
                f"- {name}: {lens_brief(name, entry['text'])} ({entry['line']})"
                for name, entry in who.items()
            ]
            if who
            else []
        ),
        "",
        "## Severity",
        "- blocker: the purpose, the people or the direction would be wrong.",
        "- major: a section is likely wrong, or a real gap the owner should decide on.",
        "- minor: clarity; safe to agree as is.",
        "",
        "## Output: rows for the Findings table",
        "| # | Role | Severity | Finding | Evidence | Response | Resolution | Reply |",
        "Leave Response, Resolution and Reply empty; the author fills the first two.",
        "",
        "## Reply to a rebuttal (once)",
        REPLY_RULE,
    ]
    fsio.atomic_write(p["brief"], "\n".join(lines) + "\n")
    return p["brief"]


def brief(
    base: Path, feat: str, chosen: list[str] | None = None, core: tuple[str, ...] = ROLES
) -> Path:
    chosen = check_lenses(chosen, core)
    p = _paths(base, feat)
    feature_doc = p["feature"].read_text(encoding="utf-8")
    fm = frontmatter.parse(feature_doc).fm or {}
    who = personas_for(base, fm, chosen)
    srcs = sorted(set(re.findall(r"SRC-\d{4}", feature_doc)))
    files = [p["feature"].relative_to(base).as_posix()]
    for s in srcs:
        files += [x.relative_to(base).as_posix() for x in (base / paths.SOURCES).glob(f"{s}--*.md")]
    if fm.get("changes"):
        t = str(fm["changes"]).split(":")[-1]
        files.append(paths.feature_doc(base, t).relative_to(base).as_posix())
    files += _analyses(base, feat, fm)
    idea = _idea_file(base, fm)
    if who and idea is not None:
        # A persona needs the brief's People and Today to know how its person really works.
        files.append(idea.relative_to(base).as_posix())
    roles = [f"- {r}: {ROLE_BRIEF[r] if r in ROLE_BRIEF else lens_brief(r)}" for r in core]
    picked = [n for n in chosen if not is_persona(n)]
    lines = [
        f"# Reviewer brief — {feat}",
        "",
        "You did not write this feature. You have no chat history. Judge only the files below.",
        "Report problems only, each with evidence (an AC/BR/NFR ID, a SRC or CODE cite, or a",
        "quoted line). No praise, no style nits, at most 8 findings, most severe first.",
        "",
        "## Read only",
        *(f"- {f}" for f in files),
        "",
        "## Roles (one reviewer per role)" if len(core) > 1 else "## Reviewer",
        *roles,
        *(
            ["", "## Lenses for this feature (one more reviewer each)"]
            + [f"- {name}: {lens_brief(name)}" for name in picked]
            if picked
            else []
        ),
        *(
            ["", "## Personas from the idea brief (one more reviewer each)"]
            + [
                f"- {name}: {lens_brief(name, entry['text'])} ({entry['line']})"
                for name, entry in who.items()
            ]
            if who
            else []
        ),
        "",
        "## Severity",
        "- blocker: building or testing would go wrong or stall.",
        "- major: likely rework or a wrong behaviour in an edge case.",
        "- minor: clarity; safe to ship as is.",
        "",
        "## Output: rows for the Findings table",
        "| # | Role | Severity | Finding | Evidence | Response | Resolution | Reply |",
        "Leave Response, Resolution and Reply empty; the author fills the first two.",
        "",
        "## Reply to a rebuttal (once)",
        REPLY_RULE,
    ]
    fsio.atomic_write(p["brief"], "\n".join(lines) + "\n")
    return p["brief"]


def start(
    base: Path,
    feat: str,
    independence: str,
    chosen: list[str] | None = None,
    core: tuple[str, ...] = ROLES,
    checkpoint: str = "gap",
) -> Path:
    chosen = check_lenses(chosen, core)
    p = _paths(base, feat, checkpoint)
    fm = frontmatter.parse(p["feature"].read_text(encoding="utf-8")).fm or {}
    personas_for(base, _owner_fm(feat, fm), chosen)
    digest = hashing.draft_hash(p["feature"].read_text(encoding="utf-8"))
    if p["debate"].is_file():
        old = p["debate"].read_text(encoding="utf-8")
        ofm = frontmatter.parse(old).fm or {}
        if digest in (ofm.get("reviewed_hash"), ofm.get("final_hash")):
            raise ValueError(f"{p['debate'].relative_to(base)} already covers this draft; edit it")
        # The draft changed (a merge or a send-back): keep earlier rounds, open a new one.
        body = frontmatter.parse(old).body
        prior = ofm.get("final_hash") or ofm.get("reviewed_hash")
        earlier = body.replace(
            "## Findings",
            f"## Earlier findings ({hashing.short(str(prior))})",
            1,
        )
        earlier = earlier.replace("## Verdict", "## Earlier verdict", 1)
    else:
        earlier = ""
    subject = f"idea: {feat}\ncheckpoint: {checkpoint}" if is_idea(feat) else f"feature: {feat}"
    text = (
        "---\n"
        f'kind: debate\n{subject}\nreviewed_hash: {digest}\nfinal_hash: ""\n'
        f"independence: {independence}\nrounds: 0\ndate: {datetime.date.today().isoformat()}\n"
        f"core: [{', '.join(core)}]\n"
        f"lenses: [{', '.join(chosen)}]\n"
        "---\n\n## Findings\n\n"
        "| # | Role | Severity | Finding | Evidence | Response | Resolution | Reply |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n\n"
        "## Verdict\n\nPending\n"
    )
    if earlier:
        text += "\n" + earlier.strip() + "\n"
    fsio.atomic_write(p["debate"], text)
    return p["debate"]


def _rows(body: str) -> list[dict[str, str]]:
    sec = markdown.sections(body).get("Findings")
    rows, header = [], None
    for _, line in sec.lines if sec else []:
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set(s.replace("|", "").strip()) <= {"-", ":", " "}:
            continue
        row = dict(zip(header, cells, strict=False))
        # A short row leaves its last cells empty, never absent: an empty Reply is still unread.
        for name in header:
            row.setdefault(name, "")
        rows.append(row)
    return rows


def _needs_reply(r: dict[str, str]) -> bool:
    """A rebutted blocker or major the reviewer has not answered yet.

    Records started before the Reply column existed have no `reply` key; the owner judges
    their rebuttals directly, as before.
    """
    return (
        "reply" in r
        and r.get("response", "").lower() == "rebutted"
        and r.get("severity", "").lower() != "minor"
        and "withdrawn" not in r.get("resolution", "").lower()
        and not r.get("reply", "").strip()
    )


def _reply_kind(reply: str) -> str:
    low = reply.strip().lower()
    for kind in ("withdrawn", "holds"):
        if low.startswith(kind):
            return kind
    return ""


def rebuttals(base: Path, feat: str, checkpoint: str = "gap") -> dict[str, list[dict[str, str]]]:
    """Each reviewer's rebutted blockers and majors still waiting for its one reply."""
    p = _paths(base, feat, checkpoint)
    if not p["debate"].is_file():
        raise ValueError("no debate record; run `debate.py start` first")
    out: dict[str, list[dict[str, str]]] = {}
    for r in _rows(frontmatter.parse(p["debate"].read_text(encoding="utf-8")).body):
        if _needs_reply(r):
            out.setdefault(r.get("role", "").lower(), []).append(
                {k: r.get(k, "") for k in ("#", "severity", "finding", "evidence", "resolution")}
            )
    return out


def check(base: Path, feat: str, checkpoint: str = "gap") -> dict:
    p = _paths(base, feat, checkpoint)
    if not p["debate"].is_file():
        return {"finalizable": False, "findings": ["no debate record; run the independent review"]}
    parsed = frontmatter.parse(p["debate"].read_text(encoding="utf-8"))
    fm = parsed.fm or {}
    now = hashing.draft_hash(p["feature"].read_text(encoding="utf-8"))
    rows = _rows(parsed.body)
    problems, disputes, notes = [], [], []
    # A finding may come from a core role or from a lens this record was started with. Records
    # from before light depth had a critic name no core: they were delivery and quality.
    core = tuple(str(x).lower() for x in (fm.get("core") or ROLES))
    extra = [str(x).lower() for x in (fm.get("lenses") or [])]
    allowed = (*core, *extra)
    counts = {"total": len(rows), "accepted": 0, "rebutted": 0, "open": 0, "blocker_open": 0}
    for r in rows:
        rid = r.get("#", "?")
        role, sev = r.get("role", "").lower(), r.get("severity", "").lower()
        resp, res = r.get("response", "").lower(), r.get("resolution", "")
        if role not in allowed or sev not in SEVERITY:
            problems.append(
                f"{rid}: role must be {'/'.join(allowed)}, severity {'/'.join(SEVERITY)}"
            )
        if not EVIDENCE.search(r.get("evidence", "")):
            problems.append(
                f"{rid}: finding has no evidence (ID, cite or line); drop it or add one"
            )
        if resp not in RESPONSE:
            problems.append(f"{rid}: author response missing (accepted, rebutted or open)")
            continue
        counts[resp] += 1
        if resp == "accepted" and not res:
            problems.append(f"{rid}: accepted needs the fix in Resolution")
        if resp == "rebutted":
            reply = r.get("reply", "").strip()
            kind = _reply_kind(reply)
            if not EVIDENCE.search(res):
                problems.append(f"{rid}: a rebuttal needs evidence in Resolution")
            elif sev == "minor" or "withdrawn" in res.lower() or kind == "withdrawn":
                pass
            elif _needs_reply(r):
                problems.append(
                    f"{rid}: the {role} reviewer has not answered the rebuttal; reply once with "
                    "withdrawn or holds (debate.py rebuttals)"
                )
            elif "reply" in r and not kind:
                problems.append(f"{rid}: Reply must start with withdrawn or holds")
            elif kind == "holds" and not EVIDENCE.search(reply):
                problems.append(f"{rid}: a reply that holds needs evidence")
            else:
                # One reply, no more rounds: the owner reads both sides and decides.
                sides = f" — author: {res[:90]}" + (f" — reviewer: {reply[:90]}" if reply else "")
                disputes.append(
                    f"{rid} ({sev}, {role}): {r.get('finding', '')[:100]}{sides} — owner decides"
                )
        if resp == "open":
            if not re.search(r"Q-\d{3}|owner", res, re.I):
                problems.append(f"{rid}: open needs a Q-NNN or 'owner' in Resolution")
            disputes.append(f"{rid} ({sev}, {role}): {r.get('finding', '')[:100]} — {res}")
            if sev == "blocker":
                counts["blocker_open"] += 1
    if not rows and str(fm.get("rounds", "0")) == "0":
        problems.append("no findings and no round recorded; run the reviewers")
    final = str(fm.get("final_hash") or "")
    # An idea brief keeps growing through Discover: a later edit is a note, not a failure.
    drift = notes if is_idea(feat) else problems
    if counts["accepted"] and final != now:
        problems.append("fixes were accepted: run `debate.py seal` after editing the draft")
    elif final and final != now:
        drift.append("the draft changed after sealing; review the change again")
    elif not counts["accepted"] and fm.get("reviewed_hash") != now and final != now:
        drift.append("the draft changed after review; review the change again")
    subject = {"idea": feat, "checkpoint": checkpoint} if is_idea(feat) else {"feature": feat}
    return {
        **subject,
        "independence": fm.get("independence", "unknown"),
        "core": list(core),
        "lenses": extra,
        "counts": counts,
        "disputes": disputes,
        "findings": problems,
        **({"notes": notes} if is_idea(feat) else {}),
        "finalizable": not problems and counts["blocker_open"] == 0,
    }


def seal(base: Path, feat: str, checkpoint: str = "gap") -> str:
    p = _paths(base, feat, checkpoint)
    text = p["debate"].read_text(encoding="utf-8")
    now = hashing.draft_hash(p["feature"].read_text(encoding="utf-8"))
    text = re.sub(r"^final_hash:.*$", f"final_hash: {now}", text, count=1, flags=re.M)
    m = re.search(r"^rounds:\s*(\d+)", text, re.M)
    rounds = int(m.group(1)) + 1 if m else 1
    text = re.sub(r"^rounds:.*$", f"rounds: {rounds}", text, count=1, flags=re.M)
    fsio.atomic_write(p["debate"], text)
    return now


def _idea_main(args, base: Path) -> int:
    """The same commands for an idea brief at one Discover checkpoint; no pack."""
    idea = args.idea.split(":")[-1]
    if not is_idea(idea):
        raise ValueError(f"{args.idea} is not an idea brief ID (IDEA-<slug>)")
    if not purpose.brief_path(base, idea).is_file():
        raise ValueError(f"{idea} has no brief in analysis/ideas/")
    point = args.checkpoint or "gap"
    if args.command == "pack":
        raise ValueError(
            "an idea brief has no review pack: show the disputes from `check` to the owner "
            "before the Purpose card"
        )
    if args.command == "check":
        result = check(base, idea, point)
        print(json.dumps(result, indent=2))
        return 0 if result["finalizable"] else 1
    if args.command == "lenses":
        print(json.dumps(lenses(base, idea, IDEA_ROLES), indent=2))
        return 0
    if args.command == "rebuttals":
        print(json.dumps(rebuttals(base, idea, point), indent=2))
        return 0
    out = {
        "brief": lambda: idea_brief(base, idea, point, args.lens),
        "start": lambda: start(base, idea, args.independence, args.lens, IDEA_ROLES, point),
        "seal": lambda: seal(base, idea, point),
    }[args.command]()
    print(out.relative_to(base).as_posix() if isinstance(out, Path) else out)
    return 0


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "command", choices=["pack", "lenses", "brief", "start", "rebuttals", "seal", "check"]
    )
    parser.add_argument(
        "--lens",
        action="append",
        default=[],
        help=(
            "an extra reviewer (brief, start): a lens, domain:<field>, critic:<viewpoint> "
            "(idea brief only) or "
            "persona:<role from the idea brief's People>; repeat for more"
        ),
    )
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--feat")
    target.add_argument("--idea", help="an idea brief reviewed during Discover (IDEA-<slug>)")
    parser.add_argument(
        "--checkpoint",
        choices=CHECKPOINTS,
        help="with --idea: the Discover checkpoint this review is for (default gap)",
    )
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    parser.add_argument("--independence", choices=["subagent", "same-session"], default="subagent")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, args.scope, args.feat or args.idea, cwd)
        base = workspace.scope_dir(root, scope)
        if args.idea:
            return _idea_main(args, base)
        if args.checkpoint:
            raise ValueError("--checkpoint is for an idea brief (--idea)")
        feat = args.feat.split(":")[-1]
        if not _paths(base, feat)["feature"].is_file():
            raise ValueError(f"no feature for {feat}")
        if args.command == "check":
            result = check(base, feat)
            print(json.dumps(result, indent=2))
            return 0 if result["finalizable"] else 1
        core = review_core(root, scope)
        if args.command == "lenses":
            print(json.dumps(lenses(base, feat, core), indent=2))
            return 0
        if args.command == "rebuttals":
            print(json.dumps(rebuttals(base, feat), indent=2))
            return 0
        out = {
            "pack": lambda: pack(base, feat),
            "brief": lambda: brief(base, feat, args.lens, core),
            "start": lambda: start(base, feat, args.independence, args.lens, core),
            "seal": lambda: seal(base, feat),
        }[args.command]()
        print(out.relative_to(base).as_posix() if isinstance(out, Path) else out)
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
