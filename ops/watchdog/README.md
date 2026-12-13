# Studio watchdog

Answers one question on a schedule: **is work flowing, waiting on the user, or stuck?**
It covers every open task in the company, not only the studio.

Created 30 Nov 2026 on [JAY-13](/JAY/issues/JAY-13) after the user found all work stopped with no notice.

## What runs it

Two Paperclip routines, both assigned to the CEO, in project `youtube_channels`:

| Routine | Schedule (IST) | Fires when | Script mode |
|---|---|---|---|
| Studio watchdog: hourly stall check | every hour, on the hour | only if something happened in the company since its last check (activity gate). A quiet company costs nothing. | `--mode hourly` |
| Studio watchdog: twice-daily digest | 09:30 and 18:30 | always. A backstop for runs that hang silently, and for reminders | `--mode digest` |

Each firing creates a run issue titled `Studio watchdog…`, and the CEO handles it. The CEO runs
`studio_watchdog.py`, acts on the result, and closes the issue. Concurrency is `skip_if_active`, so
a run issue left open pauses that routine; the other routine reports it (`watchdog_open`).

## What it checks (`studio_watchdog.py`)

For every open task it decides one state:

- **working**: an agent run is live on it, a wake-up is queued (under 2 h old), or a check is scheduled.
- **waiting on the user**: a question card is pending, the user is the current approver, the task is assigned
  to the user, an unblock step needs a human, or a chat that other tasks depend on is waiting for a reply.
- **waiting on other tasks**: blocked by open tasks. It follows the chain to the task actually holding things up.
- **stuck**, which needs the CEO's judgment:
  - `answer_not_picked_up`: the user answered a card more than 15 min ago, and no run on that task started since.
  - `stale_wake`: a queued wake-up older than 2 h never ran.
  - `no_run`: todo or in progress for 15+ min, and its agent isn't running.
  - `review_idle`: an agent reviewer was due 15+ min ago and hasn't started.
  - `blockers_done`: every blocker is done, but the task is still blocked.
  - `blocked_on_cancelled`: blocked by a cancelled task, which never counts as resolved.
  - `blocked_no_path`: marked blocked with no blocker and no pending question.
  - `review_no_path`: in review with nobody and nothing to wake it.
  - `no_owner`: open with no assignee.
  - `unblock_owner`: waiting on an agent's own unblock step.
  - Plus company-wide problems:
    - `agent`: an agent is paused, in error, or at 80%+ of its monthly budget;
    - `hung_run`: a live run has been silent for 45+ min;
    - `watchdog_open`: a watchdog run issue has been open for 2+ h.

Thresholds are constants at the top of the script.

## When it tells the user

It posts one comment on [JAY-13](/JAY/issues/JAY-13): a list of what waits on the user, ordered by how many
tasks each item holds up.

- **Hourly mode:** only when **no agent is running** and the list contains something the user hasn't been
  told about yet. Answering items makes the list shorter, and that never triggers a new post.
- **Digest mode:** when items have waited 2+ h and either something is new or the last post was 20+ h ago.
  So it sends at most one reminder a day.

`state.json` remembers what was already said, and which stuck items were already handled.
`notes.json` overrides the wording of specific items, for example "don't approve [JAY-17](/JAY/issues/JAY-17) yet".

## Exit codes and what the CEO does

- `0`: nothing needs judgment. Any notice was posted, and the run issue was closed by `--close-run-issue`.
- `2`: there are new stuck items, or the notice failed to post. Handle each item using its `fix:` line, then
  re-run with `--ack-stalled`:
  - **another agent's task:** comment on it to wake its owner. If the comment is refused, create a todo task
    for that agent instead.
  - **a CEO-owned task:** create a CEO todo task named `Unstick <ID>: <reason>`. Don't do the work inside the
    watchdog run.
  - **agent, budget or hung-run problems:** tell the user on JAY-13. Only the user can fix those.
- `1`: the check itself failed. Note the error on the run issue and close it. After 3 failures in a row,
  tell the user.

The watchdog never answers cards, approves stages, cancels runs or does anyone's task work.

## Run it by hand

From any CEO run, since it needs the run's `PAPERCLIP_*` environment:

```
python "D:/youtube_channel/ops/watchdog/studio_watchdog.py" --print-digest     # report only
```

## Cost

About $0.10–0.20 of CEO time per check, based on light CEO runs on 29 Nov 2026. That's roughly $1–3 on a
busy day and under $1 on a quiet one. To make it cheaper:

- **Pause a routine:** `PATCH /api/routines/{id}` with `{"status":"paused"}`, or use the Routines page.
- **Check less often:** change its cron, for example to every 2 hours.
