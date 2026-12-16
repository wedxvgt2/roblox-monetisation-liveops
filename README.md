# roblox-monetisation-liveops

A skill for Claude Code and Codex. It helps decide what a Roblox game should sell, at what price and how fairly, then plans launch content, updates, events, analytics and experiments.

## Install

Claude Code:

```
git clone https://github.com/wedxvgt2/roblox-monetisation-liveops ~/.claude/skills/roblox-monetisation-liveops
```

Codex:

```
git clone https://github.com/wedxvgt2/roblox-monetisation-liveops ~/.codex/skills/roblox-monetisation-liveops
```

Restart the app, then ask something like "what should my Roblox game sell?" or "what should the next update be?".

The scripts need Python 3.10+ and no packages.

## Examples

- `examples/claw-for-plushies/`: a collection simulator. Portfolio, free against paid simulation, roadmap and one complete event.
- `examples/deepdown-diggers/`: a digging game with no steady income, where the usual collection products would be wrong.
- `examples/lost-luggage/`: a co-op spotting game with no economy.
- `examples/curtain-call/`: a creative social game with no economy.

## Works without its companions

The skill mentions `roblox-game-design` and `roblox-economy-design`. They are separate and not included: install [roblox-economy-design](https://github.com/wedxvgt2/roblox-economy-design) and [roblox-game-design](https://github.com/wedxvgt2/roblox-game-design) beside this one if you want them. Everything works without them except `liveops.py offers`, which needs the economy skill's simulator. The Claw For Plushies and Deepdown Diggers examples read their economy from that skill: without it, `check` still runs but says which checks it had to skip. Their simulator output is included in `offers.txt`.

Check your copy with `python scripts/test_tools.py`.

## Good to know

- Roblox rules and game prices were read on 15 and 16 December 2026. Recheck them before a release: `references/platform.md` lists what to check.
- Example prices are hypotheses. The example games are inventions, not live games. Nothing here promises revenue or players.
- Not affiliated with Roblox or any game named in the evidence file.
