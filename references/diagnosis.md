# Diagnosis: what is wrong, and what to do first

## Before any theory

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

## Nine situations

For each: **look** for evidence that separates the causes, **beware** of what fakes it, then the first thing to try and how to judge it. Use the cause you found, not the first in the row.

| Situation | Possible causes | Look | Beware | Try first | Judge by |
|---|---|---|---|---|---|
| **Many join, few return** | tile promises another game; slow start; no goal left after one session; crashes on weak phones | exits under 3 min; onboarding steps; last thing done; returns by source and device | ad and video traffic lowers averages | if early exits: first minute. If a full first session: a goal that spans days, shown before they leave | day 1 of Home and friend traffic, next two cohorts |
| **People stay, few arrive** | no custom or only one thumbnail; tile hides the verb; not eligible for young players; nothing to share | impressions, play-through against similar games, eligibility page | a small loyal group says little about strangers | three thumbnails with different subjects; `growth.md` stages 1-2 | play-through rate, not visits |
| **Shop opened, little bought** | curiosity; nothing useful yet; unclear cards; no Robux; a button hit by accident | time in shop, cards viewed, prompts per view, stage of visitors, instant closes | one person opening it twenty times | ask five players to say what each card does; show fewer, fitting offers | prompts per *visitor* past the first goal |
| **Prompts opened, not completed** | price surprise; not enough Robux; parental limits; accidental taps; failed grants | cancelled against failed, by product and price; purchase errors; tap position | Roblox does not tell you a player's balance | true price on the card; move the button; one cheaper true alternative | completions per prompt, support messages |
| **First purchase fine, none after** | it disappointed; it satisfied everything; nothing new to want; a pass killed the packs | use of the item a week later; what second buyers chose; `offers --matrix` | looks are often bought once, and that is healthy | fix the first product, then one thing for owners | use after a week, returns of buyers against equally active non-buyers |
| **Update spike, then fall** | content eaten in days; reward hunters; event paid better than play | week-after play days of people who were regulars before; time to finish | comparing with the peak instead of the week before | longer use of what exists (second use, display, co-op goal) rather than a bigger drop | regulars' play days two weeks later |
| **Shrinking despite updates** | fewer newcomers; updates serve finishers only; repetition; trust lost; season | new and returning separately; share who touch the update; comments by theme | a platform-wide dip | if newcomers fell: growth. If regulars fell: ask ten who left, stop the calendar for one cycle | direction over four weeks |
| **Long sessions, unhappy players** | waiting or idling; grinding for one goal; fear of missing a reward; server lock-in | active against idle minutes; votes; comments; what happens just before leaving | idle games are long by nature | shorten the dull stretch even if sessions shrink; end streaks and hourly chores | votes, day 7, playtime *active* |
| **Newcomers slower than planned** | unclear next step; simulator assumed a better player; untracked failures; content tuned to veterans | stage times against `econsim` per profile; attempts and success rate; where they stand | experienced players on second accounts | clarify the step, then tell `roblox-economy-design` measured rate and success | median time to stage 2 and 3 |

Two results at once (better sales, worse return) are not a draw. Return wins, because it feeds every later purchase.

## Why people stop, and what matches

A reward answers none of the first eight. Name the cause in a sentence, with what you saw, before choosing.

| Cause | Signs | Matching answer | Tempting, wrong |
|---|---|---|---|
| Weak core | bored within minutes, though they understand | `roblox-game-design`: feel, choice, surprise. Stop selling and adding | login rewards |
| Poor start | do not know what to do, skip text | one action, one goal, shown in the world | longer tutorial |
| No clear goal | "what now?" | next goal visible, one long goal they choose | quest list |
| Too little progress | effort without change | economy handoff: distance between meaningful steps | sell speed |
| Repetition | same minute over and over | new situations for the verb (`invent.md`, section 5) | more numbers |
| Weak reward | finds are not looked at | rewards that do, show or change something | bigger number |
| Nothing left | last stage reached, then gone | next stage, second use of the collection, or a good ending | price rise, forced restart |
| Technical | one device, errors, lag | fix before anything else | compensation gifts |
| Too hard or unfair | quits after the same failure | help after two failures, optional hard mode | paid skip |
| Awkward on phones | phone returns far below computer | controls and layout (`roblox-ui-design`) | - |
| No one to play with | alone on the server | bring friends in, goals that scale to one | forced groups |

## Choosing what to do first

Score each candidate 0 to 3, multiply nothing, and read the rows; a 0 in the first two ends the discussion.

| | 0 | 3 |
|---|---|---|
| Evidence | a feeling | seen in numbers and in watched play |
| Good for someone who never pays | worse | clearly better |
| Reach | a few finishers | everyone in their first session, or all regulars |
| Position | helps after the point where most leave | at the first leak |
| Certainty of cause | several explanations left | others ruled out |
| Cost and risk | saves, economy, weeks | a flag, hours |
| Reversible | takes something away when undone | one switch |

Recommend **one** change, the number expected to move, by when, and what you will conclude if it does not. Keep a short log: date, belief, change, result, what else happened. After three misses, the theory is wrong, not the execution.
