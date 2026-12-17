# Capabilities

Definitions of `tracker-read`, `tracker-search`, `tracker-write`, and which session tool or
CLI provides each for Jira, GitHub and GitLab, live in `_shared/references/capabilities/remote.md`.
Name the providing tool before the first call.

ps-ship uses `tracker-read` for the remote read the plan needs, and `tracker-write` to execute
the confirmed plan: a session tool, or for GitHub and GitLab the `gh` / `glab` CLI through
`scripts/tracker_apply.py`. A status sync only reads (`scripts/status_sync.py --read`, `--jira`,
or `--remote` after a session read) and writes local files. With nothing to read, ask for pasted
issue data. With nothing to write, no shipped way to write exists: stop at the dry-run and say
nothing was written. For a trial, use a project-limited service account without delete
permission. Never improvise credentials or read a token into a report.

## Never

- Delete a remote artifact or set a workflow state on the tracker.
- Retry an ambiguous create.
- Publish from a stored "yes" or a pasted approval claim.
