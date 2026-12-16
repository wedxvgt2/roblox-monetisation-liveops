# Specs, tools, handoffs

Two JSON files next to the economy spec, normally in `design/monetisation/`. They are the only place products, grants, windows and rewards are defined. Copy the nearer example and edit it.

## `monetisation.json`

| Key | Content |
|---|---|
| `meta` | `game, version, date, status, audience, policy_checked, prices_checked`, `economy_spec` (path beside this file or inside an installed skill; omit if there is no economy), `economy_patch` (changes asked of the economy specialist: lists merge by `id`) with `economy_patch_why`, `launch_limit` (different offers, default 10) with `launch_reason` |
| `entitlements.{id}` | `gives` (plain words), `lifetime`: permanent, timed, consumable, subscription · `power`: none, convenience, economy, competitive, core (core is always a defect) · `storage`: live (pass, subscription) or saved (product) · `currency` if it is one · `stacks` if timed |
| `products[]` | `key, id` (null until created), `kind`: pass, product, subscription, private_server · `repeat`: once, repeatable, monthly · `name, description, buyer` |
| ↳ `price` | `robux` (proposed default), `why`, `refs[]` (observed offers) |
| ↳ `grants[]` | `{entitlement, qty}` |
| ↳ `owned_rule` | once-only products: hiding, and what a second receipt gives |
| ↳ `gate`, `available` | condition to show; `{from, until, reason}`. `from` is "launch" or an update id |
| ↳ `placements[]`, `trigger` | where it appears; trigger is always "tap" |
| ↳ `economy` | `sim` (economy params to override; `lasts` active minutes if timed) or `minutes` (packs), and `effect`. `when`: econsim expression for the first moment it is offered; `moment`: for packs, when it is most useful |
| ↳ `retired` | `{since, grant}`: off the store, never prompted, receipts still granted. Do not delete products that were ever sold |
| ↳ `contains[]`, `discount_basis`, `random` | bundles; proof for a value claim; `{odds: {outcome: percent}, restricted}` |
| ↳ `analytics.sku`, `tests[]` | |
| `store` | `entry`, `sections[]: {name, products[]}` |
| `shared_tests[]`, `rejected[]` | rejected offers with reasons stop them returning next month |

## `liveops.json`

| Key | Content |
|---|---|
| `meta` | as above, plus `monetisation_spec`, `content_horizon` (who runs out, when, source), `horizon_day` (day a typical player finishes), `capacity` `{source: "measured|assumption: ...", per_week: {make, review, test}}` in hours |
| `instrumentation` | `onboarding, funnel, economy, custom`: lists of `{name, when, fields[≤3], question}` |
| `updates[]` | `id, name, class, horizon, trigger, objective, hypothesis, why_return` |
| ↳ `week`, `work` | planned week after launch; hours `{make, review, test}` |
| ↳ `content[]`, `assets`, `systems` | what; counts of `models, maps, textures, ui, vfx, audio`; `{reuse[], new[]}` |
| ↳ `economy` | `effect`, and `patch` (merged into the economy spec: lists append, objects merge) or `sim`; optional `days` |
| ↳ `rewards[]` | `{id, kind, power, after}`; `after` is required in events |
| ↳ `products[]`, `analytics[]`, `tests[]` | keys and event names defined elsewhere in the specs |
| ↳ `rollback` | `{flag, keep}`: how to switch it off and what players keep |
| ↳ `event` | `start, end` (ISO with timezone), `why_window, core_minutes, budget {days_played, minutes_per_day, share}, currency {id, sources, sinks, sold, at_end, refund_rule}, late_join, unclaimed, returns, after, purchases_after` |
| `experiments[]` | `id, hypothesis, config_key, change, primary, secondary, guardrails, days, base, lift, expected_players, confounders, decide` |

`scenarios.json` for `revenue`: each input is `[value, "verified|measured|assumption: source"]`; unlabelled numbers are refused. Use `dau`, or `new_per_day` with `retention`.

## What `check` finds

**DEFECT:** missing fields; duplicate keys or names; invalid prices; wrong product type for the benefit; unsaved or wrongly saved ownership; currency that feeds a random roll without odds rules; odds not totalling 100; automatic prompts; pressure wording; currency or params that buy luck; typed prices; unproven discounts; retired products still listed; time limits without a reason; bundle without saving; larger pack with worse value; sale of the core verb; products missing from the store; new assets without review or test hours; power locked in an event; events with impossible time budgets or no ending rules; undefined analytics or products; missing tests or rollback.

**CONCERN:** more different offers than the limit, more hours than the capacity, a next stage later than the content lasts, no entry price, overlap, no comparison, unsimulated power, understated scope, overlapping events, content only for buyers, underpowered experiments, old policy check.

**NEEDS DATA:** what only players answer.

**It cannot see:** whether a description is true, a wait is artificial, art is good, the theme suits the audience, or a law applies. Read the plan once with those five questions.

## Inputs

From `roblox-game-design`: verb, loop, audience, reference games, exact twist, what remains the same, session shape, content counts, player-respect rules. From `roblox-economy-design`: `spec.json`, milestone table, content horizon by profile, sensitive params, thin stretches. Reference games inform offers only as far as the mechanic is shared; recheck everything the twist changed, especially anything about randomness.

Back to them: unproven loop or missing reason to return → game design. Missing `pay_*` params, thin stretches, horizon shorter than the update plan, simulator gaps → economy design.

## Handoff blocks

Include only the specialists involved. Each reads its own block and the JSON.

```
PROGRAMMING  GameProducts.luau; rules P1-P16, receipt storage and tests from implementation.md; systems new/reused per update; flags; events to log
UI/UX        store block from pricing.md; event screens: goal, time left (true end), balance, shop, "what happens after"; returning-player note
GRAPHICS     icon subject per product (the thing, not a price); event key art; thumbnail showing real gameplay; no sale bursts
MODELLING    per product and update: object, variants, what must stay identical (size, timing, hitbox), phone budget
MAP          store and bench positions, locked gates for later stages, space for paid capacity, event placement and its removal
VFX/AUDIO    purchase success, reward moments, event ambience; must not hide play; volume and effect limits
QA           shared_tests, product tests, update tests; phone and console; free-player run without seeing a forced prompt; event clock tests
ORCHESTRATOR order: products created on Roblox by the owner → ids into the spec → check → export → code → UI → QA → release behind a flag
             one writer per spec file; updates independent unless content depends on an earlier id
```

Creating products, setting prices, publishing, ads and cash-out are done by the account owner.
