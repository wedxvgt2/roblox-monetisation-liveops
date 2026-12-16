# Live operations

## Reasons to come back

Find the reason the game already gives, then strengthen it. Ask what a player would tell a friend they are going back for.

| Healthy | Works when | Pressure version to refuse |
|---|---|---|
| Unfinished goal I chose | collection, building, mastery | progress that decays |
| Something grew while I was away | farms, tracks, offline income with a cap | loss or theft while offline without defence |
| Friends are there | co-op, social | forced invites, rewards per recruit |
| New thing to try | regular content | constant novelty hiding a thin loop |
| I want to beat that | skill, runs | unwinnable without paying |
| Shared moment | events | one hour only, miss it and lose it |

If people are leaving, find the cause in `diagnosis.md` first; each has its own answer, and rewards are rarely it. Daily rewards, streaks, quests, rebirths, season passes, rotating shops and notifications are tools for particular gaps, not requirements. Before adding one, finish the sentence "players who like X currently stop because Y, and this fixes Y". If you use a daily reward, let it count days played, not days in a row. A returning player should find a short "what's new", their things intact, and a goal they can reach today.

## Update patterns

Invent candidates with `invent.md` (sections 5 and 6), then use this table to check what each costs.

| Pattern | Player gets | Suits | Assets and systems | Economy | Reuse | Lasts | Main risk |
|---|---|---|---|---|---|---|---|
| **Variants** (colours, finishes) | fresh goal for owned things | collections, skins | textures | light if cosmetic | high | days | filler if overused |
| **Display goals** | purpose for what they own | collections, plots | tracker, small UI | none if cosmetic | high | 1-2 weeks | chores |
| **New items in old places** | reason to revisit | collection, loot | models | dilutes old odds: recheck | high | 1-2 weeks | rare items flood or vanish |
| **Equipment step** | a tool that plays differently | upgrade ladders | model, animation, code | strong | medium | weeks | old tools become junk |
| **New stage or zone** | next place | ladders, exploration | map, models, audio | strong, simulate | medium | weeks for finishers only | nothing for new players |
| **New activity** | second thing to do with the collection | mature loop | systems, UI, map | medium | low | months if good | splits players; scope |
| **Rule twist** | familiar play under one new rule | rounds, horror, obby | small code | none | high | days to weeks | unfair combinations |
| **Content pack** (tells, levels, puzzles) | surprise | knowledge and level games | props, data | none | high with a data table | depends on consumption | volume over quality |
| **Seasonal event** | shared moment | any stable game | theme art, goal, shop | contain it | yearly | 1-3 weeks | debt, burnout |
| **Community goal or vote** | influence | active community | counter, little art | none | high | a week | empty servers cannot reach goals |
| **Quality of life** | less friction | always | code, UI | check it removes no sink | - | permanent | invisible: say it |
| **Collaboration** | recognition | established games | licence, art | cosmetic | low | event | rights and dependency |

## Size classes

Class follows from what must be built, and the checker compares the two:

| Class | Contains |
|---|---|
| Maintenance | fixes, tuning, clarity |
| Lightweight | data, recolours, goals on existing systems |
| Standard | new models, one stage, or one new system |
| Seasonal | any time-limited event |
| Major | two or more new systems, or a system and a map |

Do not attach development time without the team's own record. After each update, note planned against actual and use that.

**What generation does not cover.** Count every row for each update; the checker reads `work` in these kinds of hours.

| Kind | Includes |
|---|---|
| make | models, textures, rigs and attachments, sound, icons, code, data rows |
| review | looking at every asset in the game's light and size, rejecting, style match |
| integrate | pivots, collisions, streaming, names, config, flags |
| balance | `econsim` and `offers` runs, odds with the new items in the pool |
| test | cheap phone, full server, purchase and save paths, old saves, what worked last week |
| release | copy, thumbnail, event page, staged switch-on, two days of watching |

**Cheap to repeat, by design:** data-driven items and goals · one event shell (flag, window, balance, shop, conversion) re-themed each time · visible locked gates planned at launch so a new stage needs no map rework · naming rules so generated assets drop in. With AI-assisted production, models are rarely the bottleneck; review, phone performance, balance and testing are. Plan those first ("Cadence and capacity" below).

## Launch and roadmap

**Games that do not run out** (rounds, sport, social, creative): there is no day on which content ends, so leave `horizon_day` out and write in `content_horizon` what goes stale first: the maps seen, the situations understood, the people known. Estimate it: with `N` maps drawn evenly, `n` rounds show about `N·(1-(1-1/N)^n)` of them. Then watch choices, not completion: when regulars do the same thing in every round, add a new decision.

**Enough for launch:** the loop is fun on the tenth repeat; a typical player's content outlasts your realistic time to the first content update; saves and purchases are tested; the first funnel is logged. Compare the horizon from the economy specialist (typical, efficient, and pass owner) with your update date. If buyers run out first, reduce what passes skip or add content before launch.

| Horizon | Work on | Decide with |
|---|---|---|
| Launch | access, errors, purchases, first ten minutes | logs, funnel |
| First week | the largest early drop; no new features | step conversion, playtests |
| First month | the thinnest stretch for people who stay; next stage only if enough reach the end | milestone times against simulation |
| First three months | one event; one larger bet on a second activity | week-after comparison, what players repeat |
| Longer | a repeatable mix with room to rest | trend over several updates, team record |

These are horizons, not deadlines. Put a **trigger** on each update ("a tenth of weekly players own the last zone"), and reorder when data disagrees.

**Cadence.** Choose the fastest rhythm that players notice and that review and testing can hold for three months. Weekly is common among leading collection games; it is neither required nor proof of anything (`evidence.md`). Slow down when quality or players' catch-up suffers, speed up when the content is eaten faster and people ask. A missed promised date costs more than a slower promise.

### Cadence and capacity

Agents can make a set of models, code and icons in hours. They do not remove the person who decides whether it is good, the phone test, the balance run or the purchase test. So do not plan from what a small human team could build, and do not plan from generation speed either: plan from the slowest of these.

| Step | Question | Source |
|---|---|---|
| 1. Demand | When do typical, efficient and paying players run out, and what do they repeat? | `offers`, then `MachineUnlocked`-style events |
| 2. Value | Would a player notice this and be glad? If not, ship nothing | comments, playtests, use of the last update |
| 3. Capacity | Hours a week to make, review and test, separately | record of real updates; guess only until two exist |
| 4. Reuse | What already exists as data, shell or variant? | `systems.reuse` |
| 5. Risk | Does it touch saves, purchases, trading or movement? Then a rehearsal and no other change that week | programming |

Put step 3 in `meta.capacity` and `week` plus `work` on each update. `check` then shows which kind of hour runs out first, flags generated assets with no review or test time, and compares the next stage's week with `meta.horizon_day`.

| Update | Usual need | Reasonable rhythm once measured |
|---|---|---|
| Fix, balance, quality of life | a report or a number | as needed; purchase and save bugs the same day |
| Small content (items, goals, finishes) | players still use the last drop | weekly if review keeps up |
| Progression stage | before typical players finish the last one | from simulation, often 2 to 4 weeks |
| Event | core game stable | every 4 to 8 weeks, with quiet weeks between |
| New mechanic | an event or prototype people repeated | few a year; prove it small first |

**Build ahead.** Agent output makes a buffer cheap: have the first stage and the first goal set finished, reviewed and switched off before launch, then release by trigger. Two finished updates in hand beat a weekly promise. If the buffer empties, slow down; do not skip review.

**Skip a week** when the last update is not yet used, the week-after numbers are not read, or the only idea is more of the same.

**When content runs out,** the answer is more to do, different goals, or a good ending. Raising prices to stretch it makes every new player pay for finishers' boredom.

## Events

Choose between real candidates (`invent.md`, section 6). What suits what:

| Pattern | Suits | Poor fit | Watch |
|---|---|---|---|
| Server goal in co-op | shared spaces, collecting, building | duels, very small servers | scale to players present; nobody carried, nobody blocked |
| Hunt or collection | exploration, collection | one small room | guides in an hour: let the route vary |
| Seasonal place | fishing, exploring, role-play | round games with one lobby | newcomers need a way in; leave something behind |
| New rule for the verb | rounds, horror, skill, sports | story games | test odd combinations; give it an off switch |
| Community milestone | games with steady visitors | tiny or new games | set the target from last month's data; reveal steps on the way |
| Special way to get one thing | collection, pets, cars | games without chase | earned through play, returns later |
| Themed steps | any game with upgrades | short games | parallel to normal progress, never above it |
| World changed for a week | hubs, social, sandbox | competitive maps | phones; normal world still reachable |

Decide in this order: what do players do together that is different → who can join and how late → what is kept → how it ends. Then theme it.

Required answers (the spec fields):

- **Objective** and one hypothesis.
- **Play:** a change in what people do, not only a currency on top.
- **Eligibility:** open to new players. If it needs progress, give newcomers a version.
- **Normal progress:** continues during the event. Best when ordinary play also earns the event reward.
- **Time budget:** days a typical player shows up × minutes × share on the event. Core rewards must fit in it; a full set may take longer.
- **Duration:** long enough for two weekends in most cases. State real start and end in the player's local time.
- **Late join:** what someone arriving in the last days can still finish.
- **Currency:** skip it if finishing rounds can pay directly. Otherwise: earned only, separate, not sold, with fixed-price rewards. If it must be sold, set a refund or conversion rule in advance and show it.
- **Unclaimed rewards:** grace period, or grant automatically.
- **Leftovers:** convert once, at a capped rate, at next join whenever that is.
- **Shop arithmetic:** write `per_minute` and the cost of each reward; `check` compares them with the time budget.
- **Clocks:** one server time. Windows read it, not the device; a round that started in time finishes and pays (`implementation.md`).
- **Return:** say now whether rewards come back. "Never again" is a promise you must keep and rarely helps players.
- **Purchases:** stay owned and usable; what leaves the shop and when is written on the card.
- **After:** what remains in the world, and that the economy is unchanged.

Countdowns show the true end. Extending once for an outage is fair; "extended!" as a habit is a lie.

## Before any update touches the economy

Put the change in `economy.patch` or `economy.sim` and run `offers`, which compares before and after. Then ask:

| Damage | Signal | Safer |
|---|---|---|
| Old equipment useless | earlier stages faster by 15 %+ for new players | new stage above, not stronger below |
| Achievements devalued | index or badge total rises | keep the earned badge, add a new one |
| Multipliers pile up | update boost × pass × event | additive, or one slot for temporary boosts |
| Stages skipped | new source pays more than current income | scale rewards to the player's income |
| Rares flood | event adds luck or rolls | cosmetic event pool |
| Wall for newcomers | difficulty tuned to veterans | tune to the first day, add optional hard mode |
| One more currency | new balance per update | reuse one event balance, emptied each time |
| Next stage far too long | new stage time from simulation, not from the last price × habit | price by intended hours |

Price the next stage from simulated income, not from a habitual multiple of the last price: in the Claw For Plushies example 1.8 times the last unlock gives four and a half more hours and three times gives eight.

## After each update

Compare the week before, the update week and the week after, same weekdays. Look at returning players and play days, not the peak. Record: what was expected, what happened, what else happened that week (holiday, ads, another game's event), keep or change. "Players rose after the event" is not "because of the event": check traffic source and season, and whether last month's regulars came more. Three updates with no effect on the week after mean the problem is not a lack of content.
