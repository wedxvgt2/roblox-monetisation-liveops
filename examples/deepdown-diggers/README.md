# Deepdown Diggers: a collection game where the usual collection products are wrong

**Status, 2026-12-16:** proposed, checked and simulated. No player, price or product has been tested.

Dig blocks, fill a backpack, ride up to sell, buy a stronger pickaxe, go deeper through eight layers, then dig the planet again for a lasting bonus. 32 ores to find. The economy (spec v3) comes from `roblox-economy-design`; this plan adds one neutral hook, `pay_ore`.

| File | Holds |
|---|---|
| `monetisation.json` | products, rival portfolios, rejected offers, store brief |
| `liveops.json` | capacity, five updates, one event without a currency, rejected ideas |
| `offers.txt` | simulator output behind the numbers |

```
python ../../scripts/liveops.py check  monetisation.json liveops.json
python ../../scripts/liveops.py offers monetisation.json --seeds 8 --milestones layer4,layer6,layer8,rebirth1,rebirth2
```

## What is different from a game with shelves that earn

| Habit from other collection games | Here |
|---|---|
| packs worth "one hour of income" | nothing is earned while standing still, so an hour of income is zero. The pack is a **share of the next gate** |
| 2x income as the anchor | opened the core in 48 % of the free time and stretched the longest empty time from one hour to over two. **1.5x** needs 62 % |
| offline earnings | there are none |
| sell the reward, show it on a shelf | ore is sold at once. What others see is the lift, the tunnel wall and the helmet |
| coins lead to paid luck | digging is free and coins buy speed and room, so a coin pack touches no odds |

## Seven products

| Product | Proposed | What it dresses or does |
|---|---|---|
| Music Box Geodes | 49 | the best second |
| Canary Pal | 79 | company while digging alone; sings at a new depth |
| Glow Scratches | 99 | walls you made, seen by whoever follows |
| Submarine Lift | 179 | the ride after every full backpack, with seats for friends |
| Rich Ore, pass | 149 | ore worth half as much again, for good |
| Ore Cart | 59 | 20 % of the gate in front of you |
| Pay Day | 69 | half as much again for everyone, 15 minutes |

Private servers are free.

| Typical player, 8 seeds | Core | First rebirth | Second rebirth | Longest wait |
|---|---|---|---|---|
| Free | 4.1 h | 6.2 h | 8.8 h | 63 min |
| Rich Ore | 62 % | 65 % | 65 % | 72 min |
| Ore Cart, once at a good moment | 90 % | 97 % | 97 % | 73 min |
| Ore Cart every hour | 89 % | 89 % | 91 % | 62 min |
| Pay Day every hour | 82 % | 87 % | 87 % | 65 min |
| Rich Ore and a Cart every hour | 59 % | 63 % | 64 % | 101 min |

**Left standing, on purpose:** the heaviest buyer waits longer than a free player. Less power would not cure it: layers 7 and 8 are thin for everyone. The Lost Expedition is built before launch for exactly that stretch. And a very efficient player who buys a cart now and then notices little; the cart is meant for the evening you are a little short, not for them.

## Updates that change what you do

| Update | New thing to do | Opens when |
|---|---|---|
| The Lost Expedition | dig sideways after clues to six buried camps | 5 % of weekly players reach layer 6 |
| Rock Garden | arrange your ores so that they play a tune | a fifth own 20 ores |
| The Stuck Drill, event | dig a giant machine free together, then ride it | two clean updates, rehearsal passed |
| Ice Moon | dig ice that carries you along your own tunnel | a tenth have rebirthed twice |

The event pays looks directly after 2, 5 and 9 rounds. A currency would have added a shop, a balance, a conversion and nothing to do.

## What the review changed

The first draft had a canary that sang near hidden geodes. Charming, and a paid detector: it now sings only for new depths. A second cart size and a bigger backpack were cut. Coin offers stood at every gate; one small line remains.

## Open questions

For `roblox-economy-design`: add `pay_ore`; look at layers 7 and 8; design prices and rebirth for a second planet. For players: is the ride a rest or a chore? If it is a chore, shorten it for everyone before selling a prettier one.
