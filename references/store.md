# Presenting what you sell

This is the commercial brief: what must be understood, when, and in which state. `roblox-ui-design` decides how it looks, `roblox-graphics` draws the art.

## Three questions a card answers in two seconds

*What is it? What do I get? Is it for me, now?* If a ten-year-old cannot answer from the picture and one line, rewrite the product, not the card.

| Part | Requirement |
|---|---|
| Name | what it is, in the game's own words, at most three words. Not "Mega Value Pack" |
| Line | one effect with its number and how long it lasts: "Sell from anywhere. Yours for good." Never a price |
| Picture | the result, not a pile of coins: the look on the player's current tool; the room with the theme; the creature beside you |
| Amount | for packs the exact amount for this player, and one comparison with their own goal ("about a third of the Deep Lift") |
| Price | live from Roblox, for this player. Not loaded: "View price", and the Roblox window shows it |
| Labels | at most one label on one card in view. "New" ends after two weeks. "Best value" only where arithmetic proves it. No countdown, except a true end date written as a date |

## Order

1. Sections are named for wants ("Looks", "Faster", "For everyone"), two to four of them. Never by kind ("Passes", "Products").
2. First: the product most regulars would thank you for, with a large preview. Not the dearest.
3. Sizes of one thing stand side by side in one row, so they read as one decision.
4. A theme goes first in its section while it is on, and takes nothing away from the others.
5. What the player owns moves to the end of the section or becomes "Equip". A shop that is half owned should feel complete, not empty.
6. Empty section: remove it. Newcomer: show two or three things that make sense on day one and one to dream about; the rest appears as it becomes useful.

Compare sizes or a set with its parts. Do not draw a comparison table against free play: "FREE: slow" tells free players they are second-class.

## Preview

| Product | Show |
|---|---|
| look for a tool | on their own current tool, spinning slowly, with one "try" swing including the sound |
| space theme | own space re-dressed for 10 seconds, local to that player, with a clear way back |
| companion or carried item | walking behind their avatar |
| lasting benefit | one sentence with their own numbers: "you earn 120 a minute, with it 240" |
| random item (avoid) | every outcome with its odds before the price |

A preview never changes saved data, ends by itself when the window closes or the player leaves, and never opens a purchase at the end.

## States

```
hidden (not useful yet) → available → prompt open → pending → granted → owned / equipped
available → prompt cancelled → available        no message, no second ask this session
pending over 5 s → "On its way. You can keep playing." → granted, also after a rejoin
locked → says what unlocks it, and is not for sale
unavailable here (policy, event over, flag off) → gone, or a plain reason if the player opened it by name
owned and not usable now → "Yours", with where to use it
equipped → a second tap takes it off
bundle with a part owned → shows which part, and the fair route from the spec
```

Every product names its states in the spec; the implementer must not invent one. Buttons stop reacting while a prompt is open.

## Confirmation

Roblox's own window is the confirmation for Robux. Add your own step only when the result depends on a choice (recipient, colour, replacing something). After the grant: within a second, the thing itself appears where it will be used, with a short sound in proportion to the price. Offer "Equip now". Do not follow a purchase with another offer.

## In the world

An offer may stand beside the thing it affects: a small plus at the counter, a bench with free and paid looks, a sign at a full shelf. It stays quiet until tapped. Conditions:

- the player has finished the loop once and has met the need themselves;
- the free choice is visible in the same place and at least as large;
- it blocks no path, pickup, timer or exit;
- one such offer in view at a time.

| Moment | Offer | Not |
|---|---|---|
| looking at the counter | small plus | pop-up when short |
| shelf full | sign, free option first | blocking the pickup |
| at the bench | free and paid looks together | hiding the free ones |
| result screen | free retry large, second chance small | a countdown over the retry |

Roblox's guides also describe welcome offers and pop-up windows. This skill is stricter on purpose: many players are children, and a window they did not ask for teaches them to close windows.

## Phones first

Design for a phone held sideways, then widen. Two cards and a half in view show that there is more. Tap targets at least 44 points. The buy button is never where the thumb rests in play, and never where a button was a moment ago. Text readable without zoom; no effect that matters only in a hover. One thumb can open, read, buy and close. Check with the longest translated name and the largest number the economy can produce.

## Brief to hand over

```
STORE      entry point; sections in order, products in each; what a newcomer, a regular and a finisher see first
CARD       per product: name, line, picture subject, amount rule, label rule, states used
FEATURED   product, why this one, how long, what replaces it
PREVIEW    per product: where, how long, what stops it
WORLD      place, condition to appear, free choice beside it, what makes it disappear
ART        one line per picture: subject, the detail that must read at 100 px, what it must not suggest
AFTER      what appears, where, sound size; text when it is slow; text when it failed (never blame the player)
OWNED      what an owner of everything sees
MEASURE    view per section, prompt, purchase, equip within the same session, use a week later
PHONE      anything that must stay reachable with one thumb
```

Put it in `store.brief` or beside the spec; one filled example is in `examples/claw-for-plushies/`.
