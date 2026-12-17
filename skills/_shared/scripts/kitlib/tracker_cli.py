"""GitHub and GitLab through their official command-line tools, `gh` and `glab`.

Only a confirmed publish plan writes through this module (ps-ship's `tracker_apply.py`);
status is only read here (`status_sync.py --read`). Every call goes
through `gh api` or `glab api`, so the answer is JSON and nothing depends on screen output.
The tool's own login is used; no token is read, stored or printed here.

Never: delete, force a status, or retry a create whose result is unknown.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Any
from urllib.parse import quote

from kitlib import tracker as tracker_lib


class CliError(RuntimeError):
    """The tool refused or failed. `sent` means the request may have reached the server."""

    def __init__(self, message: str, sent: bool = True):
        super().__init__(message)
        self.sent = sent


class Runner:
    """Runs one `gh api` / `glab api` call. Tests replace it with a fake."""

    def __init__(self, cli: str):
        self.cli = cli

    def available(self) -> bool:
        return shutil.which(self.cli) is not None

    def api(self, method: str, path: str, payload: dict | None = None) -> Any:
        argv = [self.cli, "api", "-X", method, path]
        if payload is not None:
            argv += ["--input", "-"]
        if self.cli == "gh":
            argv += ["-H", "Accept: application/vnd.github+json"]
        try:
            done = subprocess.run(
                argv,
                input=json.dumps(payload) if payload is not None else None,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except FileNotFoundError as exc:
            raise CliError(f"{self.cli} is not installed", sent=False) from exc
        except subprocess.TimeoutExpired as exc:
            raise CliError(f"{self.cli} timed out; the result is unknown") from exc
        if done.returncode != 0:
            # The message is the tool's own; it never carries the token.
            raise CliError(f"{self.cli} api {method} {path}: {done.stderr.strip()[:300]}")
        out = done.stdout.strip()
        return json.loads(out) if out else {}

    def graphql(self, query: str, variables: dict) -> Any:
        data = self.api("POST", "graphql", {"query": query, "variables": variables})
        if data.get("errors"):
            raise CliError(f"graphql: {data['errors'][0].get('message', 'error')}")
        return data.get("data") or {}


class GitHub:
    def __init__(self, tracker: tracker_lib.Tracker, runner: Runner | None = None):
        self.t = tracker
        self.run = runner or Runner("gh")
        self.repo = str(tracker.get("repo"))

    def key(self, number: int) -> str:
        return f"{self.repo}#{number}"

    def find(self, item_id: str) -> list[str]:
        """Issues whose body carries the item's marker (search may lag a minute)."""
        query = quote(f'repo:{self.repo} in:body "plainstory:{item_id}"')
        found = self.run.api("GET", f"search/issues?q={query}")
        return [self.key(i["number"]) for i in found.get("items", [])]

    def milestone(self, name: str) -> int | None:
        """The number of the repository milestone with this title (case ignored), if any."""
        found = self.run.api("GET", f"repos/{self.repo}/milestones?state=all&per_page=100")
        wanted = name.strip().lower()
        hit = [m for m in found or [] if str(m.get("title", "")).strip().lower() == wanted]
        return hit[0].get("number") if hit else None

    def comment(self, key: str, body: str) -> None:
        self.run.api(
            "POST", f"repos/{self.repo}/issues/{tracker_lib.number(key)}/comments", {"body": body}
        )

    def create(self, row: dict, title: str, body: str, parent: str | None) -> str:
        payload: dict[str, Any] = {"title": title, "body": body, "labels": row["labels"]}
        if self.t.get("issue_types", True):
            payload["type"] = row["type"]
        if row.get("milestone"):
            number = self.milestone(row["milestone"])
            if number:
                payload["milestone"] = number
        made = self.run.api("POST", f"repos/{self.repo}/issues", payload)
        key = self.key(made["number"])
        if parent:
            self.run.api(
                "POST",
                f"repos/{self.repo}/issues/{tracker_lib.number(parent)}/sub_issues",
                {"sub_issue_id": made["id"]},
            )
        return key

    def block(self, key: str, blockers: list[str]) -> list[str]:
        """Add a "blocked by" dependency for each blocker not already linked."""
        number = tracker_lib.number(key)
        have = self.run.api("GET", f"repos/{self.repo}/issues/{number}/dependencies/blocked_by")
        linked = {i.get("number") for i in have or []}
        added = []
        for blocker in blockers:
            if not blocker.startswith(f"{self.repo}#"):
                continue  # another repository: the body line names it
            if tracker_lib.number(blocker) in linked:
                continue
            issue = self.run.api("GET", f"repos/{self.repo}/issues/{tracker_lib.number(blocker)}")
            self.run.api(
                "POST",
                f"repos/{self.repo}/issues/{number}/dependencies/blocked_by",
                {"issue_id": issue["id"]},
            )
            added.append(blocker)
        return added

    def update(self, row: dict, key: str, title: str, body: str) -> None:
        number = tracker_lib.number(key)
        payload: dict[str, Any] = {"title": title, "body": body}
        if row.get("milestone"):
            found = self.milestone(row["milestone"])
            if found:
                payload["milestone"] = found
        self.run.api("PATCH", f"repos/{self.repo}/issues/{number}", payload)
        # Adding never removes a label someone else put there.
        self.run.api("POST", f"repos/{self.repo}/issues/{number}/labels", {"labels": row["labels"]})

    # Status is only read: it comes from the tracker (ps-ship status_sync.py).
    def read(self, key: str) -> dict:
        """Open or closed (with its reason) and, with a linked Project, its Status there."""
        issue = self.run.api("GET", f"repos/{self.repo}/issues/{tracker_lib.number(key)}")
        out: dict[str, Any] = {
            "closed": (issue.get("state_reason") or "completed")
            if issue.get("state") == "closed"
            else None,
            "node_id": issue.get("node_id"),
        }
        if self.t.get("project"):
            data = self.run.graphql(
                """query($id: ID!) { node(id: $id) { ... on Issue { projectItems(first: 20) {
                  nodes { project { number } fieldValueByName(name: "Status") {
                  ... on ProjectV2ItemFieldSingleSelectValue { name } } } } } } }""",
                {"id": issue.get("node_id")},
            )
            items = (((data.get("node") or {}).get("projectItems") or {}).get("nodes")) or []
            mine = [
                i
                for i in items
                if (i.get("project") or {}).get("number") == int(self.t.get("project"))
            ]
            out["project_status"] = (
                (mine[0].get("fieldValueByName") or {}).get("name") if mine else None
            )
        return out


class GitLab:
    def __init__(self, tracker: tracker_lib.Tracker, runner: Runner | None = None):
        self.t = tracker
        self.run = runner or Runner("glab")
        self.project = str(tracker.get("project"))
        self.pid = quote(self.project, safe="")

    def key(self, iid: int) -> str:
        return f"{self.project}#{iid}"

    def find(self, item_id: str) -> list[str]:
        found = self.run.api(
            "GET",
            f"projects/{self.pid}/issues?in=description&search={quote('plainstory:' + item_id)}",
        )
        return [self.key(i["iid"]) for i in found or []]

    def _gid(self, key: str) -> str:
        """The work item's global ID, which the hierarchy needs."""
        if "&" in key:
            group, iid = key.split("&")
            data = self.run.graphql(
                """query($g: ID!, $i: String!) { namespace(fullPath: $g) {
                  workItem(iid: $i) { id } } }""",
                {"g": group, "i": iid},
            )
            return data["namespace"]["workItem"]["id"]
        issue = self.run.api("GET", f"projects/{self.pid}/issues/{tracker_lib.number(key)}")
        return f"gid://gitlab/WorkItem/{issue['id']}"

    def _set_parent(self, child_gid: str, parent: str) -> None:
        self.run.graphql(
            """mutation($id: WorkItemID!, $p: WorkItemID!) { workItemUpdate(input: {id: $id,
              hierarchyWidget: {parentId: $p}}) { errors } }""",
            {"id": child_gid, "p": self._gid(parent)},
        )

    def milestone(self, name: str) -> int | None:
        """The id of the project milestone with this title (case ignored), if any."""
        found = self.run.api("GET", f"projects/{self.pid}/milestones?title={quote(name.strip())}")
        wanted = name.strip().lower()
        hit = [m for m in found or [] if str(m.get("title", "")).strip().lower() == wanted]
        return hit[0].get("id") if hit else None

    def comment(self, key: str, body: str) -> None:
        self.run.api(
            "POST", f"projects/{self.pid}/issues/{tracker_lib.number(key)}/notes", {"body": body}
        )

    def create(self, row: dict, title: str, body: str, parent: str | None) -> str:
        payload = {"title": title, "description": body, "labels": ",".join(row["labels"])}
        if row["level"] == "task" and not row.get("cr"):
            payload["issue_type"] = "task"
        if row.get("milestone"):
            found = self.milestone(row["milestone"])
            if found:
                payload["milestone_id"] = found
        made = self.run.api("POST", f"projects/{self.pid}/issues", payload)
        key = self.key(made["iid"])
        if parent:
            self._set_parent(f"gid://gitlab/WorkItem/{made['id']}", parent)
        return key

    def block(self, key: str, blockers: list[str]) -> list[str]:
        """`is_blocked_by` links when `blocking_links` is on (a paid tier); otherwise the body's
        "Blocked by" line is the record. Never a plain `relates_to` link."""
        if not self.t.get("blocking_links") or "&" in key:
            return []
        iid = tracker_lib.number(key)
        have = self.run.api("GET", f"projects/{self.pid}/issues/{iid}/links")
        linked = {
            (str(i.get("references", {}).get("full", "")), i.get("link_type")) for i in have or []
        }
        added = []
        for blocker in blockers:
            if "#" not in blocker or (blocker, "is_blocked_by") in linked:
                continue
            project, _, target = blocker.rpartition("#")
            self.run.api(
                "POST",
                f"projects/{self.pid}/issues/{iid}/links",
                {
                    "target_project_id": project,
                    "target_issue_iid": int(target),
                    "link_type": "is_blocked_by",
                },
            )
            added.append(blocker)
        return added

    def update(self, row: dict, key: str, title: str, body: str) -> None:
        if "&" in key:
            self.run.graphql(
                """mutation($id: WorkItemID!, $t: String!, $d: String!) {
                  workItemUpdate(input: {id: $id, title: $t,
                  descriptionWidget: {description: $d}}) { errors } }""",
                {"id": self._gid(key), "t": title, "d": body},
            )
            return
        payload: dict[str, Any] = {
            "title": title,
            "description": body,
            "add_labels": ",".join(row["labels"]),
        }
        if row.get("milestone"):
            found = self.milestone(row["milestone"])
            if found:
                payload["milestone_id"] = found
        self.run.api("PUT", f"projects/{self.pid}/issues/{tracker_lib.number(key)}", payload)

    def read(self, key: str) -> dict:
        issue = self.run.api("GET", f"projects/{self.pid}/issues/{tracker_lib.number(key)}")
        labels = issue.get("labels", [])
        flow = [lb for lb in labels if lb.startswith("workflow::")]
        return {
            "closed": "closed" if issue.get("state") == "closed" else None,
            "labels": labels,
            "label": flow[0] if flow else None,
        }


def adapter(tracker: tracker_lib.Tracker, runner: Runner | None = None):
    if tracker.kind == "github":
        return GitHub(tracker, runner)
    if tracker.kind == "gitlab":
        return GitLab(tracker, runner)
    raise CliError("Jira is written through the session jira tool, not a CLI", sent=False)
