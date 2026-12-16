# Claw For Plushies: a collection simulator, start to finish

**Status, 2026-12-16:** proposed, checked and simulated. No player, price or product has been tested. Audience behaviour is assumed.

Play claw machines, win plushies, show the best on shelves that earn tokens, open rarer machines. Concept, economy (spec v9) and simulator come from `roblox-economy-design`; nothing is copied here, only the changes this plan needs. Ages 9-14, phone first.

| File | Holds |
|---|---|
| `monetisation.json` | products, reasons, observed prices, economy patch, rejected offers |
| `liveops.json` | capacity, roadmap, event, events to log, one experiment |
| `offers.txt` | simulator output behind every number below |
| `PlushieProducts.luau` | generated config for programming |

```
python ../../scripts/liveops.py check  monetisation.json liveops.json
python ../../scripts/liveops.py offers monetisation.json liveops.json --days 28 --seeds 12 --milestones machine2,machine3,machine4,machine5,machine6,full_index
```

## The decision that comes first

Comparable games sell currency and luck side by side. Here tokens pay for plays, and tokens buy a Lucky charm that improves the odds. Sell tokens for Robux and every play becomes a paid random item, and the charm a paid odds modifier: exact odds for a young audience, regional restrictions, a surprise for sale.

Two changes remove the problem (`economy_patch`): **plays are free**, and **the charm is earned**, one level per six different plushies. Simulated over 12 seeds, machine 6 opens after 9.8 h instead of 10.2 h, which is within noise. Play costs were under 0.1 % of what players spend. This is our reading of the policy, not a ruling; ask Roblox if in doubt. One open point for programming: whether a grab holds must follow from the player's aim and the claw's shown grip, not from a hidden roll that tokens improve.

## Ten products at launch, nine different offers

| Product | Type | Proposed | Observed elsewhere (16 December 2026) | Job |
|---|---|---|---|---|
| 2x Tokens | pass | 149 | Snipe 149, Throw Food 99, Steal An Egg 299 | main value |
| Night Shift, 2x while away | pass | 39 | Snipe 39, Roll for Cars 39, Throw Food 49 | short sessions |
| Starter Basket: rosette and gingham wrap | once | 49 | Snipe 49, Steal a Brainrot 189 | safe first purchase |
| Parachute Drop | looks | 69 | trails 39, runway effects 29-129 | the second when a prize falls |
| Token Jar, Trunk | repeatable | 79, 149 | money packs 59-199 | slightly short of a goal |
| Bubblegum Wrap, Octopus Claw Wrap | looks | 49, 199 | treadmills and trails 15-299 | the tool they always see |
| Candy Shop Shelves | looks | 99 | base skins 399-699 | whole wall, shown to visitors |
| Backpack Buddy: wear a plushie you won | looks | 79 | no direct match | the collection, carried everywhere |

Later: Patchwork Shelves (99, with the event) and Token Party (59, 50 % more tokens for the whole server for 15 minutes, once there is a two-player machine). Observed prices show what others ask, not what sells.

Two passes are enough: there are two lasting benefits players feel separately. Claw tiers stay earned; the store sells how a claw looks, with the tier still readable.

## Free and paying players

Typical profile (45 minutes a day), 12 seeds, 28 days, active play time:

| | Machine 4 | Machine 5 | Machine 6 | Share of free time | Day |
|---|---|---|---|---|---|
| Free | 72 min | 3.7 h | 9.8 h | 100 % | 14 |
| Night Shift | | | 9.0 h | 91 % | |
| 2x Tokens | | | 5.9 h | 60 % | |
| Both passes | 45 min | 2.0 h | 5.3 h | 53 % | 8 |
| Both, plus a Trunk every hour | | | 4.0 h | 40 % | |
| Token Party, once an hour | | | 9.0 h | 92 % | |

A free player reaches every machine and every plushie. A casual free player (20 minutes a day) opens machine 5 on day 20 and has not reached machine 6 by day 28; with both passes that player gets there on day 25. Nobody competes, so a faster neighbour costs nothing.

| Pack, bought once at its best moment | Pays for | Next machine opens sooner by |
|---|---|---|
| Jar, "60 minutes" | 31 % of machine 4 | 10 min |
| Trunk, "120 minutes" | 26 % of machine 5 | 35 min |

By machine 6 a single pack leaves no measurable trace. Over a long horizon, buyers also leave plushies behind: with 2x Tokens only 9 of 12 simulated players complete the index within 28 days, against 11 of 12 without, because they move on sooner.

**What the simulation changed:**

1. **Shelf Space pass cut.** Only 8 % faster, yet with it all passes together fell to the 50 % floor, and it sold a limit the game sets itself.
2. **Three-hour pack cut to two hours.** With all passes and one an hour, the last machine arrived in 36 % of the free time.
3. **Starter Basket tokens removed.** Even an hour of shelf income at that stage brought machine 3 two minutes closer.
4. **Token Cup cut** (25 Robux, 15 minutes). Bought every five hours it changed nothing at the end and three minutes at its best moment.
5. **Packs never mention minutes.** The card shows the exact amount and the share of the next machine.

**What `--matrix` adds** (10 seeds): buyers of 2x Tokens reach the end sooner, then wait longer (5.2 h becomes 9.6 h), and only 7 in 10 complete the collection, against all free players. At 1.5x both were no better (11.8 h, 7 in 10), so the pass is not the cause: after machine 6 there is nothing new. The answers are Midnight Museum, finished before launch, and a request to the economy specialist: an earned way to finish the last missing plushie. A Jar every five hours also reaches the end no sooner; it is for the evening you are short of machine 4, and the store offers it only there.

Approximate: a purchase lands up to 20 plays late, and "every hour" is an assumed habit. Not simulated: whether anyone buys, aiming skill, trading, gifts, several players at once, looks, the event.

## Why this portfolio and not the others

Three were drafted: *get there sooner* (five answers to one wish), *arcade night with friends* (the warmest, but it needs a machine for two that does not exist yet) and *make it mine*, chosen. Friends come back in week 9. The reasons, the store brief and the review are in `monetisation.json`.

## Roadmap

Weeks count from an assumed launch on 13 February 2027. Triggers win over weeks. Hours are assumptions (a week offers 24 to make, 6 to review, 8 to test) until two updates are measured.

| Week | Update | Kind | Trigger |
|---|---|---|---|
| 1 | First Fixes | fixes, quality of life | three days of logs |
| 1 | Shelf Challenges | 10 goals with owned plushies | players enter the five-hour stretch after machine 5 |
| 2 | Midnight Museum | progression: machine 7, 6 plushies, about 4.5 h more | 5 % of weekly players open machine 6 |
| 3 | Guest Plushies | small: 3 plushies in machines 1-3 | a third of players are still there |
| 5 | The Giant Claw | event, 15 days | stable saves, rehearsal passed |
| 9 | Duo Machine | new mechanic | half of event players play three or more rounds |
| 11 | Toy Box Drop | small, repeatable | room needed, earlier ribbons are worn |

- **Challenges and Museum are finished before launch** and switched off, because the simulation already shows both needs: pass owners finish on day 8, the typical free player on day 14. The other weeks are quiet on purpose.
- **Review is the tightest limit** in week 5 (23.5 of 30 hours), not making (66 of 120).
- **Guest Plushies raise two concerns** in `offers`: half the index comes at 26 instead of 33 minutes. Accepted: three more easy entries do that, and every machine time stays the same.
- **The stretch from machine 5 to 6 stays an economy question.** Challenges give it goals, not progress.

### The Giant Claw

Every catch fills one server meter. When it is full, about every eight minutes, a giant claw comes down and everyone holds or lets go together for 45 seconds to lift one huge capsule. All who took part are paid the same, win or lose, with a little more for a win. It is the game's own verb, made shared, and it tests the Duo Machine before anyone builds it.

Buttons buy four looks at fixed prices. Two take about 85 minutes, inside the 135 a typical player has in the event, and are still possible for someone arriving four days before the end. Buttons are not sold and buy no power. Earning stops at the end, the shop stays a week, leftovers convert once to at most 20 minutes of shelf income. The full specification, with rehearsal steps and stop conditions, is in `liveops.json`.

## Handoffs

- **Economy:** decide on the patch above; it belongs in spec v10. `econsim check` on it finds no defects and one new weak spot: without charm purchases, some players go up to an hour around 2.5 h with nothing to buy or find. That needs a small purchase or goal there. Look at the stretch between machines 5 and 6 too.
- **Programming:** `PlushieProducts.luau`; rules P1-P20 and receipt storage in `../../references/implementation.md`. Special cases: quoted pack amounts (P12), party minutes after shutdown (P13), Buttons conversion (P14).
- **UI:** pack cards with amount and share of the next machine; looks first in the store; free wraps beside paid ones.
- **Modelling and graphics:** wraps fit all seven claw models and keep each tier readable; every plushie fits one back attachment.
- **Map:** space for a sheet-covered machine 7, and for a giant claw in the middle of the arcade.
- **QA:** the spec's tests, one full free run that meets no prompt, the event rehearsal.
