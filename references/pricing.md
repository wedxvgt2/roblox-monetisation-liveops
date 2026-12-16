# Portfolio, prices, fairness

Ideas come from `invent.md`; how the shop shows them is in `store.md`.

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

**Too small is a fault too.** A new game is a reason to build the shop one product at a time, not to design a single product: put the later ones in the spec with `available.from` the update that brings them. The owner is deciding whether this game can pay for its updates, and one cheap look cannot answer that. If fewer than four survive the seven questions, write `meta.next_products`: at least three designed offers, each for a buyer the launch shop leaves with nothing to want (the regular, the organiser of a group, the gift-giver, the player who already owns everything), each with what must be observed before it is made. Design them now with the same seven questions; building waits, thinking does not.

To launch above ten, set `meta.launch_limit` and write in `meta.launch_reason` what the game has that needs it. Add later when you see a need: players keep asking, or a placement is viewed but nothing there fits. Remove when views are high and purchases stay near zero after one honest fix.

### Pass or product, and which kind

| Kind | Right when | Costs you | Watch |
|---|---|---|---|
| Permanent pass | one lasting benefit a regular feels every session | shortens all content, for good | two that overlap; ladders that retire the last purchase |
| Look as a pass | a few lasting looks, simplest to build: Roblox remembers ownership, nobody pays twice, no receipt code | cannot credit owned parts or be withdrawn from owners | trial sessions; live ownership check |
| Permanent as saved product | looks, sets, steps with credit for what is owned | saving and `owned_rule` | promising "once" without a server check |
| Progression-scaled pack | a priced ladder with visible goals | content, each time | what it really saves (below) |
| Equipment | the tool is visible and has a free ladder | the ladder's meaning | sell its look, or a sidegrade; not the next tier |
| Cosmetic | others see it, or the owner looks at it all session | art and phone performance | looks with no audience |
| Temporary bonus | a burst has a natural moment | weakens normal play if always on | store unused time |
| Server-wide | several players are usually present | same as a boost, for everyone | selling luck: a paid odds modifier |
| Seasonal | an event has run once and people liked it | yearly work | say if it returns |
| Bundle | its parts are wanted separately | trust if a part is filler | every part must pass the "would they feel it" test |

### Something worth buying twice

Looks are bought once. Before accepting a shop without repeats, try for one honest repeat, in this order: a treat for everyone present · a moment the player directs (an encore, a parade, fireworks over their home) · hosting · a small help towards a goal in view · a second chance in co-op. Reject it if it only works on impatience, loss or chance. If none fits, write `meta.no_repeat_reason`: what you tried, and that income then depends on newcomers and new looks. Two blind test plans made with an earlier version of this skill both stopped at looks: caution is easy, a good repeat is the harder design task.

Name the **commercial bet** in one sentence for the owner: which product should earn most, from whom, and which number would prove it wrong (I, never a forecast). `revenue` with a product mix shows what that bet needs.

### Products change each other

Draw one line between every two products that touch the same want, benefit or object, and name the relation:

| Relation | Healthy | Broken |
|---|---|---|
| Entry → main | the small one gives a true taste of the main one | it satisfies the want, or disappoints |
| Permanent ↔ repeatable on one number | the pack finishes a goal *now*, the pass speeds everything; say in `stacking` what a pass owner gets from the pack | a regular buys the pass and no pack makes sense again |
| Small → large size | 1.3 to 2 times better value at the top | large is worse (an error), or so much better that the small one is bait |
| Cosmetic ↔ progression | look goes over any tier earned | a new tier hides or retires the paid look |
| Bundle ↔ parts | every part is wanted alone; owners of one part have a fair route | filler, or a "value" no one ever paid |
| Server treat ↔ personal boost | one helps others, one is mostly not needed | the same boost twice |
| Event ↔ permanent store | same product type in a new theme | event item beats the thing sold for good |
| Today ↔ next stage | pack scales; look still fits | pass worth nothing in the new place, or worth double without anyone deciding so |

**Expansion:** before adding, ask which job is empty, which existing product it weakens, and what it costs to keep (icon, copy, tests, each event and language). Sizes and themes of a tested type are cheap; a new type is not.

**Cut a product when** nobody can say who buys it · it does what another does · it only helps while the game is unpleasant · its value vanishes after the next update · it needs a paragraph to explain.

## Setting a price

Answer for each product, in the spec's `price.why`:

| Factor | Question |
|---|---|
| Worth to this player | what does it finish, show or end? |
| Frequency of use | seen or felt once, each session, each minute? |
| Lifetime | one use, until the next stage, for good? |
| Moment | when is it first wanted, and what does the player own by then? |
| Alternative | the free route, and how long it takes |
| Neighbours | clearly better than the one below, clearly less than the one above? |
| Comparables | three live ones with the same formula (`storefront.py`, `--shape` shows ladders) |
| Overlap | which own product does it take sales from? |
| Next update | does it gain, hold or lose value? Who pays for that? |
| Doubt | which single result would change this price? |

Then:

1. Set the **order** first, the numbers second. Players compare inside your shop before they compare with other games.
2. A first purchase should be decidable without arithmetic: one sentence, one small price. Price looks by visibility and craft: colour < model < model with motion and sound < whole space.
3. For progress, compare **time really saved** (`offers`), not the label.
4. Ladder steps of about 2 to 2.5 times are easy to tell apart (observed ladders: 39/99/179, 24/59/79/199, 14/39/119/269). Three sizes are usually enough; the middle one should be the one you would advise a friend to buy.
5. Temporary against lasting: in one disclosed game a lasting tool cost four to six times its single use (`journeys.md`). Let the single use count towards the lasting one where you can.
6. It is a hypothesis. After launch change one thing at a time: views low → placement; views high, prompts low → value or clarity; prompts high, purchases low → price or Robux balance; repeats low → the first one disappointed.
7. Managed Pricing sets regional prices; price optimisation needs volume (`platform.md`). Never set your own price per player.

Observed prices say what others ask. They are not proof that the price works, and large games can carry prices a new one cannot.

### Sizing packs so they keep a point

| Sizing | Good | Bad | Use when |
|---|---|---|---|
| Fixed amount | honest and simple | tiny within a week, or huge on day one | a separate, non-inflating currency |
| Minutes of current income | stays relevant | worth little to a player who earns by acting | passive income is a large share |
| Share of what the player already has | one product works for months | keeps its power, so keeps burning content | an additive stat such as range or power |
| Share of the next goal | always clear | can become "skip the stage" | goals are far apart; cap at about a third |

Show the exact amount and what it does for the next goal. With mostly active income, minutes of *passive* income is the wrong base: use a share of the next goal, or minutes of the player's own recent earnings measured by the server.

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

1. Run `econsim.py check` on the supplied economy before adding anything, and read what earns and when buying stops. Confirm the free player reaches every required milestone within the planned horizon. If not, that is an economy problem; do not sell the repair.
2. Give the economy spec neutral `pay_*` params (1 for multipliers, 0 for additions) and put each product's value in `economy.sim`.
3. Run `liveops.py offers`. Put `economy.when` (an econsim expression such as `unlocked.zone2`) on each product so it is bought when it is really offered. Read:
   - each permanent purchase, and all of them together, as a share of free time to the last milestone;
   - when the collection is finished and how long the player then waits: buyers who finish early need updates sooner;
   - each pack: what share of the next zone it pays for, and how much sooner that zone really opens;
   - the heaviest buyer: every permanent purchase plus the largest pack each hour.
4. Default floor: all permanents together should leave at least half the free play time (`--floor`). Below it, buyers finish early and leave. Shrink the benefit or drop a product. This is a starting judgement, not a measured law.
5. Put a product you are unsure about in `rejected` with an `economy` block: `offers` simulates it too, so the refusal has numbers. Updates are simulated on top of the earlier ones.
6. Differences under about 10 % at four seeds are noise; use `--seeds 8` or more before deciding on them. A share marked `*` means some seeds never arrived: raise `--days`.
7. Run `offers --matrix`: casual, typical and efficient players against one lasting purchase, all of them, occasional and frequent packs, boosts, everything. Read it as questions:

| You see | It means | Try |
|---|---|---|
| a repeat buyer arrives no sooner than a free player | the pack is decoration | drop it, or tie it to a goal |
| buyers finish with fewer finds than free players | the purchase skips play, not waiting | a reason to return to old places; a smaller multiplier |
| longest wait grows after paying | they reached the wall earlier | more to do at the wall, not a slower pass |
| collection complete long before the next stage | content, not price | `liveops.md`; tell the economy specialist which day |
| many idle hours of income at the end | money has lost meaning; packs will feel worthless | a sink people want |
| casual never arrives, even paying | the horizon is wrong for them | economy handoff, not a product |

**Returning players, events and expansions:** `offers` covers expansions through `liveops.json` patches and shows whether a new stage opens for an old player. It does not model weeks away, event income or existing players' saves. Ask `roblox-economy-design` with three saved states (day 2, end of content, 30 days away) and what each must still be able to reach; what earlier buyers own must still matter there.

**Packs are worth less than their label.** "60 minutes of income" is passive income at that moment; play also earns, and income grows. In the Claw For Plushies example a 60-minute pack brings the next machine 10 minutes closer at its best moment and changes nothing measurable at the end. So never write minutes of play on the card: show the exact amount and the share of the player's next goal. Drop a pack the buyer would not feel.

**What is simulated, and what is not.** `econsim` itself knows nothing about Robux. `offers` runs it unchanged and adds purchases to the state between simulated actions: permanent params from a given moment, packs, and timed boosts.

| | |
|---|---|
| Approximate | a purchase lands, and a boost ends, up to 20 attempts late; pack size uses passive income at that moment; buying "once per hour of play" is an assumed habit, not behaviour |
| Unsupported | whether anyone buys; trading and gifts; players affecting each other (a server boost is simulated for one person); cosmetics; events; skill; refunds and trials |

Need more? Ask `roblox-economy-design`; do not build a second simulator.

**Competitive games:** the simulator does not apply. Check win rate of payers against equal-skill free players from real data, and keep paid items out of ranked play until you can.
