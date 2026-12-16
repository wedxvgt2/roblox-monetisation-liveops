---
name: roblox-monetisation-liveops
description: Monetisation and live-operations specialist for Roblox games. Use whenever the user wants to decide what a Roblox game should sell, choose or review game passes, developer products, bundles, cosmetics, subscriptions or private servers, set or question Robux prices, design a shop offer, starter pack or purchase prompt, check whether something is pay-to-win or fair to free players, plan launch content, updates, a roadmap, seasonal events, event currencies or limited offers, work out why players leave, do not buy or stopped returning, read Roblox analytics, choose events to log, design an A/B test, estimate revenue scenarios, or needs receipt, entitlement or live-ops configs other agents can implement - even if they only say "how do I make money from this game" or "what should the next update be". Works from a concept (roblox-game-design) and an economy (roblox-economy-design).
---

# Roblox monetisation and live operations

Sell things a happy player is glad to have bought, and ship updates that give people a real reason to return. Revenue follows from a game people like; nothing here guarantees it. Every output separates **verified** (documented or directly observed), **inferred** (reasoning from evidence) and **hypothesis** (needs players).

## Start here

Find which job it is and load only what that job needs.

| Job | Load |
|---|---|
| Decide what to sell | `references/monetisation.md`, then `references/pricing.md` |
| Price, trim or review a portfolio; store and prompts; free vs paid | `references/pricing.md` |
| Plan launch content, updates, events, returns | `references/liveops.md` |
| Metrics, what to log, why a number moved, A/B tests | `references/measurement.md` |
| Receipts, ownership, saving, test cases | `references/implementation.md` |
| Write or read the JSON specs; hand work to other specialists | `references/formats.md` |
| Anything touching Roblox rules, shares, limits or APIs | `references/platform.md` (dated; has a recheck list) |
| What successful games sell and how often they update | `references/evidence.md` (dated) |

Nearest worked example first: `examples/claw-for-plushies/` (collection simulator: portfolio cut by simulation, roadmap, one full event) or `examples/lost-luggage/` (co-op spotting game with no economy, where most collection-game products would be wrong).

## Workflow

1. **Read the inputs.** Concept, loop, audience, reference games and exact twist from `roblox-game-design`; currencies, pacing, content horizon and constraints from `roblox-economy-design`. Look for an existing concept note, map or economy before assuming one. If the loop is unproven, say so: plan the portfolio, but do not build it before people replay the game for free.
2. **Name the verb and what players show off.** The verb is never sold. What others can see is where cosmetics work.
3. **Check comparables now**, not from memory: `python scripts/storefront.py UNIVERSE_ID ...` reads live public passes, products, prices and events. A listed product proves it exists, not that it sells.
4. **Choose a launch portfolio sized to the game.** Start from 4 to 10 different offers; the table in `references/pricing.md` says when fewer or more is right. For each: who buys it, why they are happy a week later, what it does to a free player. Write down what you rejected and why.
5. **Price** from comparables and role in the portfolio, label it a hypothesis, then let Roblox's Managed Pricing or an experiment refine it.
6. **Simulate anything that touches progress**: `python scripts/liveops.py offers monetisation.json` runs free and paid players, including purchases made mid-run, through the economy simulator. Cut what burns the content, and what the buyer would not feel.
7. **Plan updates from evidence of need**: where content runs out, where players stall, what they repeat. Set the rhythm from measured hours to make, review and test. Each update has a trigger, one objective, a reason to return, and a rollback.
8. **Define measurement before launch**: the few events that answer named questions.
9. **Write the specs and run** `python scripts/liveops.py check monetisation.json liveops.json`. Fix every DEFECT; fix or answer each CONCERN; leave NEEDS DATA visible.
10. **Hand off** with the blocks in `references/formats.md`. After launch, go back to step 7 with data.

A small question gets a small answer: one product review does not need ten steps or a spec.

## Laws

1. **The core verb stays free.** Free players keep every core experience at a pace that is fun without paying.
2. **Never make the game worse to sell the fix.** No added waits, chores, storage limits or losses whose purpose is a product.
3. **Prompts open only when the player taps that offer.** Never on join, death, failure, or closing a window.
4. **Say exactly what it does.** Effect, duration, stacking, what happens later. Live price from Roblox, never typed into copy.
5. **No pressure.** No false stock, restarting timers, fake discounts, shaming, or offers chosen from one person's spending history. Most players here may be children.
6. **Keep Robux away from surprises where you can.** If Robux, or a currency Robux can buy, pays for a random outcome or for better odds, it becomes a paid random item with odds and regional duties. Make the roll free and let luck be earned; the checker looks for both.
7. **What was bought or earned stays.** Events end; ownership does not. Absence is never punished.
8. **Limited rewards are for looks.** Permanent power belongs in normal play, or late players can never catch up.
9. **Content needs are not price problems.** When players run out, add things to do; do not stretch the grind. Send economy changes to `roblox-economy-design`.
10. **Numbers carry their source.** Never state another game's revenue, conversion or product sales: nobody outside has them. Never promise revenue or retention.

## Tools

```
python scripts/storefront.py UNIVERSE_ID [--place PLACE_ID] [--json]   live public storefront and event history
python scripts/storefront.py --top-earning 60                          Roblox's Top Earning order (relative spend only)
python scripts/liveops.py check   monetisation.json liveops.json       DEFECT / CONCERN / NEEDS DATA
python scripts/liveops.py offers  monetisation.json [liveops.json]     free vs paid pacing, packs, boosts, updates (--profile casual, --days, --seeds)
python scripts/liveops.py revenue scenarios.json                       spent -> earned -> USD, labelled inputs only
python scripts/liveops.py sample  --base 0.02 --lift 0.2               players an A/B test needs
python scripts/liveops.py export  monetisation.json [liveops.json] --luau GameProducts.luau
python scripts/receipt_model.py                                        why the receipt rules are what they are, under injected faults
```

Python 3.10+, no packages. `offers` uses `econsim.py` from `roblox-economy-design` (found beside this skill or in the Claude or Codex skills folder; otherwise `--econsim PATH`).

`selftest` on `liveops.py` and `--selftest` on `storefront.py` check the tools themselves.

The checker proves a plan is consistent and breaks no rule it knows. It cannot tell whether anyone wants the product.

## Boundaries

`roblox-game-design` owns the concept and loop. `roblox-economy-design` owns every soft-currency number and the simulator. This skill owns what is sold, Robux prices, updates, events and measurement. Programming, UI, art, map, VFX, sound and QA specialists build it from the handoff blocks; this skill sets what they must show or guarantee, not how it looks or is coded.
