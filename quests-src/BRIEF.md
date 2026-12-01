# Ranch & Rails quest book: brief for quest writers

You are improving the FTB Quests book of a private Minecraft 1.21.1 NeoForge modpack called "Ranch & Rails".
Two players (a couple) are playing it right now on a live server. They want the quest book to make sense,
be a helpful guide to the mods, feel rewarding, and be bigger.

## The pack

SWEM horses (Star Worm Equestrian) + Tre's Tack Shop, Create 6 + Create Aeronautics (mod ids `aeronautics`,
`simulated`, `offroad`) + Crafts & Additions + Central Kitchen + Numismatics (coins), Immersive Engineering,
Mekanism + Generators, AE2, Farmer's Delight, Let's Do (Farm & Charm, Vinery, Brewery, Bakery, HerbalBrews),
Aquaculture, Farming for Blockheads, Serene Seasons, decor (Handcrafted, Macaw's, Another Furniture, Chipped,
Supplementaries, Amendments, Comforts, Plushie Buddies), QoL (EMI, Jade, FTB Chunks, Waystones, Sophisticated
Backpacks/Storage, FTB Ultimine, Carry On, GraveStone). Normal overworld. Full list: `../README.md`.

A custom **Shipping Bin** (`kubejs:shipping_bin`): right-click it with a stack to sell; paid in Numismatics coins
at sunrise. Coins: spur 1, bevel 8, sprocket 16, cog 64, crown 512, sun 4096 (`numismatics:spur` etc).
Sell prices: raw crops 0.25 spurs each, cooked food roughly 3-12, wine 12, beer 8, whiskey 20, tea 5.

## What the players told us (follow these)

1. **Every quest must feel worth doing.** Never take items from the player for nothing. Hand-in quests must pay
   back more than the items sell for. Big quests give real, useful items (gear, machines, backpacks, upgrades),
   not only coins.
2. **Never require a specific color or wood type** of an item when any would do (a halter is a halter).
   If the game has many variants of the thing, use a filter: `item_tag(ranchrails:halters)` or `or(item(a)item(b))`.
2b. **Nothing finishes on a click.** Checkmark tasks are banned (the checker fails on them). Every task must be
   something the game checks: have/hand in items, an advancement, a stat, looking at a placed block, right-clicking,
   a biome or structure, or one of our KubeJS checks. Pure tips go in a reading page (`"info": true`, no reward).
   See README, "Quest tasks: no click-to-complete", for every task kind.
3. **Nothing is locked.** Item gating was removed: every mod is usable from the start. Do not write that a quest
   "unlocks" a mod or item. The main path is a recommended order and a guide, not a gate.
4. The book should **teach**: say what the thing is for, how to make or find it, and one useful tip. Be accurate.
   If you are not sure how a mod mechanic works, look it up (web search / the mod's wiki) or look inside the mod
   jars in `../cache/` (recipes are in `data/<modid>/recipe/`, names in `assets/<modid>/lang/en_us.json`).
   Do not invent mechanics. If you could not verify something, leave it out.
5. One player is dyslexic. **Write plain, short sentences.** One idea per line. No walls of text. No jargon without
   explaining it. Max about 6 lines per quest description.

## Files

- `quests-src/<chapter>.json`: one file per chapter. This is what you edit. You may rewrite your chapters
  fully and you may add new chapter files.
- `pack/registered-items.json`: every valid item id (19,000+). **Every item id you use must be in this file.**
  Search it, never guess. (`python3 -I -c` or grep.)
- `pack/item-index.json`: English names for mod items, by namespace.
- Do NOT edit `tools/`, `overrides/`, or any chapter that is not yours.

## Chapter file format

(The `//` notes below are explanation only. Real files are plain JSON with no comments. Look at any existing file.)

```json
{
 "name": "homestead",            // file name without .json; never change for existing chapters
 "title": "1 · Homestead",
 "icon": "swem:western_saddle_brown",
 "group": "main",                // "" (top level), "shop", "main", "side", "bundles", "guides", "collection"
 "order": 0,                     // position inside the group
 "subtitle": "One line under the chapter title",
 "repeatable": false,            // true only for shop chapters
 "quests": [
  {
   "key": "wood",                // unique in the chapter. KEEP existing keys for quests that stay: the key
                                 // is the quest's identity and players' progress is tied to it
   "title": "Punch a tree",
   "sub": "optional one-line subtitle",
   "desc": ["Line one.", "", "Line two."],
   "pos": [0, 0],                // grid position; x grows right, y grows DOWN. Keep quests >= 1.5 apart
   "deps": ["tools", "homestead.gate"],   // keys in this chapter, or "chapter.key" for another chapter
   "tasks": [["item", "minecraft:oak_log", 16],   // have these items (not taken)
             ["give", "minecraft:bread", 16],     // hand in (taken!) - must pay back well
             ["ours", "rr_horse_owned", "Tame a horse"],   // checked by quest_checks.js
             ["adv", "minecraft:husbandry/breed_an_animal", "Breed two animals"]],
   "rewards": [["item", "minecraft:apple", 4], ["coins", 64], ["xp", 50], ["stage", "rr:mechanical"]],
   "size": 1.5,                  // optional; 1 is normal, 2+ for the chapter's big quest
   "shape": "hexagon",           // optional: circle (default), square, hexagon, gear, diamond, pentagon, octagon, heart
   "icon": "create:cogwheel",    // optional icon override
   "optional": true              // optional quest (not needed for chapter completion)
  }
 ]
}
```

Rules the checker enforces: valid JSON; item, block, entity, tag, advancement and stat ids registered;
no checkmark tasks; every quest has a task and a reward (except "info" reading pages); unique keys; deps exist;
no two quests closer than 1.0 on both axes; no text line over 140 characters.

Other rules:
- `"coins"` is a number of spurs; it is paid out in the biggest coins automatically.
- Text colour codes: `&6gold&r`, `&agreen&r`, `&eyellow&r`. A plain "&" followed by a space is fine (auto-escaped).
- Main-path chapters each have a quest with key `gate` that gives a `["stage", "rr:..."]` reward. **Keep that
  quest, its key and its stage reward**, but retitle it as a chapter capstone/milestone (it no longer unlocks anything).
  The first quest of main chapters 2-7 depends on the previous chapter's `gate`; keep that so the path reads in order.
- Lay quests out as a readable tree: a clear start on the left, flow to the right, branches up/down, the chapter's
  biggest quest larger (`size` 2-2.5). Avoid long straight lines of 10+; use branches.
- Reward scale guide: small step 16-48 spurs + something useful; mid 64-128; chapter capstone 256+ and a real item.
  Good reward items: backpacks and backpack upgrades (`sophisticatedbackpacks:*`), storage tier upgrades, waystones,
  SWEM potions/feed/armor, tools, machines one step ahead, food, plushies, decor. XP is fine as an extra.
- Shop chapters are repeatable "coins in, goods out" quests using `give` tasks with coin items.

## Check your work (required, loop until clean)

```sh
cd /home/claude/ranch-and-rails
python3 -I tools/gen_quests.py --check --only=<your chapter names, comma separated>
```

It prints `check OK` or a list of problems. Fix and re-run until it passes. Do not finish with problems left.

## What to hand back

Your final message: which chapter files you changed or created, quest counts before and after, anything you could
not verify, and any cross-chapter suggestions (things that belong in someone else's chapter).
