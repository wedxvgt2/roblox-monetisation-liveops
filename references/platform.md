# Platform facts

Read from Roblox's creator documentation on **2026-12-15**, with receipts, data stores and paid random items read again on **2026-12-16** (pages last updated 2026-12-15), base `https://create.roblox.com/docs/en-us/`. This is a working summary, not legal advice. Numbers used by the tools sit once in `FACTS` in `scripts/liveops.py`.

## Recheck before every release

Creator share and DevEx rate · Kids and Select thresholds · paid random item rules · product and subscription minimums · Managed Pricing eligibility · ad eligibility · receipt APIs · pass trials. Open the page named in each section, compare, update this file, `FACTS` and its date. `check` raises a concern once `meta.policy_checked` is over 60 days old.

## Who can play at launch (`production/publishing/kids-and-select`)

- Accounts: Kids 5-8 (Minimal or Mild content), Select 9-15 (up to Moderate), 16+.
- A new game is visible only to age-checked 16+ players until it passes evaluation: at present 100 unique plays by highly engaged, age-checked players within 60 days, a verified creator with 2-step verification, a Minimal, Mild or Moderate rating, and a refundable fee or an active Plus or Premium subscription held for two consecutive months. A maintenance bar applies afterwards. Expedited review costs a refundable 50,000 Robux.
- So a game for ages 9-14 needs a qualifying phase. Early numbers come from older players: do not tune child pacing or prices from them.

## Products

| Type | Facts that shape design |
|---|---|
| **Pass** (`production/monetization/passes`) | Once per player. Optional one-session free trial since 2 December 2026: `UserOwnsGamePassAsync` returns true during it, so use `GetPassOwnershipAsync(...).Owned` before anything permanent. Read ownership live and apply benefits at runtime; never save them. Ownership can end through refund. |
| **Developer product** (`.../developer-products`) | Repeatable, from 1 Robux. Roblox keeps no per-player purchase record: anything lasting must be saved by the game. Granted only from the receipt handler. Listed products can also be bought outside the game. |
| **Subscription** (`.../subscriptions`) | From 49 Robux, or fixed local-currency prices. Up to 50 per game. Robux price can change once per 60 days with 30 days' notice. Benefits must be honoured for the whole period. Check status on the server. Not available to everyone. |
| **Private server** (`.../private-servers`) | Free or monthly. Changing the price cancels active subscriptions. Roblox Plus members get paid ones free and the creator is paid by playtime. Some under-13 players may be unable to join. |
| **In-game Shop** (`.../shop`) | Roblox's own shop can be opened with `MarketplaceService:OpenShop`; `RankProductsAsync` and `RecommendTopProductsAsync` order items. |

**Receipts** (`reference/engine/classes/MarketplaceService`): developer products use `BindReceiptHandler` (newer, can be filtered per product, returns `ReceiptDecision`) or the single `ProcessReceipt` callback. Called after a purchase, when a purchase prompt appears, and when the buyer joins a server; no timer, no timeout. Unresolved purchases are neither removed nor refunded after escrow, and no expiry is documented. A "granted" answer can fail to be recorded; two servers can hold the same receipt; order is not fixed. With no handler at all, receipts are acknowledged automatically and lost. Roblox checks the handler of listed products and stops showing flagged ones outside the game.

**Data stores** (`cloud-services/data-stores`): 4,194,304 characters per key; 4 MB written and 25 MB read per key per minute; game storage 500 MB plus 1 MB per lifetime user, compressed, latest versions only. A failed call may still have been written. One key is the unit of atomic change: keep together what must change together.

Passes and products can no longer be sold across games (since 30 May 2026).

## Prices

- Each player may see a different price (regional pricing, Plus discount, price tests; the buy window shows the Plus saving). Fetch it on the client with `GetProductInfoAsync` or `GetDeveloperProductsAsync`. Never type a price into text or an image.
- **Managed Pricing** (`.../managed-pricing`): regional prices run from 30 to 100 % of the default. Price optimisation needs about 60,000 transactions in 30 days and takes about three weeks per test. Do not change prices during a test. Below that volume, prices are your judgement.
- Where items can be gifted or traded, regional prices invite resale: see `GetUsersPriceLevelsAsync`.

## Money

- The creator keeps 70 % of Robux spent on passes and products.
- DevEx pays $0.0038 per earned Robux, minimum 30,000. A higher rate ($0.0054) applies to eligible spending by US age-verified adults, only in games whose characters meet Roblox's R15 requirements all the time (`.../18-plus-devex-rate`). Do not assume it.
- **Creator Rewards** (`.../creator-rewards`), separate from sales: 5 Robux a day for each *active spender* (about $10 spent on Roblox in the past 60 days) who plays 10+ minutes when yours is among their first three games that day; and 35 % of the first $100 bought in 60 days by new or returning users your link or name brought in, only for games averaging 100+ daily players. Held 60 days.
- Four different things: Robux spent → Robux earned (after share) → cash value (DevEx) → profit (after ads, staff, tools, tax).

## Paid random items (`.../paid-random-items`)

Covers anything random bought with Robux **or with a currency Robux can buy**, and items that change odds: luck boosts, pity, rate-ups.

- Show every outcome and its numeric odds before purchase, summing to 100 %, behind a button labelled in words ("Details"). Odds must update when boosts are active or outcomes are used up.
- `PolicyService:GetPolicyInfoForPlayerAsync`: if `ArePaidRandomItemsRestricted`, give an earnable path, a disclosed fixed order, direct purchase at expected value, or hide it. If not `IsPaidItemTradingAllowed`, block trading of paid items.
- That includes luck **upgrades** bought with sold currency: state the numeric effect and update the shown odds, or let luck be earned instead.
- A random reward for an action that spends neither Robux nor currency does not carry these duties. **Free attempts are the simplest compliant design.**

## Presentation (`production/monetization`, `production/game-design/contextual-purchases`)

- Discounts must be real: not permanent, not flashing by in minutes. No false stock or self-restarting countdowns.
- Avoid urgent wording with minors. Roblox's own swaps: "Get it now" → "View item"; "Last chance" → "See price"; "Buy before it's gone" → "Open shop".
- No starter pack on the first load screen; no stacked pop-ups.

## Live operations and growth

- **Experience events**: up to 10 upcoming or running. Notifications reach only players aged 13+ who opted in, so a younger audience needs in-game communication.
- **Discovery**: signals and what to do about them are in `growth.md`.
- **Cadence advice differs between Roblox's own pages**: weekly ideal with a monthly minimum on one; every two to four weeks on another. Treat it as a range, not a law.
- **Rewarded video** (`production/promotion/rewarded-video-ads`): public game, about 2,000 unique visitors a month, creator 13+ with verified ID. The reward must be a non-random developer product, started by the player, disclosed first, and never a progress gate. Check `AreAdsAllowed`.
- **Ads Manager**: 13+ with verified email. Goals: plays, earnings (limited access), qualifying for Kids and Select. Results count up to 30 days after the ad and arrive up to 48 hours late. Audiences of recent players need 10,000 of them, lapsed 20,000. Turning Robux into ad credit cannot be undone; the owner does it.

## Analytics and experiments

- `AnalyticsService` logs from the server in published games only; dashboards lag about a day. Limits: 120 + 20 × players requests per minute per server, 3 custom fields, 100 custom event names, 10 funnels, 10 currencies.
- Experiments: facts and method in `measurement.md`.
