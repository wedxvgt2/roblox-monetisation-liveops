# Purchase and entitlement contract

Requirements for `roblox-code`. It chooses the structure; these behaviours are not optional. A shop of passes only needs P1, P7, P8, P11 and P14-P16; the receipt rules begin with the first developer product. API facts: `platform.md`.

## Rules

| # | Rule |
|---|---|
| P1 | The client sends only a product **key**. The server looks up id, gate and availability, refuses unknown keys, id 0, closed windows and failed gates, then prompts. |
| P2 | Grants happen only in the receipt handler (`BindReceiptHandler` for developer products, or the single `ProcessReceipt` callback). Never from a prompt-finished event. One script owns it. |
| P3 | **Once per `PurchaseId`.** The grant and the id are saved in the same write to the same key: the session-locked player profile. If the id is already there, change nothing. Never a separate receipts store for the decision: two keys cannot be written together. |
| P4 | **Acknowledge only what is known to be saved.** The id being in server memory is not enough: it must be in a version the data store confirmed. Error, unknown result, missing profile or lost lock: return not processed yet. Roblox calls again on the next join or purchase, not on a timer. |
| P5 | **Never drop a processed id**, by count or by age. Roblox does not say when a receipt can no longer return. Storage grows by archiving, not by forgetting: see "Keeping receipts". |
| P6 | A second receipt for a once-only product still has to give something: the spec's `owned_rule`. Never drop it, never deny it forever. |
| P7 | Developer products that last are **saved**. Passes and subscriptions are **checked live** on the server and applied at runtime. |
| P8 | Before anything permanent is tied to a pass, require real ownership, not a trial. Pass ends (trial, refund): remove the effect, keep what was earned, move overflow to storage. |
| P9 | Subscriptions: check at join and on status change. Benefits run the full period; earned items stay. |
| P10 | Retired products stay in the spec with `retired` and stay in the exported config: never prompted, always granted, with the original item or a stated equal. Unknown product id in a receipt: log loudly, return not processed, never acknowledge. |
| P11 | Prices shown come from `MarketplaceService` on the client, for this player. Log the receipt's `CurrencySpent`, not the list price. If the price has not loaded, show no number. |
| P12 | Variable packs: the server stores the amount it quoted when it opened the prompt; the grant is the larger of the quote and the amount at grant time. No quote found (bought outside the game): use current income, with a floor. |
| P13 | Timed boosts store the remaining seconds, count only active time, follow the `stacks` rule, and survive server shutdown. |
| P14 | Event windows use server time from the exported Unix times **and** a remote flag. Ending an event never removes owned items; leftover conversion is recorded like a purchase so it runs once. |
| P15 | Random paid items: the server rolls, with the same table the odds screen reads; policy is checked on the server at prompt and at use. |
| P16 | The client never reports "I own", "I paid", a reward, a score that pays, or a time. |
| P17 | **Only the session owner writes.** Every save checks, inside the update itself, that this server still holds the player. A server that lost the lock stops granting, saving and paying out, at once. |
| P18 | Things that happen once outside the save (analytics, server party, announcement) run only for a **new** grant, after its save is confirmed. What the buyer is owed (party minutes, a boost) is saved as owed with the grant, struck off in a confirmed save, then run. |
| P19 | Every one-time conversion (event leftovers, old currency, refund of a removed upgrade) has a named marker written in the same save as the result. |
| P20 | Log a sale by `PurchaseId` where the tool allows it, with `CurrencySpent`, once. Assume the dashboard counts a repeated call as a second sale. |

Config comes from the exported `GameProducts.luau`. No ids, amounts or dates elsewhere in code.

## Keeping receipts

What Roblox documents (`MarketplaceService.ProcessReceipt` and `BindReceiptHandler`, read 2026-12-16): an unresolved purchase is not removed or refunded after escrow; returning "granted" can itself fail to be recorded, and then the purchase stays unresolved; the same receipt can run on two servers at once; several pending receipts come in no fixed order. No expiry is given. So a receipt that was granted a year ago can come back, and a server that has forgotten its id grants it again. A list of "the latest few hundred" is therefore wrong, however unlikely the case.

**Where ids live.** In the player's profile, beside what they granted, as a set. One id is about 40 characters, so 1,000 purchases are about 40 KB of a 4 MB key. Most games never need more than this.

**When it grows.** Past a size you choose (for example 2,000 ids), move the oldest to archive keys such as `User_{id}/Receipts/{n}`:

1. Write the archive page. 2. Once that write is confirmed, remove those ids from the profile and raise its page count, in one write. A crash between the two leaves ids in both places, which is harmless. Never the other order. Sealed pages are not edited again.

**Looking up.** Profile first. If the id is not there and the profile has archive pages, read them all, uncached, before granting. If one cannot be read, return not processed yet: a late grant can be repaired, a double one usually cannot.

**Unknown results.** A failed save call may still have been written. Do not undo, do not grant again: read the key again or repeat the same id-checked update, and acknowledge only when the saved version holds the id.

**Memory and disk together.** With a profile library, apply the grant and add the id to memory in one step without yielding, then request a save and wait for its confirmation. If it fails, keep both in memory for the next save. A second delivery that finds an unsaved id waits for the save; it neither grants nor acknowledges.

**Callbacks repeat.** Roblox may run an `UpdateAsync` function several times. It must only change the data it was given: no effects, no analytics, no yielding inside.

**Other events.** Progress reset and data wipe keep receipts and owned purchases. Restoring an older save version must merge back every id and purchase recorded since. Deleting a player's data on a privacy request includes the archive pages, so their names must follow a fixed pattern.

`python scripts/receipt_model.py` runs the rules against failed saves, unknown results, crashes, lost acknowledgements, a second server, late writes from a server that lost the player, repeated effects, event conversion and a restored old save. The full contract grants everything once. Leave out any one rule and purchases are lost or doubled; the table it prints shows which. One gap remains even then: a server that dies between striking off an owed effect and running it. So never make an unsaved effect the thing that was bought.

It is a Python model of these rules. It does not prove how Roblox, your profile library or your code behaves: the test cases below do that.

## Slow and failing services

| Trouble | Required behaviour |
|---|---|
| Data store slow (seconds to minutes) | receipt waits or answers not processed; store shows "on its way"; no second prompt for a once-only product while one is pending |
| Request budget low (`GetRequestBudgetForRequestType`) | receipts first, then session saves, then everything else; batch grants of waiting receipts into one save |
| Archive read fails or a page has an unknown format | not processed, logged; never treat as empty |
| Changing the save format | write the new format with a version number, read both, migrate on load in the same write; never edit sealed archive pages; test with copies of real old saves |
| Player joins while the last server still saves | wait for the lock, then load; no prompt until loaded |
| Price or policy service fails | no number; nothing random on sale |

**Subscriptions.** Read status on the server at join, on the status event, and before a monthly grant. Store `lastGrantedPeriod`, not "is subscribed", so a month is granted once, also after lapsing and renewing. An unknown status keeps the current benefits for this session and grants nothing new.

**Event clock.** One helper answers "is event X on?" from `workspace:GetServerTimeNow()`, the exported times and the flag, and everything asks it: prompts, rewards, world, UI. Servers may disagree by moments and old servers may run an old config: the receipt handler never refuses a paid event item for lateness. A round that began in time pays.

**Switching an update off.** The flag hides entrances, sales and earning. It never deletes balances or items, and code must still load a save that contains them. Rehearse: on, play, buy, off, rejoin, on again.

## Shape of the receipt path

```lua
-- Pseudocode: the profile library, types and retries belong to the project.
local function onReceipt(receipt)
	local key = keyById[receipt.ProductId]               -- includes retired products
	local profile = Profiles.waitForLoaded(receipt.PlayerId, 10)
	if not key or not profile then return NotProcessedYet end
	local archived = Receipts.inArchive(profile, receipt.PurchaseId) -- true, false, or nil when a page cannot be read
	if archived == nil then return NotProcessedYet end
	if archived then return Processed end
	local isNew = false
	local saved = profile:updateAndSave(function(data)   -- refused unless this server owns the session; may run more than once; false unless confirmed
		isNew = data.receipts[receipt.PurchaseId] == nil
		if not isNew then return data end
		Grants.apply(data, Products[key], receipt)       -- pure: changes data only; a party or boost is added to data.owed
		data.receipts[receipt.PurchaseId] = os.time()
		return data
	end)
	if not saved then return NotProcessedYet end         -- also when the result is unknown
	Grants.refreshRuntime(receipt.PlayerId)              -- looks and UI from saved data: safe to repeat
	if isNew then Analytics.sale(receipt) end            -- once; may be missed after an unknown result, never doubled
	Owed.settle(profile)                                 -- strike off in a confirmed save, then run; also called on join
	return Processed
end
```

Keep `Grants.apply` pure so the tests below run without Studio.

## Test cases

| Case | Expect |
|---|---|
| Same receipt twice, one server | one grant, both acknowledged |
| Same receipt on two servers at once | one grant |
| Save fails, then succeeds on rejoin | nothing lost, one grant |
| Player leaves between payment and grant | granted on next join |
| Crash after save, before acknowledgement | second call grants nothing, acknowledges |
| Save reports failure but was written | next call finds the id, grants nothing, acknowledges |
| Save fails, then the same receipt arrives again on the same server before any save works | not acknowledged, not granted twice |
| Acknowledgement lost; the receipt returns after a year and more purchases than the profile keeps | found in the archive, grants nothing, acknowledges |
| Archive page cannot be read | not processed yet, nothing granted; works on a later call |
| Crash between writing the archive page and trimming the profile | id in both places, still one grant |
| Three pending receipts arrive in reverse order | three grants, one each |
| Receipt for a retired product | stated item or equal granted once |
| Receipt for an unknown product id | logged, not acknowledged |
| Player resets progress, then an old receipt returns | nothing granted again, purchases still owned |
| Prompt cancelled | no grant, no repeat prompt, no error shown |
| Client sends a random, locked or expired key | refused, logged, no prompt |
| Once-only product bought twice (two servers) | `owned_rule` applied |
| Pass bought mid-session | effect without rejoin |
| Pass trial ends; pass refunded | effect gone, earned progress kept, nothing deleted |
| Pack quoted at one income, granted at another | at least the quoted amount |
| Boost bought twice; server closes mid-boost | spec's stacking; remainder kept |
| Event ends while the window is open or a round runs | no purchase after the end, round finishes, conversion once |
| Flag off mid-event | balances and items kept |
| Price service fails | store opens, no wrong number, buying through the Roblox prompt still shows the true price |
| Restricted player in `PolicyService` | the specified alternative appears |
| Product bought from the Roblox page, not in game | same grant |
| Server A lost the player to B, then A's delayed save runs | refused; B's purchase still there |
| Same receipt delivered three times | one grant, one sale in analytics, one announcement |
| Server stops after saving a party purchase, before the party | the party is still owed on the next join |
| Old save version restored by support | all purchases since then still there, none doubled |
| Event leftovers: two joins, two servers, event switched on again by mistake | converted once |
| Subscription lapses mid-month, renews, status cannot be read | benefits for the paid period; each month granted once |
| Old server with yesterday's config gets a receipt for a new product | not acknowledged, logged; granted by an updated server |
| Device clock wrong by a day | event, boost and daily goals unaffected |

Roblox purchases in Studio are simulated; run one real low-price purchase on the live place before launch, done by the account owner.
