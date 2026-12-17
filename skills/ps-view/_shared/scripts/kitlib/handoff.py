"""Decide what happens after a station finishes: continue on, confirm, or stop for the user.

The decision is computed from saved files (the lifecycle board), never from chat memory, so it
gives the same answer whichever skill asks and whichever state the work is in. It never writes a
spec file, never approves and never publishes: it only names the next local skill and the
lifecycle actions the agent may take on its own, or the reason the run has to stop.

Modes in the answer:

- ``continue``: under ``flow: auto`` load ``next_skill`` now, in the same turn, and run it for
  ``items``. ``transitions`` lists local, non-approving lifecycle actions to apply first
  (only ``submit-review``); the agent previews and confirms each token itself.
- ``confirm``: under ``flow: guided`` ask one "Continue to <next_skill>? (Y/n)" first.
- ``stop``: a human decision, a missing input or a blocker; ``reason`` and ``waiting`` say which.
- ``done``: the BA line is finished; the accepted Markdown feature and its confirmed tasks are
  the delivery. The team builds from them, and the tracker status sync (ps-ship) moves the
  task statuses.
"""

from __future__ import annotations

from pathlib import Path

from kitlib import blockers, frontmatter, paths, schema, workspace

STATION_ORDER = ("shape", "spec", "review", "tasks", "deliver", "publish")
# Which skill owns each station. The BA skill holds shape, spec, review and tasks; `deliver` is
# the accepted feature with confirmed tasks, built by the team outside the kit, so no skill
# runs there; publishing is optional and never runs on its own.
BA_STATIONS = ("shape", "spec", "review", "tasks")
STATION_SKILL = {
    "shape": "ps-craft",
    "spec": "ps-craft",
    "review": "ps-craft",
    "tasks": "ps-craft",
    "publish": "ps-ship",
}
# Skills whose run can end at a human decision (split acceptance, feature acceptance) go last, so
# every piece of work that needs no answer is finished before the run asks anything.
GATED = {"ps-craft"}
GATED_ORDER = ("ps-craft",)
BATCHABLE = {"spec": "ps-craft", "review": "ps-craft", "tasks": "ps-craft"}


def annotate(root: Path, scope: str, rows: list[dict]) -> list[dict]:
    """Add the open business questions of each feature row (read from records, not the graph)."""
    base = workspace.scope_dir(root, scope)
    for row in rows:
        if row.get("kind", "feat") == "feat" and ":FEAT-" in row.get("id", ""):
            feat = row["id"].split(":")[-1]
            found = blockers.open_questions(base, scope, feat, stage="spec")
            row["questions"] = [f"{qid} {title}".strip() for qid, title in found]
            feature_doc = paths.feature_doc(base, feat)
            if feature_doc.is_file():
                fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
                row["origin"], row["feature_kind"] = fm.get("origin"), fm.get("kind")
    return rows


def _row_next(row: dict, done: str | None, signoff: str) -> dict:
    """What one board row needs next: a skill to run, or a reason to wait."""
    rid, station, cond = row["id"], row.get("station", "spec"), row.get("condition", "unknown")
    blockers = list(row.get("blockers") or [])
    if cond == "unknown":
        return {"item": rid, "wait": "blocked", "why": "; ".join(blockers) or "unknown state"}
    if station == "shape":
        if done == STATION_SKILL["shape"]:
            return {"item": rid, "wait": "decision", "why": "owner accepts the reopened slice"}
        return {"item": rid, "skill": STATION_SKILL["shape"]}
    if station == "spec":
        if cond == "not-started":
            # A draft with no feature yet is work, not a failure: only a run that just wrote
            # features and left none is a stop.
            if done == STATION_SKILL["spec"] and row.get("feature_written"):
                return {
                    "item": rid,
                    "wait": "blocked",
                    "why": "the feature step finished without a feature",
                }
            return {"item": rid, "skill": STATION_SKILL["spec"]}
        if row.get("questions"):
            return {
                "item": rid,
                "wait": "input",
                "why": "answer open question " + "; ".join(row["questions"][:3]),
            }
        if done == STATION_SKILL["spec"]:
            # A finished draft goes to review on its own; submit-review is not approval and the
            # transition refuses while a business question is open or the review lint fails.
            return {"item": rid, "skill": STATION_SKILL["review"], "transition": "submit-review"}
        return {"item": rid, "skill": STATION_SKILL["spec"]}
    if station == "review":
        if done == STATION_SKILL["review"]:
            why = (
                "a configured approver's sign-off evidence"
                if signoff == "required"
                else "the owner's finalize of the review pack just shown"
            )
            return {"item": rid, "wait": "decision", "why": why}
        return {"item": rid, "skill": STATION_SKILL["review"]}
    if station == "tasks":
        # Written by ps-craft from the accepted feature; only the BA's own gates hold it (the
        # group's features, a dependency's tasks), never the build.
        if cond == "blocked":
            return {"item": rid, "wait": "blocked", "why": "; ".join(blockers) or "tasks held"}
        if done == STATION_SKILL["tasks"] and row.get("tasks") == "unconfirmed":
            return {"item": rid, "wait": "decision", "why": "the owner confirms the tasks shown"}
        return {"item": rid, "skill": STATION_SKILL["tasks"]}
    if station == "deliver":
        # Accepted with confirmed tasks: the BA line is finished for it. The team builds
        # it, and the tracker status sync moves its task statuses.
        return {"item": rid, "complete": True}
    if station == "publish":
        return {
            "item": rid,
            "wait": "decision",
            "why": "publication runs only in ps-ship, after the user asks and confirms its dry-run",
        }
    return {"item": rid, "wait": "blocked", "why": f"unknown station {station}"}


def _beyond(row: dict, plan: dict, until: str | None) -> bool:
    """True when the next station lies beyond the one the user asked to stop after.

    A transition names the station it moves into (submit-review leaves spec), so the limit is
    applied to where the work goes next, not where it stands now.
    """
    if not until:
        return False
    station = plan.get("transition") and "review" or row.get("station")
    if station not in STATION_ORDER or until not in STATION_ORDER:
        return False
    return STATION_ORDER.index(station) > STATION_ORDER.index(until)


def decide(
    rows: list[dict],
    flow: str = schema.DEFAULT_GOVERNANCE["flow"],
    signoff: str = schema.DEFAULT_GOVERNANCE["signoff"],
    done: str | None = None,
    until: str | None = None,
    named: bool = False,
    fallback: str | None = None,
) -> dict:
    """Pick the next step for the board rows of one item (named) or one scope.

    fallback is the routed skill (from ps-start) to continue with when the board is empty, for
    example ps-craft for a draft idea that has no features yet.
    """
    plans = [_row_next(r, done, signoff) for r in rows]
    complete = [p["item"] for p in plans if p.get("complete")]
    waiting = [
        {"item": p["item"], "kind": p["wait"], "why": p["why"]} for p in plans if "wait" in p
    ]
    by_item = {r["id"]: r for r in rows}
    # Being built (a task started): the team's work in flight, never something the BA waits on.
    building = sorted(i for i in complete if by_item.get(i, {}).get("status") == "in-development")
    runnable_all = [p for p in plans if "skill" in p]
    held = [p for p in runnable_all if _beyond(by_item.get(p["item"], {}), p, until)]
    runnable = [p for p in runnable_all if not _beyond(by_item.get(p["item"], {}), p, until)]

    answer = {
        "flow": flow,
        "done": done,
        "until": until,
        "complete": complete,
        "waiting": waiting,
        "held_by_until": [p["item"] for p in held],
        "building": building,
        "next_skill": None,
        "items": [],
        "transitions": [],
    }
    if not rows:
        if fallback and fallback.startswith("ps-") and fallback != done:
            answer.update(mode="continue", next_skill=fallback, reason=f"{fallback}: routed")
            return _apply_flow(answer)
        answer.update(mode="stop", reason="nothing on the board to advance; route with ps-start")
        return answer
    if not runnable:
        if waiting:
            answer.update(mode="stop", reason="waiting for the user: " + _summary(waiting))
        elif held:
            answer.update(mode="stop", reason=f"stopped after {until}, as asked")
        else:
            ready = [i for i in complete if i not in building]
            say = (
                f"Accepted with confirmed tasks: {', '.join(ready)}. They are ready for the team."
                if ready
                else "Accepted. Nothing is left in the BA line."
            )
            if building:
                say += f" Being built: {', '.join(building)}; nothing waits for the BA."
            answer.update(
                mode="done",
                reason="BA line finished: accepted features and confirmed tasks are the delivery",
                say=say,
            )
        return answer

    # Work that needs no answer first, in lifecycle order; stations that end in a question last.
    order = list(GATED_ORDER)
    chosen = min(runnable, key=lambda p: order.index(p["skill"]) if p["skill"] in order else 99)
    skill = chosen["skill"]
    batch = [p for p in runnable if p["skill"] == skill]
    # A finished BA run hands its accepted features over instead of looping: its remaining
    # items all need the review step again, so the hand-off is the stop, not a failure.
    hand_over = done == skill and done != "ps-craft"
    if hand_over and not any(p.get("transition") for p in batch):
        answer.update(
            mode="stop",
            reason=f"no progress: {skill} just ran and the same items still need it; inspect",
            items=[p["item"] for p in batch],
        )
        return answer
    answer.update(
        mode="continue",
        next_skill=skill,
        items=[p["item"] for p in batch],
        transitions=[
            {"item": p["item"], "action": p["transition"]} for p in batch if p.get("transition")
        ],
        gated=skill in GATED,
        reason=_reason(skill, batch, named),
    )
    later = [p for p in runnable if p["skill"] != skill]
    if later:
        answer["after"] = sorted(
            {p["skill"] for p in later}, key=lambda s: order.index(s) if s in order else 99
        )
    return _apply_flow(answer)


def _apply_flow(answer: dict) -> dict:
    """auto continues, guided asks once per station, step stops and names the next station."""
    if answer.get("mode") != "continue":
        return answer
    if answer["flow"] == "guided":
        answer["mode"] = "confirm"
        answer["ask"] = f"Continue to {answer['next_skill']}? (Y/n)"
    elif answer["flow"] == "step":
        answer["mode"] = "stop"
        answer["reason"] = f"flow: step; name the next station ({answer['next_skill']}) to go on"
    return answer


def _summary(waiting: list[dict]) -> str:
    parts = [f"{w['item']} ({w['why']})" for w in waiting[:5]]
    more = f"; and {len(waiting) - 5} more" if len(waiting) > 5 else ""
    return "; ".join(parts) + more


def _reason(skill: str, batch: list[dict], named: bool) -> str:
    ids = ", ".join(p["item"] for p in batch)
    what = {
        "ps-craft": "the BA line: satisfy its gates, then ask the owner to accept",
        "ps-ship": "publish only after the user asks",
    }.get(skill, "run the station")
    if any(p.get("transition") for p in batch):
        what = "submit the finished drafts (not approval), then " + what
    return f"{skill} for {ids}: {what}" + ("" if named else " (whole scope, station by station)")


# ---------------------------------------------------------------------------------------------
# What to offer when the chain ends: the person picks the next step, or hands a problem back.

LATER = {
    "skill": None,
    "kind": "later",
    "label": "stop here and continue later",
    "args": [],
    "recommended": False,
    "why": "the files keep the state; say continue any time",
}


def fixer(row: dict, why: str) -> str:
    """The skill that owns the fix for a blocker, by where the item stands."""
    return STATION_SKILL.get(row.get("station", "spec"), "ps-craft")


def suggest(answer: dict, rows: list[dict], base: Path | None = None) -> dict:
    """Add a `menu` and one `ask` when the chain ends, so the person picks what comes next.

    A chain that continues (`continue`, `confirm`) gets nothing: it is still moving. At its end:
    answer the open questions, hand a blocker back to the skill that owns it, craft the next
    feature still in the BA line, or stop for later.
    """
    if answer.get("mode") not in ("done", "stop"):
        return answer
    by_id = {r["id"]: r for r in rows}
    fixes: list[dict] = []
    for w in answer.get("waiting") or []:
        row = by_id.get(w["item"], {})
        if w["kind"] == "input":
            fixes.append(
                {
                    "skill": None,
                    "kind": "answer",
                    "label": f"answer the open questions of {w['item']} (here or in the console)",
                    "args": [],
                    "items": [w["item"]],
                    "recommended": False,
                    "why": w["why"],
                }
            )
        elif w["kind"] == "blocked":
            owner = fixer(row, w["why"])
            fixes.append(
                {
                    "skill": owner,
                    "kind": "handback",
                    "label": f"hand {w['item']} back to {owner} to fix it first",
                    "args": ["--item", w["item"]],
                    "items": [w["item"]],
                    "recommended": False,
                    "why": w["why"],
                }
            )

    ba_left = sorted(
        r["id"]
        for r in rows
        if r.get("station") in BA_STATIONS and r.get("condition") != "complete"
    )
    menu: list[dict] = list(fixes)
    asks: list[str] = []
    if fixes:
        held = ", ".join(sorted({f["items"][0] for f in fixes}))
        asks.append(
            f"A problem from an earlier step holds {held} back. Fix it first, or carry on?"
            if any(f["kind"] == "handback" for f in fixes)
            else f"{held} waits for your answers. Answer now, or later?"
        )
    if ba_left and answer.get("done") == "ps-craft":
        menu.append(_craft(ba_left, False))
    if not menu:
        return answer
    if answer.get("menu"):
        seen = {(m.get("skill"), m.get("label")) for m in menu}
        menu += [m for m in answer["menu"] if (m.get("skill"), m.get("label")) not in seen]
    menu[0] = {**menu[0], "recommended": True}
    menu.append(dict(LATER))
    ask = " ".join(asks) or "What next?"
    return {**answer, "menu": menu, "ask": ask}


def _craft(items: list[str], recommended: bool) -> dict:
    return {
        "skill": "ps-craft",
        "kind": "next",
        "label": f"craft the next feature ({', '.join(items[:3])})",
        "args": ["--item", items[0]],
        "items": items,
        "recommended": recommended,
        "why": "features still in the BA line",
    }
