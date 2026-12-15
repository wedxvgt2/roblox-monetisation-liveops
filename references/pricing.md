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

Four to ten products cover this. Each extra one costs an icon, copy, receipt code, tests and a player's attention. Add later when you see a need: players keep asking, or a placement is viewed but nothing there fits.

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
3. Run `liveops.py offers`. Read three things:
   - each product's share of free time to the last milestone;
   - all permanent products together;
   - what buying the whole way would cost with packs.
4. Default floor: all permanents together should leave at least half the free play time (`--floor`). Below it, buyers finish early and leave. Shrink the benefit or drop a product. This is a starting judgement, not a measured law.
5. Differences under about 10 % at four seeds are noise; use `--seeds 8` or more before deciding on them.

**What the simulator cannot do yet** (request it from `roblox-economy-design`, do not build a second one): inject a purchase mid-run, temporary boosts for part of a session, trading, two players affecting each other. `offers` handles packs by arithmetic and boosts as always-on, which is the upper bound.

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
