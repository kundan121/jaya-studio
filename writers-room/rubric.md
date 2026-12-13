# Script rubric scorecard v1.0

> [JAY-18](/JAY/issues/JAY-18), 29 Nov 2026. Source: plan §6.1 and §8. It applies to every channel; the anchors below are written for Channel A, and Channels B and C will get their own anchor rows when they launch.

## Pass rule
- Each of the 11 items is scored **0–5**.
- **A script passes with an average ≥ 4.0 and no item below 3.** A score of 0–2 on any item fails the script, whatever the average.
- **Policy safety is a hard gate:** any compliance-checklist "no" means policy safety is 0, so the script fails.
- **Who scores:** the Writer self-scores in the package (§5.3). The Script Reviewer and the Script Advisor each score independently in their review comment, and their scores are the ones that count.
- **Every note cites a rubric item number** (plan §8 rule 4).
- **Storage:** after each review, the Writer appends the reviewers' scores to `writers-room\channel-a\rubric-scores.csv` (one row per reviewer per round), so the Analytics Agent can test which items predict retention.

## Score anchors

| Score | Meaning |
|---|---|
| 5 | Excellent. Nothing to change; could be used as a reference example. |
| 4 | Good. Meets the bar; at most cosmetic notes. |
| 3 | Acceptable. Works, but has a clear weakness worth fixing in a revision. |
| 2 | Weak. Fails the bar in a way viewers will notice. Must be fixed. |
| 1 | Broken. The item barely functions. |
| 0 | Missing, or it breaks a hard rule. |

## The 11 items

| # | Item | Plan rule | What a 5 looks like | What scores ≤ 2 |
|---|---|---|---|---|
| 1 | **Hook** | §6.1 r1 | Frame 1 is mid-action on the most intriguing image, and a scroller stops in < 1 s. The rule card is a corner overlay, not a card. | Starts with set-up, an establishing shot, a title or a calm frame. |
| 2 | **Sound-off clarity** | §6.1 r2 | The desire and the obstacle are clear by 3 s with the sound off. Every beat reads through pose, prop and pictogram. | Any beat needs the sound, or text, to be understood. |
| 3 | **Escalation and pacing** | §6.1 r3 | Something new every 3–5 s. A rule of three, with the third beat the biggest. No dead shot. | A plateau or repetition; a gap over 5 s; the third beat is no bigger. |
| 4 | **Payoff / twist** | §6.1 r5, §6.2 A | The reversal flips the expected winner in a way that is surprising but fair (set up earlier). It ends at the peak. | Predictable, unearned, or with a tail after the peak. |
| 5 | **Loop or cliffhanger** | §6.1 r4, r6 | The last frame flows seamlessly into the first (pose, sound and camera match), and an open loop is planted and paid off. | A hard stop; no loop; a dangling question with no payoff. |
| 6 | **Character truth** | Story Bible §3 | Every action follows the character's behaviour rules (Hollis: 3-step plans that break at step 3; Mosh: one step at a time, greed at the peak, leaves a trace). Signature tics are present. | Someone acts out of character to serve the gag. |
| 7 | **Originality** | §6.4, Story Bible §4.2–4.3 | A fresh situation × outcome × new element; no famous gag echoed; our signature devices used (House column, nobody hits the other). | Reads like a known cartoon's gag; the registry pair repeats. |
| 8 | **Audience fit** | §2, Story Bible §4.6 | Adult premise and stakes (rent, work, dates). 18–34 viewers recognise their own life. Kid counter-signals are met. | Kid-coded in premise, props, sound or packaging. |
| 9 | **Production feasibility** | §4.4, Story Bible §2.5 | Every shot is 2–5 s, has ≤ 2 characters, uses a locked set-up, is `POSE`-flagged where needed, has simple effects and composited graphics. Under ~15 shots for a 45 s Short. | Needs crowds, long fluid simulations, new sets, or freehand character prompts. |
| 10 | **Translation-readiness** | §10 | No dialogue or on-screen words. Pictograms only. Titles translate without losing the joke, and localisation notes are filled in. | Relies on English wordplay or readable text on screen. |
| 11 | **Policy safety** | §6.4, §12, CLAUDE.md | The compliance checklist is all "yes", and nothing is borderline. | Any checklist "no" scores 0 (hard fail). |

## Scorecard (paste into review comments)

```
Rubric (0–5): 1 Hook _ · 2 Sound-off _ · 3 Escalation _ · 4 Payoff _ · 5 Loop _ · 6 Character _ · 7 Originality _ · 8 Audience _ · 9 Feasibility _ · 10 Translation _ · 11 Policy _
Average: _._ · Lowest: _ · Verdict: PASS / FAIL
```

## Revision rounds
- **At most 3 revision rounds per script.** The Writer answers every note: accept it, or reject it with a reason (template §7).
- **If the Advisor disagrees with the Reviewer**, it names the conflict and proposes a resolution.
- **If a script hasn't passed after round 3**, the Advisor writes a short both-sides summary on the task and the user decides.
