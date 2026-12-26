# Publish protocol

From accepted draft to confirmed, executed change. Every remote write binds to a fresh
confirmation of the exact plan shown.

## Preconditions (all must hold)

- Feature front matter `status` is accepted (`ready-to-publish`, `published`,
  `ready-for-dev`) or `in-development`: a published item keeps updating after its status moves.
  A published feature that is `done` stays as it is; its change request is published instead.
- Approval is current: a fresh accept line or sign-off for the current draft hash when
  `signoff: optional`; a sign-off with an HTTPS evidence URL and that hash when `required`
  (`sha256:` short form). Tasks are not a precondition.
- The publish lint report exists and shows `0 blocking error(s)`. Produce it with
  `_shared/scripts/ps_lint.py --gate publish`.
- Manifest `publish.transitions` is false. Publishing never sets a status on the tracker.
  Status flows the other way, from the tracker to the files, when the person asks
  (`references/status-sync.md`).
- A change request (`--cr CR-NNN`) instead: the CR is accepted and unchanged, its tasks are
  confirmed, and its feature has a tracker key. Its tasks become new items linked to the done
  item, which is not edited (`_shared/references/tracker.md`, Changes after publish).

Any failure stops the plan. Fix it through the owning skill; never weaken a gate.

## Identity

The registry `Tracker key` is authoritative. When absent, labels and the entity property only
name candidates. More than one candidate stops the run; so does a property naming another
feature. No candidate reads as `NEW`. Re-read the remote update timestamp right before an edit.

## Confirmation

The plan renders `PUBLISH <SCOPE>:FEAT-NNN <short-hash>` (`PUBLISH <SCOPE>:CR-NNN …` for a
change request). The user confirms the exact plan in
this session (a plain "yes" to the dry-run just shown; the agent then passes the token). A
stored value never authorizes a write. The short hash binds the confirmed plan, so any later
change to draft or plan invalidates it. Never retry an ambiguous create: reconcile identity
and stop.

## What the plan command reads

`scripts/publish.py plan` reads the accepted draft, the registry and the manifest only. It does
not contact the tracker: every section reads as a change to the draft. Its one local write is
the PNG twin of each embedded diagram that is missing or stale (older than its SVG, or the SVG
hash recorded in `.metadata/diagram-png.json` differs), made with the first converter on the
machine. With none it stops with exit 3 and asks: install one, or `--skip-png`. The files are the source
of truth for content; a remote edit of title or body is drift, reported and never pulled back.
Status is the exception: it is the tracker's, pulled on request (`references/status-sync.md`).

Before showing the plan of an item that already has a tracker key, read the remote item with
tracker-read and compare its text and update timestamp with what the last publish wrote
(registry `Last published draft hash`, the write log). If it changed since then, show the
change and stop. The person decides: change the files (`record.py change`), or publish the files over the
remote edit with a new yes. Never present the printed sections as a comparison
with the remote unless that read happened.

## Execution

Every remote call is logged first as an INTENT line, then as a RESULT line, in the
append-only write log (the intent log): `tracker_apply.py apply` around each CLI call; for a
session tool, `ops` before the calls and `record` after them. An INTENT with no RESULT means the call may or may not
have landed. Reconcile identity against the tracker (registry key, then the body marker and
labels) and stop; never retry. Once someone looked on the tracker, `tracker_apply.py close
--run <run> --landed ITEM` or `--not-sent ITEM` ends the line; until then no feature of the
project goes back to an earlier station. The write capability runs the confirmed plan one operation at a
time and checks that each is still part of the confirmed hash. Local index rows (registry
Tracker key and State, RTM Tracker column) update only after every remote operation succeeds.

Diagram PNGs go after their item exists: through the Jira REST client (`attach` operations of a
change request, or `tracker_apply.py record --jira` after a session-tool publish, logged like
every other call), or by the person's hand when the write path cannot upload (a session MCP
tool, GitHub, GitLab). A failed upload never undoes or hides a created item: the keys are
recorded first and the file is listed as not attached.
