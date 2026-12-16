# Measurement, experiments, revenue

Working out why a number moved is in `diagnosis.md`.

## Metrics

Definitions follow Roblox's dashboards. Compare with your own past first, then with Roblox's "similar games" percentiles shown there. There is no universal good number: a short horror game and an idle collector differ for good reasons.

| Group | Metric | Says | Does not say |
|---|---|---|---|
| Acquisition | impressions, play-through rate | tile appeal to that audience | game quality |
| | early exits (first 1-3 min) | promise against reality, load time | which one |
| Engagement | session time, playtime per user | depth per visit | whether time was enjoyable |
| | co-play days | social pull | |
| Retention | D1, D7, D30 | share of *new* players back on that day | veterans' health |
| | play days per user | habit across everyone | |
| Monetisation | payer conversion | share of *daily* users who buy that day | share who ever buy |
| | ARPPU | spend per payer that day | spread; a few large buyers can make it |
| | ARPDAU | conversion × ARPPU | profit |
| | by product: views, prompts, purchases, repeats | where interest stops | |
| Health | errors, purchase failures, frame rate, memory by device | hidden causes of every number above | |

Robux spent, Robux earned, cash value and profit are four numbers (`platform.md`). Say which one you mean.

## What to log

Start from questions. An event with no question attached is noise. Usually enough at launch:

| Question | Event | Call |
|---|---|---|
| Where do newcomers stop? | 5-8 onboarding steps | `LogOnboardingFunnelStepEvent` |
| Does pacing match the plan? | stage reached, value = active minutes | `LogCustomEvent` |
| Do balances inflate? | every source and sink | `LogEconomyEvent` (`IAP` for Robux packs) |
| Where does buying stop? | store opened, offer viewed, prompt, granted | `LogFunnelStepEvent`, one session id per store visit |
| Is the verb satisfying? | attempts and outcomes, batched | `LogCustomEvent` |
| Did the event work? | reward reached, value = event minutes | `LogCustomEvent` |

Rules for programming:

- Server only, after the action succeeded and saved. Client-reported steps (store opened) are checked for plausibility and rate.
- `PascalCase` names for custom events, one name with fields rather than many names. Fields are a small fixed set (`stage`, `sku`, `placement`), at most three.
- Batch frequent things (laps, clicks) per minute. Stay inside the request limit.
- Studio sends nothing: test with a logging stub, confirm in a private published place, allow a day for the dashboard.
- Do not change event meaning mid-experiment.
- Never log names, chat, exact age, or anything identifying. No outside trackers. Roblox's aggregate dashboards answer these questions.

## Experiments

Use Roblox's built-in experiments (Configs). Facts read 2026-12-16: up to two variants and a control for in-game tests; 14 to 60 days; nothing can be edited once scheduled; **payer conversion, revenue per user and playtime are counted per enrolled player over the whole test, not per day**. Up to three of your own logged events can be metrics, so log them first.

Write this before starting; the spec has the fields:

- Hypothesis with a reason, one config key, one control, normally one variant.
- One primary metric that decides; secondary ones explain; guardrails can veto, always including a retention or playtime measure.
- Players: `liveops.py sample --base 0.05 --lift 0.2 --daily 400`. The base is the share of *enrolled players who buy at least once during the test*, usually higher than daily conversion. Example: 2.0 % → 2.4 % needs about 21,000 players **per group**; a second variant raises that to about 25,600, because two chances to win need a stricter line. Halving the effect needs four times the players. Roblox's own minimum detectable effect wins over this estimate.
- Who: new players for first-session changes, everyone for store changes. Never enrol people who cannot meet the change; they only blur it.
- People in one round are not independent: fifty players in five lobbies are closer to five observations than to fifty. Split by player only for what others cannot see; otherwise count lobbies.
- When: whole weeks, no update, event, holiday start, ad burst or Managed Pricing test on the same products. Two tests at once only if they cannot touch the same decision.
- Decision rule for better, worse and no clear difference, written down now. "No clear difference" keeps the simpler or kinder version.

Do not stop when it looks good on day three: early leads are mostly chance. Stopping for harm is different. Check the first day for errors and collapsing playtime, then leave it. Do not slice by device, age and country until something wins; a surprising slice is the next hypothesis.

### Too few players to test

`sample --base 0.05 --players 2000` says what is visible: about +60 % or nothing. Most new games are here. Use, in this order:

| Way | Good for | Honest limit |
|---|---|---|
| Watch five newcomers, silent, on phones | confusion, missed offers, dull minutes | why, not how many |
| Fix what is plainly wrong, behind a flag | errors, unclear words, unreachable buttons | no measured effect |
| Measure nearer the change | opened the bench, tried on, reached goal 2: high base rates need far fewer players | a step, not money or return |
| Week before / week after, same weekdays, plus one number the change cannot move | large effects | season, traffic, luck |
| On, off, on again | store order, hints, event rules | memory of the first version |
| Ask ten regulars to choose between two pictures | looks, names | taste of fans |

`liveops.py compare --a 12/300 --b 19/310` gives the plausible range for two small groups. When it contains zero, say "cannot tell", never "no effect" and never "promising".

**Not allowed:** testing pressure, hidden odds or confusing copy; worse treatment for children; selecting heavy spenders for higher prices or extra prompts; making the free game worse to see who pays.

## Revenue scenarios

Once-only products run dry: each player buys once, so their income follows the number of **new** eligible players, not daily players. Give them a short `days` or a falling rate, and let repeats and new looks carry the later months.

`liveops.py revenue scenarios.json` keeps these apart: **players spend** → **you earn** (after Roblox's share) plus Creator Rewards → **worth in cash** (DevEx rate, minimum, account must qualify) → **left after costs** (ads, development, running). Roblox's share is never your income, and cash worth is not profit.

Spending can be entered one of three ways; do a second way as a cross-check:

| Way | Good when |
|---|---|
| conversion × spend per paying day | you have a dashboard |
| product mix: purchases per 1,000 daily players for each product | you want to see what the portfolio must do |
| Robux per hour played | no data at all: one small disclosed game saw about 2.3 (`journeys.md`) |

Read the bottom first: which input moves the result most, and is it a guess? That is the next thing to measure. Use three wide scenarios for questions ("could this ever cover the ad budget?", "how many players would two weeks of work need?"), never as a forecast. Vary a pessimistic one until it hurts. With cautious guesses a new player is worth about a cent or less in the first month, so paid traffic buys learning, not profit.
