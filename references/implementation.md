# Purchase and entitlement contract

Requirements for `roblox-code`. It chooses the structure; these behaviours are not optional. API facts: `platform.md`.

## Rules

| # | Rule |
|---|---|
| P1 | The client sends only a product **key**. The server looks up id, gate and availability, refuses unknown keys, id 0, closed windows and failed gates, then prompts. |
| P2 | Grants happen only in the receipt handler (`BindReceiptHandler` for developer products, or the single `ProcessReceipt` callback). Never from a prompt-finished event. One script owns it. |
| P3 | **Once per `PurchaseId`.** In one `UpdateAsync` on the session-locked player profile: if the id is recorded, change nothing; else apply the grant and record the id together. Report success only after that write succeeded. |
| P4 | Any error, missing profile or lost lock returns "not processed yet". Never acknowledge and fix later. Roblox calls again on the next join or purchase, not on a timer. |
| P5 | Keep processed ids long enough to outlive retries (a capped list of the latest few hundred per player; note the cap in code). |
| P6 | A second receipt for a once-only product still has to give something: the spec's `owned_rule`. Never drop it, never deny it forever. |
| P7 | Developer products that last are **saved**. Passes and subscriptions are **checked live** on the server and applied at runtime. |
| P8 | Before anything permanent is tied to a pass, require real ownership, not a trial. Pass ends (trial, refund): remove the effect, keep what was earned, move overflow to storage. |
| P9 | Subscriptions: check at join and on status change. Benefits run the full period; earned items stay. |
| P10 | Unknown product id in a receipt: log loudly, return not processed. Never delete old product handlers: pending receipts may arrive later. |
| P11 | Prices shown come from `MarketplaceService` on the client, for this player. Log the receipt's `CurrencySpent`, not the list price. If the price has not loaded, show no number. |
| P12 | Variable packs: the server stores the amount it quoted when it opened the prompt; the grant is the larger of the quote and the amount at grant time. No quote found (bought outside the game): use current income, with a floor. |
| P13 | Timed boosts store the remaining seconds, count only active time, follow the `stacks` rule, and survive server shutdown. |
| P14 | Event windows use server time from the exported Unix times **and** a remote flag. Ending an event never removes owned items; leftover conversion is recorded like a purchase so it runs once. |
| P15 | Random paid items: the server rolls, with the same table the odds screen reads; policy is checked on the server at prompt and at use. |
| P16 | The client never reports "I own", "I paid", a reward, a score that pays, or a time. |

Config comes from the exported `GameProducts.luau`. No ids, amounts or dates elsewhere in code.

## Shape of the receipt path

```lua
-- Pseudocode: the profile library, types and retries belong to the project.
local function onReceipt(receipt)
	local key = keyById[receipt.ProductId]
	local profile = Profiles.waitForLoaded(receipt.PlayerId, 10)
	if not key or not profile then return NotProcessedYet end
	local saved = profile:updateAndSave(function(data) -- session lock held; returns false on any failure
		if data.receipts[receipt.PurchaseId] then return data end
		Grants.apply(data, Products[key], receipt)       -- pure: changes data only
		data.receipts[receipt.PurchaseId] = os.time()
		return data
	end)
	if not saved then return NotProcessedYet end
	Grants.refreshRuntime(receipt.PlayerId)              -- effects, UI, analytics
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

Roblox purchases in Studio are simulated; run one real low-price purchase on the live place before launch, done by the account owner.
