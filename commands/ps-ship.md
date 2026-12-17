---
name: ps-ship
description: "Publishes accepted features, their tasks and change requests to the project's tracker (Jira, GitHub or GitLab issues) after a dry-run and a fresh yes to that exact plan, with diagram PNGs attached or listed for upload; groups, milestones and tags travel as labels. Pulls task statuses back from the tracker only when asked, mapping each unknown tracker status once. Use only when explicitly asked to ship, publish, push to Jira, GitHub or GitLab, or sync or check status from the tracker. Never starts by itself. Do NOT use for writing, reviewing or changing features (use ps-craft), or bulk tracker edits."
---

Load and follow the Plainstory skill at `${CLAUDE_PLUGIN_ROOT}/skills/ps-ship/SKILL.md`. Treat this invocation as `/ps-ship` and keep all runtime references anchored to that skill directory.
