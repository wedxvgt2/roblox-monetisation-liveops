# Measurement, diagnosis, experiments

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

## Why did a number move?

Go in order and stop at the first real cause. Skipping to "add a reward" is the usual mistake.

1. **Is it real?** Same weekday, enough players, several days, dashboard complete.
2. **Is it broken?** Errors, failed saves or purchases, load time, one device or region, a Roblox outage.
3. **Who changed?** Traffic source, age group, new against returning. Ads bring weaker cohorts that lower averages without the game getting worse.
4. **Where?** Which funnel step, stage or product.
5. **What changed for them?** Update, event end, price, competitor, school holiday.
6. **Why?** Watch five players in that spot, read comments. Data shows where, people show why.

| Looks like | Often is | Check first |
|---|---|---|
| Low conversion | too few reach the moment an offer makes sense | conversion among players past that stage |
| Low D1 | first ten minutes, wrong audience from the tile | onboarding steps, source |
| D1 fine, D7 weak | middle thins out | stage times, last activity before leaving |
| Spend up, retention down | pushy offers or burnt content | pass owners' horizon |
| ARPPU jump | one or two buyers | purchase count |
| Event peak, then below baseline | event replaced the normal loop | week after, event-only players |

Then rank options:

| Weigh | Prefer |
|---|---|
| Evidence | seen in data and in observed play |
| Player benefit | better for non-buyers too |
| Commercial relevance | affects many, or the step before buying |
| Cost and risk | small, flagged, no economy change |
| Reversibility | can be undone without taking anything away |

Recommend one change, the number expected to move, and when to look.

## Experiments

Use Roblox's built-in experiments (Configs). Write this before starting; the spec has the fields:

- Hypothesis with a reason, one config key, one control and normally one variant.
- One primary metric that decides; secondary to explain; guardrails that can veto, always including a retention or playtime measure.
- Players needed: `liveops.py sample --base --lift`. Example: detecting 2.0 % → 2.4 % daily conversion needs about 21,000 players *per group*. Roblox shows its own minimum detectable effect; that wins.
- 14-60 days, whole weeks, not across an update or event, no Managed Pricing test on the same products.
- Decision rule for better, worse and no clear difference. "No clear difference" keeps the simpler or kinder version.

Do not stop when it looks good on day three. Early harm is the exception: stop on it. Do not slice until something wins.

**Too few players** (most new games): fix obvious things, ship behind a flag, compare weeks honestly, watch people play. Only large effects are visible; say so.

**Not allowed:** testing pressure, hidden odds or confusing copy; worse treatment for children; selecting heavy spenders for higher prices or extra prompts; making the free game worse to see who pays.

## Revenue scenarios

`liveops.py revenue` turns labelled inputs into Robux spent, earned and cash value. Use three wide scenarios, and use them for questions such as "could this cover the ad budget?", never as a forecast. With cautious guesses, cash value per new player in the first month is often a cent or less. Paid acquisition then rarely pays for itself directly: buy just enough plays to learn, and put effort into return and word of mouth.
