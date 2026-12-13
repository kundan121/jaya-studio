#!/usr/bin/env python3
"""Studio watchdog: is the company's work flowing, waiting on the user, or stuck?

Runs inside a Paperclip agent run. It uses PAPERCLIP_API_URL, PAPERCLIP_API_KEY and
PAPERCLIP_COMPANY_ID, plus PAPERCLIP_RUN_ID and PAPERCLIP_TASK_ID for writes. It only
reads unless --notify, --close-run-issue, --ack-stalled or --mark-notified is given.

  python studio_watchdog.py                                        # report only
  python studio_watchdog.py --mode hourly --notify --close-run-issue
  python studio_watchdog.py --mode digest --notify --close-run-issue

Exit codes
  0  nothing needs judgment: any needed notice was posted, and the run issue was closed if asked
  2  stuck items, or a notice that failed to post, need the CEO's judgment (see "NEEDS JUDGMENT")
  1  the check itself failed

See README.md in this folder for what each finding means and how to change the thresholds.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
HERE = os.path.dirname(os.path.abspath(__file__))
TERMINAL = {"done", "cancelled"}
WATCHDOG_PREFIX = "Studio watchdog"
STUDIO_PROJECT = "4843c943-ab96-4547-922e-63a3b0a1fd10"  # youtube_channels

GRACE_MIN = 15                  # an agent task may sit without a run this long before it counts as stuck
STALE_WAKE_MIN = 120            # a queued wake older than this never ran: stuck
HUNG_RUN_MIN = 45               # an active run silent this long may be hung
FAILED_LOOKBACK_H = 6           # failed runs newer than this are listed
BUDGET_WARN = 0.80              # warn at 80% of an agent's monthly budget
REMIND_AFTER_H = 20             # digest mode repeats an unchanged "waiting on you" list after this long
MIN_WAIT_FOR_REMINDER_MIN = 120  # ...but only for items that have waited at least this long
ANSWER_LOOKBACK_D = 30          # how far back to look for user answers nobody picked up
HUMAN_WORDS = re.compile(r"\b(human|board|user|you|your)\b", re.I)


# ---------------------------------------------------------------- API ------
class Api:
    def __init__(self) -> None:
        base = os.environ["PAPERCLIP_API_URL"].rstrip("/")
        if base.endswith("/api"):
            base = base[: -len("/api")]
        self.base = base
        self.key = os.environ["PAPERCLIP_API_KEY"]
        self.run_id = os.environ.get("PAPERCLIP_RUN_ID", "")

    def call(self, method: str, path: str, body: object | None = None) -> tuple[int, object]:
        data = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Authorization", "Bearer " + self.key)
        if self.run_id:
            req.add_header("X-Paperclip-Run-Id", self.run_id)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, {"error": raw.decode("utf-8", "replace")[:300]}

    def get(self, path: str) -> object:
        status, data = self.call("GET", path)
        if status != 200:
            raise RuntimeError(f"GET {path} -> HTTP {status}: {str(data)[:200]}")
        return data


def as_list(data: object, *keys: str) -> list:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in (*keys, "items", "data"):
            if isinstance(data.get(k), list):
                return data[k]
    return []


# --------------------------------------------------------------- time ------
def ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def ist(dt: datetime | None) -> str:
    if not dt:
        return "?"
    s = dt.astimezone(IST).strftime("%d %b %H:%M IST")
    return s[1:] if s.startswith("0") else s


def minutes_since(dt: datetime | None, now: datetime) -> float | None:
    return None if dt is None else (now - dt).total_seconds() / 60


def human_duration(minutes: float | None) -> str:
    if minutes is None:
        return "?"
    if minutes < 90:
        return f"{int(minutes)} min"
    if minutes < 48 * 60:
        return f"{minutes / 60:.0f} h"
    return f"{minutes / 1440:.0f} days"


# ------------------------------------------------------------ helpers ------
def is_watchdog_issue(issue: dict) -> bool:
    return (issue.get("title") or "").startswith(WATCHDOG_PREFIX)


def link(issue: dict) -> str:
    ident = issue.get("identifier") or issue.get("id", "?")[:8]
    prefix = ident.split("-")[0] if "-" in ident else "JAY"
    return f"[{ident}](/{prefix}/issues/{ident})"


def short_title(issue: dict, n: int = 70) -> str:
    t = (issue.get("title") or "").strip()
    return t if len(t) <= n else t[: n - 1] + "…"


def card_label(x: dict) -> str:
    """A card's title, else its first question, else its kind."""
    if x.get("title"):
        return x["title"]
    payload = x.get("payload") or {}
    qs = ((payload.get("questionSet") or {}).get("questions") or payload.get("questions") or [])
    prompt = (qs[0].get("prompt") if qs and isinstance(qs[0], dict) else None) or payload.get("prompt") or x.get("summary")
    if prompt:
        prompt = " ".join(str(prompt).split())
        return prompt if len(prompt) <= 90 else prompt[:89] + "…"
    return x.get("kind") or "question"


def linkify(text: str) -> str:
    """Turn bare ticket ids (JAY-12) in free text into links."""
    return re.sub(r"(?<![\[/])\b([A-Z]{2,6}-\d+)\b(?!\])", lambda m: f"[{m.group(1)}](/{m.group(1).split('-')[0]}/issues/{m.group(1)})", text)


def load_notes() -> dict:
    """Optional per-ask wording overrides, keyed '<ID>:<ask type>' (see notes.json)."""
    try:
        with open(os.path.join(HERE, "notes.json"), encoding="utf-8") as f:
            return json.load(f).get("ask_notes", {})
    except (OSError, ValueError):
        return {}


class Watchdog:
    def __init__(self, api: Api, company: str, ignore_runs: set[str], now: datetime) -> None:
        self.api, self.company, self.ignore_runs, self.now = api, company, ignore_runs, now
        self.cache: dict[str, dict] = {}
        self.read_errors: list[str] = []

    # -- data ---------------------------------------------------------------
    def issue(self, ref: str) -> dict | None:
        if ref in self.cache:
            return self.cache[ref]
        try:
            d = self.api.get(f"/api/issues/{ref}")
            d["_interactions"] = as_list(self.api.get(f"/api/issues/{d['id']}/interactions"), "interactions")
        except Exception as e:  # keep going; report partial coverage
            self.read_errors.append(f"{ref}: {e}")
            return None
        for k in (ref, d["id"], d.get("identifier")):
            if k:
                self.cache[k] = d
        return d

    def latest_run_at(self, issue_id: str) -> datetime | None:
        try:
            runs = as_list(self.api.get(f"/api/issues/{issue_id}/runs?limit=5"), "runs")
        except Exception as e:
            self.read_errors.append(f"runs {issue_id[:8]}: {e}")
            return None
        times = [ts(r.get("createdAt")) for r in runs if r.get("id") not in self.ignore_runs]
        times = [t for t in times if t]
        return max(times) if times else None

    def collect(self) -> None:
        c = self.company
        self.agents = {a["id"]: a for a in as_list(self.api.get(f"/api/companies/{c}/agents"), "agents")}
        listed = as_list(self.api.get(f"/api/companies/{c}/issues?limit=500"), "issues")
        self.watchdog_issue_ids = {i["id"] for i in listed if is_watchdog_issue(i)}
        current_task = os.environ.get("PAPERCLIP_TASK_ID")
        self.watchdog_open = [i for i in listed if is_watchdog_issue(i) and i.get("status") not in TERMINAL
                              and i["id"] != current_task]
        self.open = []
        for it in listed:
            if it.get("status") in TERMINAL or it["id"] in self.watchdog_issue_ids:
                continue
            d = self.issue(it["id"])
            if d:
                self.open.append(d)
        live = as_list(self.api.get(f"/api/companies/{c}/live-runs"), "runs")
        self.live = [r for r in live if r.get("id") not in self.ignore_runs
                     and r.get("issueId") not in self.watchdog_issue_ids]
        self.live_by_issue: dict[str, list] = {}
        for r in self.live:
            if r.get("issueId"):
                self.live_by_issue.setdefault(r["issueId"], []).append(r)
        self.recent = [r for r in as_list(self.api.get(f"/api/companies/{c}/heartbeat-runs?limit=100&summary=true"), "runs")
                       if r.get("id") not in self.ignore_runs and r.get("issueId") not in self.watchdog_issue_ids]

    def agent_name(self, agent_id: str | None) -> str:
        if not agent_id:
            return "nobody"
        return (self.agents.get(agent_id) or {}).get("name") or agent_id[:8]

    def owner(self, issue: dict) -> str:
        if issue.get("assigneeAgentId"):
            return self.agent_name(issue["assigneeAgentId"])
        if issue.get("assigneeUserId"):
            return "you"
        return "nobody"

    # -- classification -----------------------------------------------------
    def classify(self, issue: dict) -> dict:
        """state: working | waiting_user | waiting_dep | stalled | parked."""
        now, st = self.now, issue.get("status")
        res = {"issue": issue, "state": None, "asks": [], "stalls": [], "blockers": []}
        last_touch = ts(issue.get("lastActivityAt")) or ts(issue.get("updatedAt"))
        idle_min = minutes_since(last_touch, now) or 0

        # Things the user can do on this issue.
        for x in issue.get("_interactions", []):
            if x.get("status") == "pending" and not x.get("addresseeAgentId"):
                res["asks"].append({"type": "card", "key": f"card:{x['id'][:8]}",
                                    "text": card_label(x), "since": ts(x.get("createdAt"))})
        es = issue.get("executionState") or {}
        cp = es.get("currentParticipant") or {}
        if st == "in_review" and es.get("status") == "pending" and cp.get("type") == "user":
            res["asks"].append({"type": "approval", "key": f"approval:{(es.get('currentStageId') or '')[:8]}",
                                "text": "approve or request changes", "since": ts(issue.get("updatedAt"))})
        elif st == "in_review" and issue.get("assigneeUserId") and not res["asks"]:
            res["asks"].append({"type": "review", "key": "review", "text": "review it (assigned to you)",
                                "since": ts(issue.get("updatedAt"))})
        elif st in ("todo", "in_progress") and issue.get("assigneeUserId"):
            res["asks"].append({"type": "assigned", "key": "assigned", "text": "it is assigned to you",
                                "since": ts(issue.get("updatedAt"))})
        ud = issue.get("unblockDescriptor") or {}
        if ud.get("action") and HUMAN_WORDS.search(ud["action"]):
            res["asks"].append({"type": "unblock", "key": "unblock", "text": ud["action"],
                                "since": ts(issue.get("blockedTransitionAt")) or ts(issue.get("updatedAt"))})

        # A user answer that no run has picked up since.
        answered = [x for x in issue.get("_interactions", [])
                    if x.get("resolvedByUserId") and x.get("status") in ("answered", "accepted", "rejected")
                    and ts(x.get("resolvedAt")) and minutes_since(ts(x.get("resolvedAt")), now) <= ANSWER_LOOKBACK_D * 1440]
        live_here = self.live_by_issue.get(issue["id"], [])
        if answered and not live_here:
            last = max(answered, key=lambda x: ts(x["resolvedAt"]))
            answered_at = ts(last["resolvedAt"])
            if minutes_since(answered_at, now) >= GRACE_MIN:
                last_run = self.latest_run_at(issue["id"])
                if last_run is None or last_run < answered_at:
                    res["stalls"].append({"code": "answer_not_picked_up",
                                          "text": f"your answer to \"{last.get('title') or last.get('kind')}\" "
                                                  f"({ist(answered_at)}) was never picked up by {self.owner(issue)}"})

        paths = (issue.get("reviewAttention") or {}).get("paths") or []
        queued = [p for p in paths if p.get("kind") == "queued_wake"]
        fresh_q = [p for p in queued if (minutes_since(ts(p.get("since")), now) or 0) < STALE_WAKE_MIN]
        stale_q = [p for p in queued if p not in fresh_q]
        monitor = issue.get("monitorNextCheckAt")

        if live_here:
            res["state"] = "working"
        elif res["asks"]:
            res["state"] = "waiting_user"
        elif st == "backlog":
            res["state"] = "parked"
        elif st == "blocked":
            blockers = issue.get("blockedBy") or []
            open_b = [b for b in blockers if b.get("status") != "done"]
            res["blockers"] = open_b
            cancelled = [b for b in open_b if b.get("status") == "cancelled"]
            if cancelled:
                res["stalls"].append({"code": "blocked_on_cancelled",
                                      "text": "blocked by cancelled task " + ", ".join(link(b) for b in cancelled)
                                              + " (a cancelled blocker never counts as resolved)"})
            elif open_b:
                res["state"] = "waiting_dep"
            elif blockers and idle_min >= GRACE_MIN:
                res["stalls"].append({"code": "blockers_done",
                                      "text": f"all its blockers are done but it is still blocked; {self.owner(issue)} was not woken"})
            elif ud.get("action"):
                res["stalls"].append({"code": "unblock_owner",
                                      "text": f"waiting on {self.agent_name((ud.get('owner') or {}).get('agentId'))} to: {ud['action']}"})
            elif not blockers:
                res["stalls"].append({"code": "blocked_no_path",
                                      "text": "marked blocked, but nothing blocks it and no question is pending"})
        elif fresh_q or monitor:
            res["state"] = "working"
        elif stale_q:
            since = min(ts(p.get("since")) for p in stale_q if ts(p.get("since")))
            res["stalls"].append({"code": "stale_wake",
                                  "text": f"a wake-up for {self.owner(issue)} has been queued since {ist(since)} and never ran"})
        elif issue.get("conversationAgentId"):
            res["state"] = "chat_waiting"  # a chat waiting on the user; only reported if other tasks depend on it
        elif st == "in_review":
            kinds = {p.get("kind") for p in paths}
            if cp.get("type") == "agent":
                if idle_min >= GRACE_MIN:
                    res["stalls"].append({"code": "review_idle",
                                          "text": f"waiting for {self.agent_name(cp.get('agentId'))} to review, but no review run started"})
                else:
                    res["state"] = "working"
            elif (issue.get("reviewAttention") or {}).get("state") != "covered":
                res["stalls"].append({"code": "review_no_path",
                                      "text": "in review with no reviewer, question or scheduled check"})
            elif kinds & {"human_reviewer", "interaction", "execution_participant"}:
                res["asks"].append({"type": "review", "key": "review", "text": "review it (it is waiting on you)",
                                    "since": ts(issue.get("updatedAt"))})
                res["state"] = "waiting_user"
            else:
                res["state"] = "working"
        elif st in ("todo", "in_progress"):
            if not issue.get("assigneeAgentId") and not issue.get("assigneeUserId"):
                res["stalls"].append({"code": "no_owner", "text": "open with no owner"})
            elif idle_min >= GRACE_MIN:
                res["stalls"].append({"code": "no_run",
                                      "text": f"{st.replace('_', ' ')} for {human_duration(idle_min)} and {self.owner(issue)} is not running on it"})
            else:
                res["state"] = "working"

        if res["stalls"] and res["state"] in (None, "waiting_dep"):
            res["state"] = "stalled"
        elif res["state"] is None:
            res["state"] = "working"
        return res

    def run(self) -> dict:
        self.collect()
        now = self.now
        results = {r["issue"]["id"]: r for r in (self.classify(i) for i in self.open)}

        # Follow blocker chains to the task that is actually holding things up.
        def roots(iid: str, seen: set[str]) -> set[str]:
            if iid in seen:
                return set()
            seen.add(iid)
            r = results.get(iid)
            if r is None:
                d = self.issue(iid)
                if d is None or d.get("status") in TERMINAL:
                    return set()
                r = self.classify(d)
                results[d["id"]] = r
            if r["state"] != "waiting_dep":
                return {r["issue"]["id"]}
            out: set[str] = set()
            for b in r["blockers"]:
                out |= roots(b["id"], seen)
            return out

        dependents: dict[str, set[str]] = {}
        for iid, r in list(results.items()):
            if r["state"] == "waiting_dep":
                r["roots"] = sorted(roots(iid, set()))
                for root in r["roots"]:
                    dependents.setdefault(root, set()).add(iid)
        # A chat waiting on the user matters only when other tasks wait on it.
        for iid, r in results.items():
            if r["state"] == "chat_waiting":
                if dependents.get(iid):
                    r["state"] = "waiting_user"
                    r["asks"].append({"type": "chat", "key": "chat", "text": "reply in this chat; other tasks wait on it",
                                      "since": ts(r["issue"].get("updatedAt"))})
                else:
                    r["state"] = "parked"

        # Agents, hung runs, failed runs.
        month = now.strftime("%Y-%m")
        agent_issues = []
        for a in self.agents.values():
            problems = []
            if a.get("status") in ("error", "paused") or a.get("pauseReason") or a.get("errorReason"):
                problems.append(f"is {a.get('status')}" + (f" ({a.get('pauseReason') or a.get('errorReason')})"
                                                            if (a.get('pauseReason') or a.get('errorReason')) else ""))
            budget = a.get("budgetMonthlyCents") or 0
            spent = (a.get("spentMonthlyCents") or 0) if str(a.get("spendMonthUtc") or "").startswith(month) else 0
            if budget > 0 and spent >= BUDGET_WARN * budget:
                problems.append(f"has used {spent / budget:.0%} of its ${budget / 100:.0f} monthly budget")
            for p in problems:
                agent_issues.append({"key": f"agent:{a.get('name')}:{p.split()[0]}", "text": f"{a.get('name')} {p}"})
        hung = []
        for r in self.live:
            last = ts(r.get("lastOutputAt")) or ts(r.get("lastEventAt")) or ts(r.get("startedAt"))
            silent = minutes_since(last, now)
            if silent is not None and silent >= HUNG_RUN_MIN:
                hung.append({"key": f"run:{r['id'][:8]}",
                             "text": f"{r.get('agentName') or self.agent_name(r.get('agentId'))}'s run {r['id'][:8]} "
                                     f"has been silent for {human_duration(silent)}"})
        failed = [r for r in self.recent if r.get("status") in ("failed", "timed_out", "error")
                  and (minutes_since(ts(r.get("finishedAt")), now) or 1e9) <= FAILED_LOOKBACK_H * 60]
        finished = [ts(r.get("finishedAt")) or ts(r.get("createdAt")) for r in self.recent]
        finished = [t for t in finished if t]
        live_free = [r for r in self.live if not r.get("issueId")]

        working = [r for r in results.values() if r["state"] == "working"]
        waiting = [r for r in results.values() if r["state"] == "waiting_user"]
        stalled = [r for r in results.values() if r["state"] == "stalled" or r["stalls"]]
        stall_items = [{"key": f"{r['issue'].get('identifier')}:{s['code']}", "issue": r["issue"], "text": s["text"],
                        "code": s["code"]} for r in stalled for s in r["stalls"]]
        stall_items += [{"key": x["key"], "issue": None, "text": x["text"], "code": "agent"} for x in agent_issues]
        stall_items += [{"key": x["key"], "issue": None, "text": x["text"], "code": "hung_run"} for x in hung]
        for w in self.watchdog_open:  # the watchdog watches itself too
            age = minutes_since(ts(w.get("createdAt")), now) or 0
            if age >= 120:
                stall_items.append({"key": f"{w.get('identifier')}:watchdog_open", "issue": w, "code": "watchdog_open",
                                    "text": f"a watchdog run issue has been open for {human_duration(age)}, "
                                            "which pauses that watchdog routine"})

        nothing_running = not working and not live_free
        if stall_items:
            verdict = "STALLED"
        elif not nothing_running:
            verdict = "WORKING"
        elif waiting:
            verdict = "WAITING_ON_USER"
        else:
            verdict = "IDLE"

        return {"now": now, "verdict": verdict, "nothing_running": nothing_running, "results": results,
                "working": working, "waiting": waiting, "stall_items": stall_items, "dependents": dependents,
                "failed": failed, "live_free": live_free, "last_activity": max(finished) if finished else None,
                "read_errors": self.read_errors}


# ------------------------------------------------------------- output ------
def waiting_keys(report: dict) -> dict[str, datetime | None]:
    keys = {}
    for r in report["waiting"]:
        for a in r["asks"]:
            keys[f"{r['issue'].get('identifier')}:{a['key']}"] = a.get("since")
    return keys


def holds_up(report: dict, issue_ids: list[str]) -> str:
    deps: set[str] = set()
    for iid in issue_ids:
        deps |= report["dependents"].get(iid, set())
    issues = sorted((report["results"][d]["issue"] for d in deps if d in report["results"]),
                    key=lambda i: i.get("issueNumber") or 0)
    if not issues:
        return ""
    shown = ", ".join(link(i) for i in issues[:6])
    more = f" and {len(issues) - 6} more" if len(issues) > 6 else ""
    return f" Holds up {len(issues)} task{'s' if len(issues) != 1 else ''}: {shown}{more}."


def group_keys(g: dict) -> set[str]:
    return {f"{r['issue'].get('identifier')}:{a['key']}" for r in g["items"] for a in r["asks"]}


def render_digest(report: dict, mode: str, new_keys: set[str] | None = None) -> str:
    now, waiting = report["now"], report["waiting"]
    n_issues = len(waiting)
    new_keys = set(new_keys or ())
    n_new = len({k.split(":")[0] for k in new_keys})
    if mode == "hourly" and report["nothing_running"] and new_keys and n_new < n_issues:
        head = (f"## Watchdog: work has stopped. {n_new} new task{'s' if n_new != 1 else ''} need{'s' if n_new == 1 else ''} you "
                f"({n_issues} waiting in total)")
        lead = f"No agent is running. Last agent activity: {ist(report['last_activity'])}."
    elif report["nothing_running"]:
        head = f"## Watchdog: work has stopped. {n_issues} task{'s' if n_issues != 1 else ''} need{'s' if n_issues == 1 else ''} you"
        lead = (f"No agent is running. Last agent activity: {ist(report['last_activity'])}. Nothing is paused: "
                "each open task is waiting on you, directly or through the tasks it depends on.")
    else:
        head = f"## Watchdog daily digest: {n_issues} task{'s' if n_issues != 1 else ''} still need{'s' if n_issues == 1 else ''} you"
        names = sorted({(r['issue'].get('identifier') or '') for r in report["working"]})
        lead = "Work is moving on " + ", ".join(f"[{x}](/JAY/issues/{x})" for x in names if x) + "." if names else "Some work is moving."

    groups: list[dict] = []
    approvals = [r for r in waiting if all(a["type"] == "approval" for a in r["asks"])]
    if len(approvals) >= 3:
        groups.append({"kind": "approvals", "items": approvals})
    for r in waiting:
        if not (len(approvals) >= 3 and r in approvals):
            groups.append({"kind": "single", "items": [r]})

    def weight(g: dict) -> tuple:
        deps = set()
        for r in g["items"]:
            deps |= report["dependents"].get(r["issue"]["id"], set())
        since = min((a["since"] for r in g["items"] for a in r["asks"] if a.get("since")), default=now)
        return (-len(deps), since)

    groups.sort(key=weight)
    notes = load_notes()
    old_groups: list[dict] = []
    if mode == "hourly" and new_keys:
        fresh = [g for g in groups if group_keys(g) & new_keys]
        old_groups = [g for g in groups if g not in fresh]
        groups = fresh or groups
        old_groups = old_groups if fresh else []
    lines = [head, "", lead, "", ("**New since my last list**" if old_groups else "**Waiting on you**") + ", most important first:"]
    for n, g in enumerate(groups, 1):
        ids = [r["issue"]["id"] for r in g["items"]]
        if g["kind"] == "approvals":
            lines.append(f"{n}. **{len(g['items'])} tasks at your approval stage**: approve or request changes on each.{holds_up(report, ids)}")
            for r in sorted(g["items"], key=lambda r: r["issue"].get("issueNumber") or 0):
                lines.append(f"   - {link(r['issue'])} {short_title(r['issue'])}")
            continue
        r = g["items"][0]
        i = r["issue"]
        other = "" if i.get("projectId") == STUDIO_PROJECT else " *(other project)*"
        cards = [a for a in r["asks"] if a["type"] == "card"]
        rest = [a for a in r["asks"] if a["type"] != "card"]
        parts = []
        if cards:
            parts.append(("answer the card " if len(cards) == 1 else f"answer {len(cards)} cards: ")
                         + "; ".join(f"\"{a['text']}\"" for a in cards))
        parts += [notes.get(f"{i.get('identifier')}:{a['type']}", a["text"]) for a in rest]
        since = min((a["since"] for a in r["asks"] if a.get("since")), default=None)
        lines.append(f"{n}. {link(i)} {short_title(i)}{other}: {linkify('; '.join(parts))}. "
                     f"Waiting since {ist(since)}.{holds_up(report, ids)}")

    if old_groups:
        refs = []
        for g in old_groups:
            if g["kind"] == "approvals":
                ids = sorted((r["issue"] for r in g["items"]), key=lambda i: i.get("issueNumber") or 0)
                refs.append(f"{len(ids)} approvals ({link(ids[0])} to {link(ids[-1])})")
            else:
                refs.append(link(g["items"][0]["issue"]))
        lines += ["", "**Still waiting from my last list:** " + ", ".join(refs) + "."]

    user_side = [s for s in report["stall_items"] if s["code"] in ("agent", "hung_run")]
    agent_side = [s for s in report["stall_items"] if s["code"] not in ("agent", "hung_run")]
    if user_side:
        lines += ["", "**Agent problems only you can fix:**"]
        lines += [f"- {s['text']}" for s in user_side]
    if agent_side:
        lines += ["", "**Stuck on the agents' side** (the watchdog is handling these):"]
        for s in agent_side:
            lines.append(f"- {link(s['issue']) + ' ' if s['issue'] else ''}{s['text']}")
    lines += ["", "_Posted by the studio watchdog. It writes again only when something new needs you, "
                  "with at most one reminder a day for items still open._"]
    return "\n".join(lines)


def render_console(report: dict) -> str:
    out = [f"WATCHDOG {ist(report['now'])}  verdict={report['verdict']}  nothing_running={report['nothing_running']}",
           f"last agent activity: {ist(report['last_activity'])}"]
    for label, rows in (("WORKING", report["working"]), ("WAITING ON USER", report["waiting"])):
        out.append(f"\n{label} ({len(rows)})")
        for r in rows:
            asks = "; ".join(a["text"] for a in r["asks"])
            out.append(f"  {r['issue'].get('identifier')}  {r['issue'].get('status')}  {short_title(r['issue'], 60)}"
                       + (f"  -> {asks}" if asks else ""))
    deps = [r for r in report["results"].values() if r["state"] == "waiting_dep"]
    out.append(f"\nWAITING ON OTHER TASKS ({len(deps)})")
    for r in deps:
        roots = ", ".join(report["results"][x]["issue"].get("identifier") or x[:8] for x in r.get("roots", []) if x in report["results"])
        out.append(f"  {r['issue'].get('identifier')}  held up by: {roots}")
    if report["live_free"]:
        out.append(f"\nAGENT RUNS WITHOUT A TASK: {len(report['live_free'])}")
    if report["failed"]:
        out.append(f"\nFAILED RUNS IN LAST {FAILED_LOOKBACK_H} H ({len(report['failed'])})")
        for r in report["failed"][:10]:
            out.append(f"  {r.get('id', '')[:8]} {r.get('status')} {r.get('errorCode') or ''} issue={str(r.get('issueId'))[:8]}")
    if report["read_errors"]:
        out.append(f"\nREAD ERRORS (coverage is partial): {len(report['read_errors'])}")
        out += [f"  {e}" for e in report["read_errors"][:10]]
    return "\n".join(out)


FIXES = {
    "answer_not_picked_up": "comment on the task telling its owner what the answer means for them (a comment wakes the owner). "
                            "If the owner is the CEO, create a todo task for the CEO named 'Unstick <ID>: <reason>' instead.",
    "stale_wake": "same as an unpicked answer: comment to wake the owner, or a CEO todo task if the owner is the CEO.",
    "no_run": "comment on the task to wake its owner with the next step; CEO-owned: create a CEO todo task.",
    "review_idle": "comment on the task to wake the reviewer named in the finding.",
    "blockers_done": "comment on the task to wake its owner; its blockers are finished.",
    "blocked_on_cancelled": "comment asking the owner to remove or replace the cancelled blocker.",
    "blocked_no_path": "comment asking the owner what it is waiting for; it must set a real blocker or a question card.",
    "unblock_owner": "comment to wake the named owner; if the action needs the user, tell the user on JAY-13.",
    "review_no_path": "comment asking the owner to set a reviewer or a question card.",
    "no_owner": "assign the task to the right agent.",
    "agent": "tell the user on JAY-13; only the user can resume an agent or raise a budget.",
    "hung_run": "tell the user on JAY-13; do not cancel runs from the watchdog.",
    "watchdog_open": "mark that watchdog run issue done with a one-line note; if this keeps happening, tell the user on JAY-13.",
}


# -------------------------------------------------------------- state ------
def load_state(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(path: str, state: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)
    os.replace(tmp, path)


# --------------------------------------------------------------- main ------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["hourly", "digest"], default="hourly")
    ap.add_argument("--notify", action="store_true", help="post the 'waiting on you' digest when the rules say so")
    ap.add_argument("--notify-issue", default="JAY-13")
    ap.add_argument("--close-run-issue", action="store_true", help="mark this watchdog run issue done when nothing needs judgment")
    ap.add_argument("--ack-stalled", action="store_true", help="record the current stuck items as handled")
    ap.add_argument("--mark-notified", action="store_true", help="record the current waiting list as already told to the user")
    ap.add_argument("--print-digest", action="store_true", help="print the digest text without posting it")
    ap.add_argument("--ignore-run", action="append", default=[])
    ap.add_argument("--state", default=os.path.join(HERE, "state.json"))
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    api = Api()
    now = datetime.now(timezone.utc)
    state = load_state(args.state)
    ignore = set(args.ignore_run)
    if os.environ.get("PAPERCLIP_RUN_ID"):
        ignore.add(os.environ["PAPERCLIP_RUN_ID"])
    try:
        report = Watchdog(api, os.environ["PAPERCLIP_COMPANY_ID"], ignore, now).run()
    except Exception as e:
        state["check_failures"] = int(state.get("check_failures", 0)) + 1
        state["last_check_at"] = now.isoformat()
        save_state(args.state, state)
        print(f"CHECK FAILED ({state['check_failures']} in a row): {e}")
        return 1
    state["check_failures"] = 0

    print(render_console(report))

    # Stuck items: new ones (not yet handled) need judgment.
    acked: dict = state.get("stalled_acked", {})
    current_stall_keys = {s["key"] for s in report["stall_items"]}
    acked = {k: v for k, v in acked.items() if k in current_stall_keys}  # forget resolved ones
    if args.ack_stalled:
        for k in current_stall_keys:
            acked.setdefault(k, now.isoformat())
    new_stalls = [s for s in report["stall_items"] if s["key"] not in acked]
    state["stalled_acked"] = acked

    if new_stalls:
        print(f"\nNEEDS JUDGMENT ({len(new_stalls)} new stuck item{'s' if len(new_stalls) != 1 else ''})")
        agents = {a["id"]: a.get("name") for a in as_list(api.get(f"/api/companies/{os.environ['PAPERCLIP_COMPANY_ID']}/agents"), "agents")}
        for s in new_stalls:
            i = s["issue"]
            owner = (agents.get(i.get("assigneeAgentId")) or "unknown agent") if i and i.get("assigneeAgentId") else \
                ("the user" if i and i.get("assigneeUserId") else "nobody")
            ret = ((i or {}).get("executionState") or {}).get("returnAssignee") or {}
            if owner == "the user" and ret.get("agentId"):
                owner += f"; the agent to wake is {agents.get(ret['agentId']) or ret['agentId']} (id {ret['agentId']})"
            where = f"{i.get('identifier')} ({i.get('status')}, owner {owner}, id {i.get('id')})" if i else "company"
            print(f"  - [{s['key']}] {where}: {s['text']}\n      fix: {FIXES.get(s['code'], 'use judgment')}")
        print("  When handled, re-run with --ack-stalled (add --close-run-issue to close this run issue).")

    # The user-facing digest.
    keys_now = waiting_keys(report)
    notified = state.get("notified", {})
    told = set(notified.get("items", []))
    told &= set(keys_now)  # forget answered items
    new_items = set(keys_now) - told
    last_at = ts(notified.get("at"))
    longest_wait = max((minutes_since(s, now) or 0 for s in keys_now.values() if s), default=0)
    if args.mode == "hourly":
        should_notify = bool(keys_now) and report["nothing_running"] and bool(new_items)
    else:
        stale_notice = last_at is None or minutes_since(last_at, now) >= REMIND_AFTER_H * 60
        should_notify = bool(keys_now) and longest_wait >= MIN_WAIT_FOR_REMINDER_MIN and (bool(new_items) or stale_notice)
    digest = render_digest(report, args.mode, new_items if told else set()) if keys_now else ""
    if args.print_digest and digest:
        print("\n----- DIGEST -----\n" + digest + "\n----- END DIGEST -----")

    notify_failed = False
    notified_now = False
    if args.mark_notified and keys_now:
        notified = {"at": now.isoformat(), "items": sorted(keys_now)}
        notified_now = True
    elif args.notify and should_notify:
        status, data = api.call("POST", f"/api/issues/{args.notify_issue}/comments", {"body": digest})
        if 200 <= status < 300 and isinstance(data, dict) and data.get("id"):
            notified = {"at": now.isoformat(), "items": sorted(keys_now), "commentId": data["id"]}
            notified_now = True
            print(f"\nNOTIFIED: posted the digest on {args.notify_issue} (comment {data['id']}).")
        else:
            notify_failed = True
            print(f"\nNOTIFY FAILED: HTTP {status} {str(data)[:200]}. Post the digest above yourself "
                  f"(re-run with --print-digest), then run with --mark-notified.")
    else:
        notified = {**notified, "items": sorted(told)}
        if not args.notify:
            reason = "report only (no --notify)"
        elif not keys_now:
            reason = "nothing waits on the user"
        elif args.mode == "hourly" and not report["nothing_running"]:
            reason = "work is still running"
        elif args.mode == "digest" and longest_wait < MIN_WAIT_FOR_REMINDER_MIN:
            reason = "nothing has waited long enough for a reminder"
        else:
            reason = "the user was already told about every waiting item"
        print(f"\nNOT NOTIFIED: {reason}.")
    state["notified"] = notified
    state.update({"last_check_at": now.isoformat(), "last_verdict": report["verdict"], "last_mode": args.mode})
    save_state(args.state, state)

    needs_judgment = bool(new_stalls) or notify_failed
    exit_code = 2 if needs_judgment else 0

    if args.close_run_issue and not needs_judgment:
        task_id = os.environ.get("PAPERCLIP_TASK_ID")
        run_issue = api.get(f"/api/issues/{task_id}") if task_id else None
        if not run_issue or not is_watchdog_issue(run_issue):
            print("CLOSE SKIPPED: this run's task is not a watchdog run issue.")
        else:
            note = (f"Watchdog check {ist(now)}: {report['verdict'].replace('_', ' ').lower()}; "
                    f"{len(report['working'])} working, {len(report['waiting'])} waiting on the user, "
                    f"{len(report['stall_items'])} stuck; "
                    + ("posted a digest on " + args.notify_issue if notified_now and not args.mark_notified else "no notice needed") + ".")
            status, data = api.call("PATCH", f"/api/issues/{task_id}", {"status": "done", "comment": note})
            ok = 200 <= status < 300 and isinstance(data, dict) and data.get("status") == "done"
            print(("CLOSED: " if ok else f"CLOSE FAILED (HTTP {status}): ") + note)
            if not ok:
                exit_code = 2
    print(f"\nRESULT verdict={report['verdict']} exit={exit_code}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
