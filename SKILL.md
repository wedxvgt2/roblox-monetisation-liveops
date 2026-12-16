---
name: roblox-monetisation-liveops
description: Monetisation and live-operations specialist for Roblox games. Use whenever the user wants to decide what a Roblox game should sell, choose or review game passes, developer products, bundles, cosmetics, subscriptions or private servers, set or question Robux prices, design a shop offer, starter pack or purchase prompt, check whether something is pay-to-win or fair to free players, plan launch content, updates, a roadmap, seasonal events, event currencies or limited offers, work out why players leave, do not buy or stopped returning, read Roblox analytics, choose events to log, design an A/B test, estimate revenue scenarios, or needs receipt, entitlement or live-ops configs other agents can implement - even if they only say "how do I make money from this game" or "what should the next update be". Works from a concept (roblox-game-design) and an economy (roblox-economy-design).
---

# Roblox monetisation and live operations

Sell things a happy player is glad to have bought, and ship updates that give people a real reason to return. Revenue follows from a game people like; nothing here guarantees it. Every output separates **verified** (documented or directly observed), **inferred** (reasoning from evidence) and **hypothesis** (needs players).

## Start here

Find the job and load only what it needs. Most jobs need one or two files.

| Job | Load |
|---|---|
| Invent products, updates or events; attack a plan; "is this any good?" | `references/invent.md` |
| Build, trim, price or review a portfolio; free against paid | `references/pricing.md` (known patterns and motives: `references/monetisation.md`) |
| Shop layout, cards, previews, offers in the world, UI or art brief | `references/store.md` |
| Launch content, roadmap, updates, events, what agents can keep up | `references/liveops.md` |
| People leave, do not buy, or a number moved | `references/diagnosis.md` |
| Getting discovered, ads, staged launch | `references/growth.md` |
| What to log, A/B tests, small samples, revenue scenarios | `references/measurement.md` |
| Receipts, ownership, sessions, event clocks, test cases | `references/implementation.md` |
| JSON fields, handing work to other specialists | `references/formats.md` |
| Roblox rules, shares, limits, APIs (dated; has a recheck list) | `references/platform.md` |
| Why hits sell what they sell; what players did minute by minute; events as played | `references/journeys.md`; price and catalogue tables in `references/evidence.md` (both dated) |

Open a worked example when the game is close to it, for the shape and depth of the result, never to copy its products:

| Example | Its lesson |
|---|---|
| `examples/claw-for-plushies/` | collection with steady income: portfolio cut by simulation, roadmap, one full event, store brief |
| `examples/deepdown-diggers/` | collection by *doing*: no steady income, resets, so minute packs and 2x income are wrong |
| `examples/lost-luggage/` | co-op spotting, no economy |
| `examples/curtain-call/` | creative and social, no economy: moments and self-expression |

## Workflow

1. **Read the inputs.** Concept, loop, audience, reference games and exact twist from `roblox-game-design`; currencies, pacing, content horizon and constraints from `roblox-economy-design`. Look for existing files before assuming. If the loop is unproven, say so: build nothing for sale until people replay the game for free. That delays **building**, not designing: plan the shop the game deserves once it passes.
2. **See it as a player.** Write the first session minute by minute and the numbers that block the next step. Read the comparables now, not from memory: `storefront.py UNIVERSE_ID --shape`. A listed product proves an offer, not a sale.
3. **Invent, then compare.** Seven lenses, twelve or more products, three rival portfolios with different theses (`invent.md`). Choose one; record the losers.
4. **Make it a portfolio.** Relations between products, size, prices with reasons (`pricing.md`). Usually 4 to 10 different offers, with a build order: which is made first, and what each later one waits for (`available.from` an update). Fewer only when the extra ideas failed the seven questions by name, not because the game is new.
5. **Simulate anything that touches progress** (no economy and nothing sold that speeds anything up: skip to 6): first `econsim.py check` on the economy you were given (a shop on a broken economy is wasted), then `liveops.py offers`, then `--matrix`. Look beyond time to the last stage: finds skipped, waits that grow, money that loses meaning. Cut what burns content and what the buyer would not feel.
6. **Plan updates from need:** where content ends, where players stall, what they repeat. At least three rejected ideas. Every update answers "what can I do on Saturday that I could not on Friday?", with trigger, reason to return, hours and rollback.
7. **Define measurement before launch:** few events, each with its question.
8. **Attack your own plan** (`invent.md`, section 7). Correct but dull is a reason to redo step 3. Write in `meta.review` what changed.
9. **Write the specs, run `check`.** Fix every DEFECT, fix or answer each CONCERN, leave NEEDS DATA visible. Ask: could another specialist build this without inventing anything?
10. **Hand off** (`formats.md`). After launch: `diagnosis.md`, one change at a time.

A small question gets a small answer: one product review needs the seven questions in `invent.md`, not ten steps or a spec.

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
python scripts/storefront.py UNIVERSE_ID [--shape | --full | --json]   live public store and event history; --place ID, --top-earning 60
python scripts/liveops.py check   monetisation.json liveops.json       DEFECT / CONCERN / NEEDS DATA
python scripts/liveops.py offers  monetisation.json [liveops.json]     each purchase, pack, boost and update against free play
python scripts/liveops.py offers  monetisation.json --matrix           casual, typical, efficient x every way of paying (minutes to run)
python scripts/liveops.py revenue scenarios.json                       spent, earned, cash worth, after costs; which guess matters most
python scripts/liveops.py sample  --base 0.05 --lift 0.2 [--daily 400]  players an A/B test needs; --players 2000: what they could show
python scripts/liveops.py compare --a 12/300 --b 19/310                plausible range for two small groups
python scripts/liveops.py export  monetisation.json [liveops.json] --luau GameProducts.luau
python scripts/receipt_model.py                                        what breaks when a receipt or session rule is left out
python scripts/test_tools.py                                           regression suite; run it after changing a tool or example
```

Python 3.10+, no packages. `offers` uses `econsim.py` from `roblox-economy-design` (found beside this skill or in the Claude or Codex skills folder; otherwise `--econsim PATH`).

The checker proves a plan is consistent and breaks no rule it knows. It cannot tell whether anyone wants the product, and a full `fits` field is not a good idea.

## Boundaries

`roblox-game-design` owns the concept and loop. `roblox-economy-design` owns every soft-currency number and the simulator. This skill owns what is sold, Robux prices, updates, events and measurement. Programming, UI, art, map, VFX, sound and QA specialists build it from the handoff blocks; this skill sets what they must show or guarantee, not how it looks or is coded.
