# Pricing, portfolio, fairness, store

## A launch portfolio

Start from jobs, not price points:

| Job | Typical |
|---|---|
| First purchase without regret | a look at or below about 50 Robux |
| Main value | the one permanent benefit a regular wants |
| Show-off | the best look on the most visible object |
| Repeat use | one or two repeatables tied to a real moment |
| Treat others | optional, when players gather |

Four to ten *different offers* cover this in most games; three sizes of one pack are one offer. Each extra one costs an icon, copy, receipt code, tests and a player's attention. It is a starting point, not a quota:

| Go smaller (2-5) when | Go larger (10-15) when |
|---|---|
| The loop is not yet proven, or launch content lasts under about five hours | Several things players already own can each wear a look: tool, base, pet, trail |
| There is no economy to sell into | There are separate stats that players feel separately (range and money, not money and more money) |
| Every candidate sells the same benefit again | Offers appear at different stages, so a player meets two or three at a time |
| Nobody will maintain them | Sizes and themes reuse one tested product type |

To launch above ten, set `meta.launch_limit` and write in `meta.launch_reason` what the game has that needs it. Add later when you see a need: players keep asking, or a placement is viewed but nothing there fits. Remove when views are high and purchases stay near zero after one honest fix.

### Pass or product, and which kind

| Kind | Right when | Costs you | Watch |
|---|---|---|---|
| Permanent pass | one lasting benefit a regular feels every session | shortens all content, for good | two that overlap; ladders that retire the last purchase |
| Permanent as saved product | looks, sets, steps with credit for what is owned | saving and `owned_rule` | promising "once" without a server check |
| Progression-scaled pack | a priced ladder with visible goals | content, each time | what it really saves (below) |
| Equipment | the tool is visible and has a free ladder | the ladder's meaning | sell its look, or a sidegrade; not the next tier |
| Cosmetic | others see it, or the owner looks at it all session | art and phone performance | looks with no audience |
| Temporary bonus | a burst has a natural moment | weakens normal play if always on | store unused time |
| Server-wide | several players are usually present | same as a boost, for everyone | selling luck: a paid odds modifier |
| Seasonal | an event has run once and people liked it | yearly work | say if it returns |
| Bundle | its parts are wanted separately | trust if a part is filler | every part must pass the "would they feel it" test |

**Cut a product when** nobody can say who buys it · it does what another does · it only helps while the game is unpleasant · its value vanishes after the next update · it needs a paragraph to explain.

## Setting a price

1. Read three close comparables with `storefront.py`: same formula, similar size, similar benefit. Note exact offers.
2. Place the product in your own ladder: is it clearly better than the one below and clearly less than the one above? Internal order matters more than the absolute number.
3. For progress items, compare **time saved** across products. `offers` prints it. A pass that saves 40 % of the game for 149 makes a 10-minute pack at 29 a convenience, not a plan.
4. For looks, price visibility and craft: colour < model < model with animation and sound < whole space.
5. Write the reason and the comparisons in the spec and call it a hypothesis.
6. After launch, change one thing at a time. Views low: placement. Views high, prompts low: value or clarity. Prompts high, purchases low: price or Robux balance. Repeat buys low: the first one disappointed.
7. Let Managed Pricing set regional prices. Use price optimisation once volume allows (`platform.md`). Do not run your own per-player prices.

Observed prices say what others charge. They are not proof that the price works, and large games can carry prices a new one cannot.

## Portfolio problems

| Symptom | Fix |
|---|---|
| Two ways to buy the same benefit | Keep one |
| Larger pack is worse per Robux | Objective error, fix |
| Permanent multiplier makes boosts pointless | Boosts that help others, or drop them |
| Ladder of 2x, 3x, 4x permanents | Each step devalues the last; buyers feel tricked. One tier, or an upgrade price that credits what they own |
| Bundle more than 60 % below its parts | Parts look overpriced. Aim for 15-35 % |
| One pack skips a tenth of the game or more | Smaller pack until content grows |
| Power sold in a competitive mode | Matchmake apart, normalise stats, or sell looks |

## Free and paying players

What payment may buy: looks, convenience, speed, variety, and bounded power where players do not compete directly. What it may not buy: the verb, the only route to a core place, a guaranteed win over people.

Method, using the economy specialist's spec and simulator:

1. Confirm the free player reaches every required milestone within the planned horizon. If not, that is an economy problem; do not sell the repair.
2. Give the economy spec neutral `pay_*` params (1 for multipliers, 0 for additions) and put each product's value in `economy.sim`.
3. Run `liveops.py offers`. Put `economy.when` (an econsim expression such as `unlocked.zone2`) on each product so it is bought when it is really offered. Read:
   - each permanent purchase, and all of them together, as a share of free time to the last milestone;
   - when the collection is finished and how long the player then waits: buyers who finish early need updates sooner;
   - each pack: what share of the next zone it pays for, and how much sooner that zone really opens;
   - the heaviest buyer: every permanent purchase plus the largest pack each hour.
4. Default floor: all permanents together should leave at least half the free play time (`--floor`). Below it, buyers finish early and leave. Shrink the benefit or drop a product. This is a starting judgement, not a measured law.
5. Differences under about 10 % at four seeds are noise; use `--seeds 8` or more before deciding on them. A share marked `*` means some seeds never arrived: raise `--days`.
6. Repeat with `--profile casual`. Offline and session-length products can look weak for a typical player and strong here.

**Packs are worth less than their label.** "60 minutes of income" is passive income at that moment; play also earns, and income grows. In the Claw For Plushies example a 60-minute pack brings the next machine 10 minutes closer at its best moment and changes nothing measurable at the end. So never write minutes of play on the card: show the exact amount and the share of the player's next goal. Drop a pack the buyer would not feel.

**What is simulated, and what is not.** `econsim` itself knows nothing about Robux. `offers` runs it unchanged and adds purchases to the state between simulated actions: permanent params from a given moment, packs, and timed boosts.

| | |
|---|---|
| Approximate | a purchase lands, and a boost ends, up to 20 attempts late; pack size uses passive income at that moment; buying "once per hour of play" is an assumed habit, not behaviour |
| Unsupported | whether anyone buys; trading and gifts; players affecting each other (a server boost is simulated for one person); cosmetics; events; skill; refunds and trials |

Need more? Ask `roblox-economy-design`; do not build a second simulator.

**Competitive games:** the simulator does not apply. Check win rate of payers against equal-skill free players from real data, and keep paid items out of ranked play until you can.

## Store and placement

One window, opened by one obvious button. Two to four short sections named for what players want ("Looks", "Boosts"). Put the clearest offer first, not the dearest. Owned items say so and offer Equip.

A good contextual offer answers a need the player has this second, sits beside the thing it affects, and stays quiet until tapped:

| Moment | Offer | Not |
|---|---|---|
| Looking at the currency counter | small + button | pop-up when short |
| Shelf full | sign with a free option first (sell one) | blocking the pickup |
| At the paint bench | free looks with paid looks beside them | hiding the free ones |
| Result screen | free retry large, second chance small | countdown over the retry |

Hold everything back until the player has completed the loop once. Never interrupt an action. Closing is one tap and means no: do not ask again this session.

**What to hand to UI** (`roblox-ui-design` decides the look):

```
STORE: entry point(s), sections in order, products per section
CARD: name, one-line effect, icon subject, live price slot, states: available / locked (why) / owned / equipped / unavailable here / pending / failed
PACKS: exact amount this player will receive, refreshed when income changes
PREVIEW: which products need try-on, and for how long
ODDS: "Details" button where relevant
CONTEXT: trigger object, condition to show, what the free choice is
AFTER: grant shown within a second; if saving is slow, "on its way", never silence
PHONE: thumb reach, no purchase button where the thumb rests during play
```
