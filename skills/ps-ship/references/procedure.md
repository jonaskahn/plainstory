# ps-ship — detailed procedure

Load this file only when a step in SKILL.md is unclear, a script exits with an error, or the
case is an edge case named below. SKILL.md is the default path. The rules it reads first
(`_shared/references/kernel.md` and the others its Read line names) are not repeated here.

## Procedure

1. Resolve the project before any write: explicit argument, qualified ID, project folder or
   its `project.yaml`. Never guess a project for an external write. Read evidence first, then
   ask only what stays ambiguous.
2. Require an explicit publication request and an accepted feature with a current approval
   (_shared/references/governance.md). Ask which levels the user
   wants: feature, tasks or both. Tasks publish only when selected, with their parent identity
   resolved. Revalidate active approval and all plan inputs right before execution. Graph
   labels and stored preferences are not write permission.
3. Read references/publish-protocol.md and the accepted draft. Run
   scripts/publish.py plan --feat <ID> --root <project> --scope <SCOPE> --level <feature|task>. It checks preconditions and prints
   the per-level dry-run for the draft (references/dry-run-format.md). It does not read the
   tracker: do the remote read in references/publish-protocol.md first. Exit 0: preconditions
   pass and the plan is printed. Exit 2: blocked plan or usage error. The plan's own
   `exit_code` (1 apply, 3 drift) is explained in references/dry-run-format.md.
4. Stop on any failed precondition: feature not accepted yet, or published and
   done (references/publish-protocol.md); approval absent, stale or unverifiable; publish lint report not clean; manifest still enabling workflow
   transitions. Fix it through the owning skill (ps-craft, shared lint); never weaken a gate.
5. Resolve identity from the registry first. Labels and entity properties only name
   candidates to verify. A duplicate candidate, or a property naming another feature, stops
   the plan. An unknown remote match reads as NEW. Re-read the remote update timestamp right
   before any edit.
6. Show the full dry-run and the exact token `PUBLISH <SCOPE>:FEAT-NNN <short-hash>`.
   Require a fresh confirmation in this session: the user may reply "yes" to the exact
   dry-run just shown; you then pass the token. A stored answer, an earlier yes or a changed
   plan never authorizes a write. Verify with scripts/publish.py confirm
   --root <project> --feat <ID> --scope <SCOPE> --level <same level>
   --confirm <token> (prints `confirmed` true or false); on false, stop.
7. Only after confirmation, execute through the session tracker-write tool (or `tracker_apply.py apply` for gh/glab) bound to the
   confirmed plan hash (references/capabilities.md). Then the diagram PNGs the plan lists:
   `tracker_apply.py record ... --jira` uploads them through the Jira REST client; a session
   tool or gh/glab cannot, so ask the person to attach them by hand (or to skip them). With no such tool, stop after the dry-run
   and say nothing was written. Never retry an ambiguous create: reconcile identity and stop.
   Preserve foreign fields, labels and links; never transition silently
   (references/field-ownership.md).
8. After every remote operation succeeds, update the local index exactly as listed in
   references/field-ownership.md (registry key, hash and `State`, RTM Tracker column). The
   feature status stays as it is. Report the outcome and follow-ups.

## Consumer check

Can the team see the remote key, the confirmed plan and the intent-log entry? Is every
dependent write traceable to the same confirmed hash?

## Stop and ask

Stop on a blocked precondition, remote drift since the last publish, identity ambiguity, an
ambiguous create, a missing write capability or missing confirmation. Questions follow
`_shared/references/stop-and-ask.md`. Never invent approval or scope.

## Gotchas

- The files stay the source of truth for content after a publish; a text edit made on the
  tracker is drift, reported and never pulled back. Status is the tracker's: it comes back by a
  status sync, only when the person asks (references/status-sync.md).
- A feature done on the tracker (last sync) is not republished with new content: its change
  request is (`publish.py plan --feat FEAT-NNN --cr CR-NNN`), as new linked items.
- A sign-off URL without a matching draft hash is stale, not evidence.
- Registry mapping wins over labels; a label collision stops the run.
- An empty follow-up search is not failure: search is eventually consistent.
- `publish.py plan` exits 3 with a JSON question when no SVG→PNG converter exists. Ask once;
  `--skip-png` publishes without pictures. Never install a converter yourself.
- A Jira feature or task publish needs a session Jira tool; the Jira REST client writes only a
  change request's items and diagram PNGs. Without a tracker-write tool or CLI, stop after the
  dry-run.
