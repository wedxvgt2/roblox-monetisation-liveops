# Lost Luggage: when collection-game products are wrong

**Status, 2026-12-15:** proposed example, nothing tested.

Night shift at an airport counter for one to four players. Something is slightly wrong with a few suitcases and travellers; stamp Return or Quarantine. Related live games: Scary Shawarma Kiosk and Animal Hospital (spot the odd visitor). Twist here: luggage and its owner must match, so players compare two things and talk.

## Why the usual portfolio fails

| Collection game | Here |
|---|---|
| Progress is income and items | Progress is knowing the tells |
| 2x income is the main pass | Nothing to multiply; adding a currency to sell it would replace the game |
| Luck and hints sell | A paid hint plays the game for you. Comparable games do sell them; this plan does not |
| More content extends a ladder | Content is used up by being understood |
| Free and paid differ in speed | Everyone must see the same tells, so looks may never hide or reveal one |

## Portfolio: four products and free private servers

Uniform Locker (pass, 149), Dragon Stamp (49), Aquarium Counter (99), Crew Second Chance (39, one per shift after a free retry). The second chance helps the whole crew, sits as a small button beside a larger Try Again, and marks the shift as assisted.

No `economy_spec`, so `offers` does not apply. The fairness check is different: would a crew with no purchases finish as often? Compare finish rate by crew, excluding assisted shifts.

## How long the content lasts

With `N` tells and `k` drawn at random per shift, a player has seen `N × (1 - (1 - k/N)^s)` after `s` shifts. For 60 tells and 10 per shift, under half of a shift is new from the fifth shift, and 90 % is seen after 13 (about two hours at ten minutes each). This is arithmetic, not a retention forecast; knowing a tell can still be fun.

So live ops is a steady tell pack of about 15, mostly data on existing props, triggered when regulars meet fewer than three new tells per shift. One event changes the *rule* (power cuts split the crew) and then joins the random nights, so the work keeps paying. It has no currency, because finished shifts can pay directly.

Volume is not the goal: one comparable shipped 40+ anomalies every two weeks with 184 players online. Fair, talked-about tells come first, which is why the first update only fixes bad ones.
