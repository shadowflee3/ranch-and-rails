# Ranch & Rails quest book: player review

Reviewed as a new two-player team would meet it: Welcome, then Main Path from chapter 1, then side chapters,
a bundle, a collection and the shops. All 62 chapters and 1306 quests were loaded by script (dependency graph,
reward totals, task lists, layout geometry). Every main, side, shop, bundle and guide quest was read; collections
were read as item lists plus every row and prize quest.

Checked against the mod jars in `cache/`: recipe outputs and loot tables for every task item, about 40 SWEM
recipes quoted in quest text, Brewery station tiers, the Levitite block, the Shipping Bin script.

Not verified (no way to check from the files): SWEM default keys (H, G, N, K, J), SWEM brewing recipes for
Health Booster / Fly Spray / gender potions (they are registered in code, not data), the Bakery strawberry cake
step, and whether the Nether and End are enabled on the server (the book assumes they are).

Counts: **11 Must fix, 21 Should fix, 12 Nice to have.**

---

## Must fix

### M1. Levitite can not be held as an item, but two quests demand it
- `bundle_airship.s2` (GIVE `aeronautics:levitite` x4) and `col_minerals.c38` (`aeronautics:levitite` x1).
- The Aeronautics jar has no loot table for the Levitite block. Its own Ponder text says "Once catalyzed, the
  Levitite cannot be recollected". `flight.levitite` also tells the player "you cannot pick Levitite up again".
- Player experience: the Airship bundle can never be finished (`set_a` and `hub` stay closed). The Minerals
  collection can never be finished, so `col_perfection.perfect` (the grand prize) is impossible.
- Fix: `bundle_airship.s2` -> `["give", "aeronautics:levitite_blend_bucket", 1]`, title "Levitite Blend",
  reward `["item","minecraft:bucket",1], ["coins",96]`.
  `col_minerals.c38` -> `["check", "Made Levitite on a ship or in a mould"]`.

### M2. The Main Path is hard-locked, while the book says "Nothing is locked"
- Deps: `mechanical.alloy <- homestead.gate`, `brass.brass <- mechanical.gate`, `steel.manual <- brass.gate`,
  `flight.goggles <- steel.gate`, `electric.osmium` and `electric.compass <- flight.gate`,
  `endgame.alloys` and `endgame.bigcraft <- electric.gate`. The book is built with `progression_mode: "linear"`,
  so no task in a chapter counts until the capstone before it is claimed.
- Text that says the opposite: `welcome.start` ("Nothing is locked"), `welcome.stages` ("Skip ahead any time
  you like"), `homestead.gate` ("You can start it any time").
- Player experience: one of them wants Mekanism or AE2. Every quest in "6 · Electric Age" shows as locked.
  To open it they must tame a horse, build a barn, catch a Blaze, run a train, build frogports, an alternator,
  a Metal Press, a Crusher, fly a horse to another town in an airship and build 4 Modular Accumulators.
  `electric.osmium` sits 48 quests deep. Capstones need most of each chapter: homestead 20 of 22, brass 20 of 30,
  electric 25 of 41.
- Fix (pick one):
  1. Remove the 8 cross-chapter deps. Keep the order with the "Next on the Main Path" lines that are already there.
  2. Or set `progression_mode` to `"flexible"` in `tools/gen_quests.py` so tasks count early.
  3. Or keep the locks and make them honest: change `welcome.stages` to "Items are never locked. Main Path
     chapters open one after the other." and thin every capstone to 3 or 4 core quests.
- Also: the stage toasts still say "Brass and Rail unlocked!", "Steam and Steel unlocked!", "Endgame unlocked!"
  (`overrides/config/progressivestages/stages/{brass,steel,endgame}/progression.toml`). Change to
  "Chapter 3 complete!" style.

### M3. `homestead.halter` needs a lead in the first hour, and pays leads back
- Task: `minecraft:lead` x1. Text: "A lead is string and a slimeball. Check EMI." Reward: 2 leads.
- Player experience: no slimes near a new ranch. The only other recipe needs Star Worm Goop (underground,
  never explained here). This quest is on the only line to the capstone:
  `halter -> paddock -> feed/water -> stall -> gate`. Chapter 1 stalls on quest 6. The reward is the item they
  had to own already. `horse_training.halter` has the same task and the same reward.
- Fix: add `["item","minecraft:lead",2]` to `homestead.horse` rewards. Change the `homestead.halter` reward to
  `["item","minecraft:white_carpet",8], ["item","minecraft:iron_nugget",4], ["item","minecraft:name_tag",1]`
  (two halters' worth, any dye). In `horse_training.halter` make the lead task
  `["check","Lead your horse on a lead"]`.

### M4. Homestead can not be finished without an ocean, and no shop helps
- `homestead.bucket` (dried kelp x8), `homestead.leather` (Refined Leather x12 = 3 kelp),
  `homestead.water` (Water Trough = 5 dried kelp) are all required for `homestead.gate`.
- Player experience: an inland spawn means a long sea trip before the first chapter can end. No shop sells kelp,
  a trough or Refined Leather. Buying the 256 Spur tack set does not help: `homestead.saddle` still depends on
  `homestead.leather` (12 Refined Leather in the inventory).
- Fix: `homestead.horse` reward add `["item","minecraft:dried_kelp",16]`. Remove `leather` from
  `homestead.saddle` deps (keep it as a side branch). Add to `feed_shop`: "2 Water Troughs" for 2 Sprockets,
  "8 Refined Leather" for 3 Sprockets. Add to `seed_shop`: "16 Kelp" for 1 Sprocket. Add one line to
  `homestead.saddle`: "No leather yet? The Feed and Tack Shop sells a full set."

### M5. Chapter 2 needs a Nether fortress, the book calls the Nether "a late goal"
- `mechanical.blaze` ("Catch a Blaze", a trip to a Nether fortress) and `mechanical.gate` (Blaze Burner).
  Everything after chapter 2 hangs on it. `steel.blast` also needs nether bricks.
- `exploration.nether` says: "A late goal. Only if you want it."
- `bundle_workshop.hub` gives a Blaze Burner as a prize. But slot `s6` wants 16 Brass and `s11` wants
  Electron Tubes. Both need a Blaze Burner first. The prize is something they must already own.
- Player experience: a cosy horse-and-farm couple hits a combat wall two hours into Create, with no other way.
- Fix: add a shop quest in `building_shop`: "Blaze Burner" for 1 Crown, reward `create:blaze_burner` x1, and
  "32 Netherrack" for 2 Sprockets. Add to `mechanical.blaze`: "Not ready for the Nether? The Building Shop sells
  a Blaze Burner." Change `exploration.nether` line 1 to "You need the Nether for Blazes, quartz and nether brick."
  In `bundle_workshop.hub` swap `create:blaze_burner` for `create:mechanical_crafter` x9.

### M6. `brass.boiler` depends on an optional quest that has nothing to do with it
- `brass.boiler <- brass.accu`. `accu` is flagged optional and needs electrum wire from a Tesla Coil.
  `brass.gate` needs `boiler`, so the "optional" Modular Accumulator, the Electric Motor and the Alternator
  are all forced before a steam boiler made of tanks and a pump.
- Fix: `brass.boiler` deps -> `["bcasing"]`. Move it to `[6, 3]` so the line does not cross the electric row.

### M7. The tree hides things you need on the way to a capstone
The quest is open, but its recipe needs something from a branch that is not a dep. The player finds out in EMI.
- `steel.light` (Heavy Engineering Blocks need electrum): add dep `kiln`. `light` is needed for `press`,
  `crusher` and `gate`.
- `steel.capacitor` (needs lead plates): add dep `ores`. Needed for `gate`.
- `steel.thermo` (needs steel ingots) sits before `steel.steel`: change deps to `["kiln", "steel"]`.
- `brass.alt` ("It is built in Mechanical Crafters, so make those first"): add dep `crafter`.
- `homestead.pot` (5 iron ingots and a water bucket) hangs off `food`, before `iron` and `bucket` are
  mentioned: add dep `bucket`.
- `horse_care.water` (Block O'Water: ender pearl and gold) is needed for the `routine` capstone of a
  beginner chapter: remove it from `routine` deps, or change the reward of `horse_care.needs` to include
  `minecraft:ender_pearl` x1.

### M8. `steel.gate` pays less than the capstone before it
- `brass.gate`: Gold Backpack + Advanced Magnet Upgrade. `steel.gate` (one chapter later): Gold Backpack +
  plain Magnet Upgrade. `mechanical.gate` already gave a plain Magnet Upgrade.
- Player experience: the reward for the longest chapter so far is a duplicate and a downgrade.
- Fix: `steel.gate` rewards -> `sophisticatedbackpacks:stack_upgrade_tier_2` x1,
  `sophisticatedbackpacks:tool_swapper_upgrade` x1, `immersiveengineering:toolbox` x1, coins 384, xp 400.

### M9. Metal tasks demand one mod's version where any would do
The pack has no config that turns off duplicate ores, so both mods' lead ore spawn.
- `steel.ores`: `immersiveengineering:raw_lead` x4. Mining a Mekanism lead ore gives `mekanism:raw_lead`. No tick.
- `electric.ores`: `mekanism:ingot_lead` x8. Lead smelted from Immersive ore does not count.
- `bundle_engineer.s4`: GIVE `immersiveengineering:wire_copper` x16. `createaddition:copper_wire` (given by
  `brass.rolling`) does not count.
- `bundle_engineer.s1`, `steel.steel`, `steel.gate`: Immersive steel only. `electric.steel` tells the player the
  two steels are the same thing.
- Fix: lead tasks -> `["check","Have 4 raw lead (any mod)"]` / `["check","Have 8 lead ingots (any mod)"]`.
  Add "Immersive Engineering" to the three steel titles or subtitles. `bundle_engineer.s4` title ->
  "Copper Wire (Immersive Engineering)" and a line "Cut a copper plate with Wire Cutters."

### M10. Two tomatoes, two onions, two oats: the quest wants one exact kind
- `col_crops.c6` / `c8` and `col_seeds.c5` want the Farmer's Delight tomato, onion and tomato seeds.
  `seed_shop.charm` sells the Farm & Charm tomato. Both cook the same.
- `farm.grains` wants `farm_and_charm:oat` x32. The horse path hands out `swem:oat_seeds` (`homestead.seeds`,
  `horse_care.seeds`, `seed_shop.horsefeed`). A player grows a field of the wrong oat. `col_seeds.c9` same.
- Fix: `col_crops.c6` -> `["check","Hold a tomato (either kind)"]`, same for onion and tomato seeds.
  `farm.grains` title -> "Barley and kitchen oat", add line "This is the Farm & Charm oat. Horse oat is a
  different plant."

### M11. The Shipping Bin eats the bucket
- `animals.milk`: "A bucket of milk sells for 2 spurs." `market.first_sale` and `guide_economy.p2` list milk too.
- `shipping_bin.js` calls `stack.shrink(count)` and gives nothing back. A bucket is 3 iron ingots.
- Player experience: sell 5 milk, get 10 Spurs, lose 15 iron. Feels like a trick.
- Fix (script): after `stack.shrink(count)`, if `stack.id` is `minecraft:milk_bucket` give back
  `minecraft:bucket` x count. Or remove `minecraft:milk_bucket` from `RR_FIXED` and delete the three lines.
  Until then change `animals.milk` to "Do not sell milk buckets. The bin keeps the bucket. Make butter."

---

## Should fix

### S1. The same goal is paid in several chapters (the seams between writers)
| Goal | Quests |
|---|---|
| Claim your land | `welcome.claim`, `getting_started.claim`, `ranch_building.claim` (same tick label) |
| Build a Shipping Bin | `welcome.bin`, `market.ship` |
| Sell something | `welcome.sell`, `homestead.bin`, `market.first_sale`, `market.best`, `kitchen.sell`, `farm.cook` |
| Brush | `homestead.brush`, `horse_training.brush` (both give 8 sugar cubes) |
| Halter and lead | `homestead.halter`, `horse_training.halter` |
| Hay seeds, bales, Quality Bale | `homestead.seeds`/`hay`, `horse_care.seeds`/`hay`/`quality` |
| Ride 1000 blocks | `horse_training.trail`, `trail_riding.km1` |
| Whistle | `horse_training.whistle`, `trail_riding.whistle` |
| Tack room / racks | `horse_care.tack_box`, `horse_stable.tackroom`, `horse_stable.tackbox`, `town_building.stable` |
| Barn and stalls | `homestead.stall`, `horse_stable.plan`..`stallkit`, `town_building.barn`/`stable` |
| Riding arena | `horse_stable.arena`, `town_building.arena` (same tick label) |
| Breed a foal | `horse_care.breed`, all of `horse_breeding` |
| Kitchen room | `ranch_building.kitchen`, `home_decor.kitchen` (same tick label) |
| Bedroom, living room, lights | `ranch_building.bed`/`living`/`lights`, `home_decor.bedroom`/`living`/`lights` |
| Home waystone | `ranch_building.waystone`, `getting_started.waystone`, `exploration.waystone`, `trail_riding.waystones`, `town_building.waystone` |
| Backpack | `getting_started.bag`/`bag_up`, `storage.backpack`/`crafting` |
| Vendor | `brass.vendor`, `market.vendor`, `town_building.vendors` |
| Bank | `market.bank`, `town_building.bank` |
| Cooking Pot | `homestead.pot`, `kitchen.pot` |
| Meteorite compass | `electric.compass`, `exploration.meteorite` |
| Calendar | `farm.calendar`, `exploration.seasons` |
| Lunch Basket | `exploration.basket`, `trail_riding.lunch` |

Fix: keep the first one as the teaching quest. Turn each later one into a pointer ("You did this in Homestead.
Next step: ...") with a new task one step further, or delete it. Biggest wins: drop `horse_care.breed`,
`trail_riding.whistle`, `ranch_building.kitchen`/`bed`/`living` (leave rooms to Home Decor), `market.ship`.

### S2. Side chapter order hides horses and buries Getting Started
- Current order: Horse Training, Horse Care, Kitchen, Farm, Ranch Building, Market, **Getting Started (7th)**,
  Horse Breeding, Stable and Arena, Winery, Fishing, Animals, Home Decor, Town Building, Storage, Exploring,
  Gear, **Trail Riding (last)**.
- Player experience: `welcome.next` sends them to Getting Started and they have to hunt for it. The five horse
  chapters sit at slots 1, 2, 8, 9 and 18. Training comes before Care.
- Fix `order`: getting_started 0, horse_care 1, horse_training 2, horse_stable 3, horse_breeding 4,
  trail_riding 5, farm 6, animals 7, kitchen 8, winery_brewery 9, fishing 10, market 11, ranch_building 12,
  home_decor 13, town_building 14, storage 15, exploration 16, combat_gear 17.

### S3. Shops want exact coins, rewards pay in the biggest coin
- Example: `feed_shop.timothy` costs 2 Sprockets. A 64 Spur reward arrives as 1 Cog. The player must open
  Market and Trade, run `x_cog_sprockets`, claim it, go back to the shop. From a Crown it is two swaps.
- `market.bank` fixes this but needs a Precision Mechanism and an Electron Tube (chapter 3).
- Fix: give `numismatics:bank_terminal` x1 as a reward of `market.cog` (replace the third plain backpack there).
  And price every shop quest in Sprockets or Cogs only, never Bevels (`building_shop.sand`, `clay`, `seed_shop.veg`).

### S4. Coins have nothing to buy after the first evening
- Quest coins per player: 135,855 Spurs (main 37,568, side 25,943, bundles 19,176, collections 52,792).
  Rewards are per player, so the team gets double.
- Most expensive shop quest: 256 Spurs. Welcome + Homestead alone pay 1,280 per player.
- Realistic bin income: early 30 to 150 Spurs a day (some bread at 3.25, steak at 6.25). Mid game 300 to 1,500
  with a mixed kitchen. So early on quests are about 90% of income, and from chapter 3 on coins only pile up.
  `endgame` pays 14,592 Spurs and `col_perfection.perfect` pays 8 Suns with nothing to spend them on.
- This is the old complaint ("collections just gives you cogs") in a new place.
- Fix: add a fifth shop chapter "Rare Goods" with real sinks. Suggested: SWEM All XP Potion 4 Cogs,
  Shining Amethyst Shard x4 3 Cogs, Star Worm x8 2 Cogs, Name Tag x2 1 Cog, Ender Pearl x4 2 Cogs,
  End Stone x32 2 Cogs, Blaze Burner 1 Crown, Netherite Upgrade Template 2 Crowns, a random plushie 1 Cog,
  Totem 4 Crowns, Elytra 2 Suns. Then cut late coin rewards (endgame 1024 to 2048 each) by half and add items.

### S5. Backpacks, waystones and warp stones are handed out again and again
- Per player: basic backpack x3 (`homestead.stall`, `horse_care.routine`, `market.cog`), iron x5, gold x6,
  diamond x4, netherite x2. Waystone in 12 quests. Warp Stone in 7 quests (it never runs out, one is enough).
  `brass.ranchline` and `brass.gate` both give a Warp Stone in the same chapter.
- Side effect: `storage.backpack`, `iron_pack`, `gold_pack` and `diamond_pack` tick themselves from Main Path
  rewards. The Storage chapter never gets to teach the craft.
- Fix: keep backpacks at `homestead.stall` (basic), `mechanical.gate` (iron), `brass.gate` (gold),
  `electric.gate` (diamond). Replace the others with upgrades: `refill_upgrade`, `restock_upgrade`,
  `advanced_pickup_upgrade`, `tool_swapper_upgrade`, stack upgrades. Keep one Warp Stone
  (`getting_started.waystone`) and swap the other six for `waystones:warp_scroll` x3.

### S6. Horse armor is given away, with no word on how to wear it
- `horse_stable.racks` cloth, `bundle_stable.hub` iron, `brass.gate` gold, `flight.gate` + `col_tack.done` +
  `col_horse.done` diamond, `col_perfection.perfect` netherite, `endgame.town` amethyst.
- SWEM armor only goes on over a full Adventure tack set (`guide_horses.p6`). `brass.gate` does not say so.
  Player gets Gold Horse Armor, tries it, nothing happens.
- The `col_tack.a1`..`a8` ladder ("each tier is crafted from the one before") ticks itself from these rewards.
- Fix: `brass.gate` -> replace armor with `swem:adventure_saddle`, `adventure_bridle`, `adventure_blanket`,
  `adventure_girth_strap` and add the line "Adventure tack is what lets a horse wear armor."
  `flight.gate` and `col_horse.done` -> drop the diamond armor (give `swem:all_xp_potion` x4).

### S7. `flight.gate` is a battery quest with an Elytra on top
- Title "Capstone: Battery bank", task `createaddition:modular_accumulator` x4. Nothing to do with flying,
  and it repeats `brass.accu`. Reward: Elytra + Diamond Horse Armor.
- Player experience: they just built an airship that can carry a horse. The prize makes it pointless.
- Fix: task -> `["check","Land your airship at home with a horse on board"]` (or make `horsebox` the `gate`).
  Reward -> `aeronautics:white_envelope` x64, `aeronautics:adjustable_burner` x2, `waystones:waystone` x1,
  coins 512. Keep the Elytra for `col_perfection.perfect` only. Move the accumulators to `electric.heat` text.

### S8. Two bundles skip the chapter they belong to
- `bundle_fish.hub` gives the Neptunium Fishing Rod for 11 easy hand-ins (4 bass, 8 cod, 8 ink sacs...).
  That is the task of `fishing.master`, and `fishing.neptune` calls Neptune's Bounty "the rarest catch".
  Fix: prize -> `aquaculture:gold_fishing_rod`, `aquaculture:tackle_box`, `aquaculture:double_hook`,
  `aquaculture:worm_farm`, `aquaculture:neptunium_ingot` x1.
- `bundle_workshop.hub` gives 64 track, 2 stations and Train Controls. `brass.track` and `brass.station` tick
  themselves, so the player never learns sequenced track. Fix: prize -> `create:railway_casing` x8,
  `create:schedule` x2, `create:mechanical_crafter` x9, `create:rotation_speed_controller` x1.

### S9. Chapters contradict each other
- Halter: `homestead.halter` "It is only for looks." `horse_training.halter` "for leading and tying up. It is
  not for riding." `guide_horses.p5` "goes in the bridle slot. Use it for leading." Homestead then makes the
  "only for looks" item a required step. Fix `homestead.halter`: "A halter goes on the head. Use it to lead
  and tie up. Any color." and make the tick optional or keep only the lead part.
- Feeding: `homestead.hay` "One Quality Bale feeds one horse for a day." `homestead.feed` "Place a bale."
  `horse_care.hay` "about 4 of these bales a day". `horse_care.sweet` "Hay alone is not enough." Fix
  `homestead.feed`: "A plain bale is a quarter of a day. A Quality Bale is a full day. Grain comes later in
  Horse Care."
- Plushies: `home_decor.plush` says "Sewing Machine" (the real in-game name). `col_plushies.m1`,
  `bundle_decor.set_c` and `bundle_decor.hub` say "plushie Workbench". Searching EMI for "workbench" finds the
  Immersive Engineering one. Fix: use "Sewing Machine" everywhere.
- Nether: see M5.
- Brewing station: `col_drinks.m4` says the Brewery bundle gives the copper station, `winery_brewery.whiskey`
  says upgrade with a Sentry template. Both true; add "or win one in the Brewery bundle" to `whiskey`.

### S10. Same name, two different blocks, and the text does not warn you
Farmer's Delight and Farm & Charm both have a Cooking Pot, Cutting Board and Stove. SWEM and Farm & Charm both
have a Water Trough and a Pitchfork. Farming for Blockheads and Farm & Charm both have a Feeding Trough and a
Chicken Nest. Create and Farm & Charm both have Dough.
- Good examples already in the book: `kitchen.fcboard`, `animals.autofeed`, `col_crops.c6`.
- Missing: `homestead.water` and `animals.water` (which trough), `horse_care.pitchfork` and `farm.fertsoil`
  (which pitchfork), `mechanical.bread` and `kitchen.dough` (which dough), `animals.nest` vs `animals.coop`.
- Fix: put the mod in the title or subtitle each time, for example "Water Trough (SWEM, for horses)".

### S11. H and G are horse keys and voice-chat keys
- Only `getting_started.voice` mentions it, at the end of a side chapter: "G and H are also the horse speed
  keys. Change them in Options."
- Player experience: first ride, press G to slow down, a voice-chat group window opens.
- Fix: ship default keybinds with the pack (move Voice Chat group to another key). If not, add the warning to
  `homestead.ride` and `horse_training.gaits`, where the keys are first used.

### S12. Nearly half the side quests are honour-system ticks, some with the biggest payouts
- Check-only quests: side 158 of 341, main 32 of 213. 3,104 Spurs per player can be claimed by only ticking
  boxes (Town Building 688, Trail Riding 504, Ranch Building 424, Stable 384).
- Biggest single ticks: `exploration.end` 1024, `exploration.ancient_city` 512, `horse_breeding.herd` 512,
  `horse_stable.opening` 512, `town_building.town` 512, `trail_riding.capstone` 512.
- For this couple the honour system is fine for building and riding. It is weak where the game can check.
- Fix: extend the generator with FTB Quests' `dimension` task (Nether, End) and `advancement` task (tame,
  breed, sleep). Until then, where a real item proves it, use it: `horse_stable.doors` (any stall door is a
  tag, so keep the tick), `trail_riding.bags` (keep), `exploration.village` -> item `minecraft:emerald` x1,
  `horse_care.shavings` -> keep. Lower `exploration.end` to 256 + items.

### S13. Late Main Path text is too dense for a dyslexic reader
- Everything passes the 6-line rule. But lines of 80 to 94 characters and 65 to 80 words per quest are common
  from chapter 4 on. Worst: `endgame.fission` (80 words), `endgame.quantum` (78), `endgame.ignite` (77),
  `electric.miner` (77), `steel.crusher` (76), `endgame.matrix` (76), `steel.improved` (76), `endgame.sps` (74),
  `endgame.fuel` (72), `flight.levitite` (71), `flight.blend` (71), `horse_care.shavings` (69).
  Count of quests with 65+ words: endgame 7, steel 6, flight 6.
- Jargon left unexplained on first use: "su" (36 quests), RPM, FE, "multiblock", "sequenced assembly",
  "mB" (`endgame.antimatter`), "GFE" (`endgame.ignite`), "tag filter with c:ores" (`electric.miner`),
  "Hohlraum", "Rotary Condensentrator", "F3" (`trail_riding.km1`), "tank controls" (`horse_training.cones`).
- Fix: one fact per line, cap lines near 60 characters, split the 12 quests above in two (build / use).
  Move parts lists ("13 Heavy Engineering, 9 Radiator Blocks...") out; the manual shows them.
  `electric.miner`: replace the tag line with "Add a filter. Pick 'Tag'. Type c:ores. That means every ore."

### S14. Layout problems you can see without opening a quest
- `steel`: the capstone `gate` is at x 17 in the middle; `arc` and `gadgets` sit at x 22 beyond it.
  Three crossings. `improved -> arc` is 10.4 long and cuts across `light`, `survey` and `excavator` lines.
  Fix: move `gate` to `[24, 0]`, `arc` to `[20, -1]`.
- `farm`: five lines longer than 6 run into `harvest` (`greenhouse -> harvest` 10.3, `rice -> harvest` 9.5),
  three crossings, `compost -> market` runs through `richsoil`. Fix: `harvest` deps -> `grapes`, `fertilizers`,
  `fertsoil` only; hang `greenhouse` and `rice` off the top row as leaves.
- `storage`: `base` at `[2,-2]` fans out to 9 upgrades on two rows. The lines run through the siblings, so it
  reads as a chain `pickup -> magnet -> feeding -> refill`. Fix: stack the upgrades in a column right of `base`,
  or chain them for real.
- `horse_care`: `water -> routine` (6.7 long) runs through `sweet` and `grainbin`; `needs -> shavings` runs
  through `feeder`.
- `horse_stable`: `paddock -> opening` is 9.2 long through `washbay` and `arena`; `plan -> tackroom` through
  `bars`.
- `combat_gear`: `grave -> capstone` is 11.2 long and runs through `obituary`.
- `market`: the eight coin-change squares hang from `change` with three backward lines and two crossings over
  `vendor -> stall`. Fix: move the row to y 7 and put `change` at `[5, 5]` above the middle.
- `mechanical`: `press -> harvest` (6 long) crosses `belt -> funnel` and `bread -> bakery`; `press -> saw` runs
  through `goggles`.
- `horse_breeding`: 16 wide, 3.5 tall, one line of 7. Fold it.
- `guide_engineering`: a single straight row of 8.
- `homestead`: fine, but `bin -> gate` is a 9.4 long diagonal.

### S15. Rewards that tick the next quest for you
The reward is exactly the next quest's only task, so that quest completes without the player doing it.
- `homestead.gate` and `mechanical.goggles` both give `create:wrench`; `mechanical.wrench` asks you to craft one.
- `mechanical.saw` gives a Mechanical Drill; `mechanical.drill` asks for one.
- `winery_brewery.pot` gives a Fermentation Barrel; `winery_brewery.wine` asks for one.
- `winery_brewery.dry` gives a Tea Kettle; `winery_brewery.tea` asks for one.
- `combat_gear.bow` gives a Quiver; `exploration.quiver` asks for one.
- `getting_started.waystone` gives a Warp Stone; `exploration.warp_stone` asks for one.
- `mechanical.bakery` and `brass.kitchen` each give another Cooking Pot (already made in `homestead.pot`).
- Fix: give the machine as the reward of the quest that teaches it (two for the price of one), or give
  the materials one step ahead instead of the finished item.

### S16. Collections: every single entry still pays only coins
- 354 of the 416 collection quests pay 16 Spurs (Tack 8) and XP. Row and final prizes are real items, which
  is a big improvement. But ticking 8 crops to see "16 Spurs" eight times is the exact old complaint.
- Fix: drop the per-entry coins. Give a tiny themed item instead (crops: 4 bone meal; fish: 2 worms; foods:
  1 bowl or sugar; drinks: 1 wine bottle; plushies: 1 thread; minerals: 4 torches; machines: 2 shafts).
- `col_tack.done` has a tick with no label (`["check"]`). Add "Claim the collection prize".
- `col_tack.c0`..`c11` are honour ticks ("Own a Western saddle in any colour"). Good for colour, fine as is.

### S17. Bundle slot text is wrong for half the bundles
- Every slot says "You get paid right away. It pays more than the Shipping Bin."
- The bin refuses everything in `bundle_workshop`, `bundle_engineer`, `bundle_airship`, `bundle_decor`,
  most of `bundle_stable` and the coins and gems of `bundle_vault`.
- Fix for those: "Hand in N. You get coins right away. The big prize comes when the bundle is full."
- Payouts were checked against bin prices and are fair everywhere (bread x16: bin 52, bundle 128;
  Beef Stew x4: bin 45, bundle 96; diamonds x4: bin 64, bundle 160). `bundle_airship.s9` (2 Gyroscopic
  Mechanisms, a 5-loop assembly, for 96) is the weakest; raise to 192.

### S18. Market chapter asks for chapter-3 parts with no warning
- `market.vendor` (Brass Casing, Electron Tube) and `market.bank` (Precision Mechanism, Electron Tube) sit two
  steps into a "do any time" chapter. `bank` says what it needs; `vendor` does not.
- Fix: add to `market.vendor`: "Needs brass parts. See 3 · Brass and Rail." Or reward a Vendor from
  `market.crown` so the trading quests open early.

### S19. `exploration` pointers that leave the player guessing
- `exploration.quiver`: "You cannot craft it. Some skeletons carry one. You will not see them on Easy."
  Add: "The Bow quest in Gear and Protection gives you one."
- `exploration.globe`: "The Wandering Trader sells it." Add: "The Decor Shop sells one too."
  (`ranch_building.decor` also gives one.)
- `trail_riding.whistle`: "Look up the recipe in EMI. It needs a star worm." Add where: "Star Worm Cobble is
  underground. See the Horses guide, page Materials."

### S20. Feed and Tack Shop sells only brown
- Halter, saddle, bridle, both sets and the saddle bag: "Brown." This is what the players complained about.
- SWEM has a re-dye recipe (`dye_halter_brown` etc.), and `guide_horses.p9` says so.
- Fix: replace "Brown." with "Brown. Craft it with any dye to change the colour." Add "Any dye x16" pack.

### S21. Chapter 3 capstone asks for far too much of the chapter
- `brass.gate` needs `ranchline` (a working train line), `boiler` and `frog` (Create 6 package network).
  With M6 unfixed it also needs the whole electric row. That is 20 of 30 quests, the highest share after
  Homestead. Same shape in `electric.gate` (Digital Miner, x4 ore line and an AE2 Crafting CPU).
- Fix: `brass.gate` deps -> `boiler`, `station`. `electric.gate` deps -> `enrich`, `me`.

---

## Nice to have

- **N1. Spelling and colour codes change between writers.** "colour" in the horse, trail and tack chapters,
  "color" in homestead, getting_started, home_decor, flight. Keys are `&e` in homestead and getting_started,
  `&6` in horse chapters and guide_horses. Pick one of each.
- **N2. Three guides have no subtitle:** `guide_engineering`, `guide_mekanism`, `guide_ae2`. And `guide_horses`
  pages have no deps while every other guide chains p0 -> p1 -> ... Make them all free pages.
- **N3. Capstone names differ per chapter:** "Homestead complete (Chapter milestone)", "Master of Machines
  (Chapter 2 complete)", "Master Engineer (Chapter 4 capstone)", "Capstone: Battery bank". Use one pattern.
- **N4. Titles that do not say what to do:** `homestead.iron` "Iron age", `mechanical.speed` "Gear up",
  `flight.firstmove` "It moves!", `flight.handle` "Hold on tight", `flight.altitude` "How high am I?",
  `flight.nav` "Find the way", `horse_breeding.love` "Matchmaking", `horse_breeding.pregnant` "Expecting",
  `winery_brewery.pint` "A cold one", `fishing.junk` "Not all junk", `combat_gear.start` "Dress for it",
  `storage.crafting` "Workshop on your back". The subtitles or tick labels rescue most of them.
- **N5. Side chapters with two unmarked starts:** `horse_training` (`halter`, `brush`) and `storage`
  (`backpack`, `chest`; only the second says where it starts). Add "Start here" to one.
- **N6. Multiblock quests count bricks in your inventory** (`steel.coke`, `steel.blast`, `steel.improved`,
  `endgame.sps`). A player who builds first and reads later never gets the tick. Add "Hold all 27 before you
  build" or use a tick.
- **N7. `trail_riding.visit` "Visit each other's ranch"** assumes two ranches. The couple shares one.
  Change to "Ride to a village and back together".
- **N8. `col_perfection.perfect`** pays 8 Suns at the point where money means nothing. Swap for something to
  show off (a full set of trophies, `swem:trophy_gold`, rare plushies).
- **N9. `market.change` pays 15 Spurs** so you get small coins to practise with. Nice idea, but say so:
  "Here are 15 Spurs in small coins to try it."
- **N10. Reward colour.** Rewards with a fixed colour are fine, but a few read oddly next to "any colour"
  text: `homestead.shelter` red sleeping bag, `horse_breeding.foalcare` white halter, `town_building.arena`
  orange cones and a brown wheelbarrow. Add "dye it any colour" or give dye with it.
- **N11. `steel.dynamo`** says "Create shafts will not turn it." True, but the player now has two water wheels
  and two windmills with the same names. One line in `steel.windmill`: "This is not the Create windmill."
- **N12. `welcome.team`** is good. Add one line: "Rewards are per player. Each of you can claim every quest."
  It explains why both get a backpack and stops arguments over who clicks.

---

## What works well

- **No colour or wood demands left in tasks.** Every tack, halter, envelope, sail, stall door, cone and
  sleeping bag task is a labelled tick ("any colour", "any wood"). Scripted scan found zero offenders outside
  real species (grapes, fish, saplings in the Seeds collection).
- **No hand-in pays less than it is worth.** All 137 one-time give tasks were compared with Shipping Bin prices. All pay
  more than the bin, most of them 2x or better, and milk hand-ins return the bucket. The "16 bread for nothing" problem is gone
  (`bundle_pantry.s0` pays 128 for 52 Spurs of bread).
- **Homestead is a real first two hours.** Horse on the 4th quest, three clear branches (food, horse, iron),
  rewards that feed the next step (seeds, bone meal, fences, a paddock feeder, a backpack at the barn).
- **SWEM text is accurate.** About 40 recipes quoted in the horse chapters were checked against the jar
  (trough, brush, refined leather, halter, whistle, stall doors, pitchfork, Block O'Water, sweet feed, cones,
  barrels, bales) and all match. Horse Care and Breeding explain things the mod never tells you.
- **Text is plain and short** in Welcome, Homestead, all side chapters and the shops: one idea per line,
  no quest over 6 lines, no line over 96 characters.
- **Mechanical Age and Brass teach in the right order** with exact recipes and a practical tip each.
- **Collections have themed rows** with useful row prizes (rods, a worm farm, sprinklers, a cooking pot,
  crushing wheels) and a clear grid. The Fish collection puts the two near-impossible fish in an optional bonus.
- **Bundles give real prizes** (greenhouse kit, Mob Catcher, copper brewing station, feeding backpack).
- **`flight` hands out End Stone** in three rewards so nobody has to visit the End to make Levitite Blend,
  and says so in `flight.blend`.
- **Coin change quests are free, fair and repeatable.** No shop item sells back for more than it costs, and no
  repeatable loop prints money (closest: `seed_shop.veg` potatoes baked and sold, +10 Spurs a go, capped).
- **Checker is clean:** all ids valid, no overlaps, no missing deps, no "locked/unlocked" wording left in
  quest text (only the stage toasts, see M2).

---

## Pacing notes

- **First 2 hours:** good. Welcome (9 quests, 8 ticks, 376 Spurs and a kit) then Homestead. The stall points
  are M3 (lead) and M4 (kelp). Fix those two and chapter 1 flows.
- **Hours 2 to 6:** Mechanical Age is the best-written tech chapter. It ends at a Nether fortress (M5).
- **Where they will get bored:** Steam and Steel (36 quests, eight 27-brick or 5x3x3 multiblocks) stands
  between Create trains and airships for no in-game reason. Electric Age and Endgame are complete Mekanism and
  AE2 manuals; fine as opt-in, wrong as a forced line (M2).
- **Feels like a checklist, not a guide:** Ranch Building, Home Decor, Town Building (42 of 53 quests are
  ticks), the 12 bundles' slot texts, and the collections' entries.
- **Horse content:** excellent once found, easy to find in Homestead, scattered in Side Chapters (S2).

---

## Scores by group

| Group | Score | Why |
|---|---|---|
| Welcome | 8 | Short, clear, quick wins. Loses points for promising "skip ahead any time" (M2). |
| Shop | 6 | Fair prices, no exploits. Exact-coin friction, brown-only tack, nothing for kelp, blazes or late game. |
| Main Path | 6 | Chapters 1 to 3 are strong guides. Hard chain, Nether in chapter 2, odd deps, a battery capstone for Flight, dense late text. |
| Side Chapters | 7 | Horse, kitchen, farm and winery chapters are accurate and warm. Heavy overlap between writers, bad order, 46% ticks. |
| Bundles | 7 | Fair payback and real prizes. One impossible slot, one circular prize, two prizes that skip a chapter. |
| Guides | 7 | Handy short reference. Repeats chapter text, three have no subtitle, one contradicts Homestead on halters. |
| Collection | 7 | Good rows and prizes. One impossible entry blocks Perfection; entries still pay only coins. |
