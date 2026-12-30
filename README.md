# Ranch & Rails

A Minecraft 1.21.1 (NeoForge 21.1.268) modpack: SWEM horses, Create and Create Aeronautics, heavy tech
(Immersive Engineering, Mekanism, AE2), cozy farming, cooking and home decor, a coin economy with a
shipping bin, and an FTB Quests book that guides without locking anything.

The world is a normal world. Dirt, wood and stone are just there. The quest book suggests an order; nothing is locked.

## What's in the box

| Path | What it is |
| --- | --- |
| `pack/mods.json` | The mod list you edit: name, source (Modrinth slug or CurseForge id), side |
| `pack/mods.lock.json` | Exact files the build uses: version, date, download URL, SHA-1 |
| `pack/registered-items.json` | Every item id registered on the test server. Used to check quests, stages and scripts |
| `pack/item-index.json` | English item names read from the mod jars (used for quest titles) |
| `overrides/config/progressivestages/stages/` | The six main-path stage locks (generated) |
| `overrides/config/ftbquests/quests/` | The questbook (generated) |
| `overrides/kubejs/` | Shipping bin block, selling script, recipes, textures |
| `tools/` | Build, check, generate and export scripts |

## Install

**Players (CurseForge app):** Create → Import → pick `RanchAndRails-<ver>-curseforge.zip`.

**Players (Prism Launcher or Modrinth app):** import `RanchAndRails-<ver>.mrpack`. Some mod links point at
CurseForge's file server. Prism accepts that; if the Modrinth app refuses, use Prism or the CurseForge zip.

**Server:** unzip `RanchAndRails-<ver>-server.zip`, accept the Minecraft EULA in `eula.txt`, run `./start.sh`.
The first run installs NeoForge. Give it at least 8 GB of RAM (`user_jvm_args.txt`). `allow-flight=true` is set
on purpose so airship passengers don't get kicked for flying.

These zips bundle third-party mod jars. They're for our private server group only. Don't post them publicly.

## Auto-update (Prism Launcher)

Players import `RanchAndRails-Prism-autoupdate.zip` into Prism once (Add Instance → Import → pick the zip).
Download it here: https://github.com/shadowflee3/ranch-and-rails/raw/main/prism/RanchAndRails-Prism-autoupdate.zip
(Prism's Import box also takes that link directly.) It only holds the launcher settings and the small updater, no mods.
Every time they press Play, Prism runs `packwiz-installer-bootstrap.jar` first. It reads
`packwiz/pack.toml` from GitHub and downloads only what changed. No jars are stored in this repo: each
`packwiz/mods/*.pw.toml` holds the mod's official download link and its sha1, which the installer checks.

Pack URL: `https://raw.githubusercontent.com/shadowflee3/ranch-and-rails/main/packwiz/pack.toml`

Moving from an old instance: copy `options.txt` (keybinds and settings) from the old instance's
`.minecraft` folder into the new one.

### Shipping an update

```sh
# 1. make the change (mods.json, quests-src/, overrides/ ...) and run the rebuild steps above
python3 tools/packwiz.py 1.1.1     # rewrite packwiz/ and the Prism zip with the new version
git add -A && git commit -m "1.1.1: what changed"
git push                           # players get it next time they press Play
```

Then copy the same changes to the server (mods/, config/, kubejs/) and restart it, or players and the
server will not match. Quest-only and KubeJS-only changes can go live without a restart
(`ftbquests reload`, `kubejs reload server-scripts`).

Test before pushing: serve `packwiz/` with `python3 -m http.server 8765` and run
`java -jar packwiz-installer-bootstrap.jar -g -s client http://127.0.0.1:8765/pack.toml` in an empty folder.

## Rebuild after changing the mod list

```sh
python3 tools/build.py resolve     # pick exact 1.21.1 NeoForge files (+ required libraries) -> mods.lock.json
python3 tools/build.py download    # fetch into cache/ and verify hashes
python3 tools/build.py check       # open every jar, confirm every required dependency is present
python3 tools/items.py             # rebuild pack/item-index.json
python3 tools/gen_stages.py        # regenerate stage locks
python3 tools/gen_quests.py        # regenerate the questbook (fails if any item id isn't registered)
tools/testboot.sh cmds.txt         # boot a test server, run console commands from cmds.txt, stop
python3 tools/export.py 1.0.1      # write dist/ zips
```

`registered-items.json` comes from a test-only KubeJS script on the test server
(`kubejs/server_scripts/zz_test_dump_items.js`, not shipped). Re-export it after adding mods.

## How the pack works

### Main path and stages (nothing is locked)

Item gating was turned off on 2026-11-29 at the owner's request: every mod and item is usable from the start.
The Main Path is a recommended order and a guide. Each main chapter still ends with a capstone quest whose reward
is a ProgressiveStages stage (`rr:mechanical` ... `rr:endgame`); the stage only shows a "Chapter complete!" toast.

`tools/gen_stages.py` writes `stage.toml` and `progression.toml` for each stage and no `rules.toml` (that is the
lock list; `LOCKS_ON = False`). Since 1.17.1 the stages also have no `dependencies`, so a team that finishes the
chapters in any order still gets each stage and its toast. Set `LOCKS_ON = True` to bring back the old locks and
the chain of dependencies.

### Shipping bin and economy

* Craft: slabs on top, planks around a chest.
* Right-click with a stack to sell it. You're paid in Numismatics coins at the next sunrise (or next login).
* Prices: raw crops 0.25 spurs, cooked food by nutrition and saturation, wine 12, beer 8, whiskey 20, tea 5.
* Daily cap per item: 512 for crops and seeds, 128 for everything else. Stops Create farms flooding the economy.
* Coins: Spur 1, Bevel 8, Sprocket 16, Cog 64, Crown 512, Sun 4096.
* Admin check: `/rrship price <item id>` prints the price and cap.

### Questbook layout

65 chapters, 1,443 quests, in folders like the Society: Sunlit Valley book: Welcome, Shop, Main Path,
Side Chapters, Bundles, Guides and Collections. Every chapter is open from the start.

The source of truth is `quests-src/<chapter>.json`. Run `python3 tools/gen_quests.py` to write the
FTB Quests files into `overrides/config/ftbquests/quests/` (text goes in `lang/en_us.snbt`).
`--check` only checks. Regenerating overwrites edits made in game, so edit the JSON, not the game.

### Quest tasks: no click-to-complete

No quest can be finished by clicking. The generator refuses a checkmark task, and refuses a quest with no
task unless it is a reading page (`"info": true`: no task and no reward). Task kinds in the JSON:

| Task | Meaning |
| --- | --- |
| `["item", id-or-filter, n, title]` | Have it in your inventory (you keep it) |
| `["give", id-or-filter, n, title]` | Hand it in (it is taken) |
| `["adv", advancement, title]` | Earn a vanilla or mod advancement |
| `["stat", stat, value, title]` | A stat reaches a value. Distances are in cm: 100000 is 1 km |
| `["look", type, target, seconds, title]` | Look at a placed block or an entity (type `block`, `block_tag`, `entity_type`, `entity_type_tag`) |
| `["use", type, target, title]` | Right-click a block or entity |
| `["biome"/"structure", id, title]` | Visit a biome or find a structure |
| `["ours", check, title]` | Done by our KubeJS checks (below) |
| `["auto", title]` | Completes by itself once every quest it depends on is done (bundle and collection prizes) |

"Any color" and "either kind" use FTB Filter System filters, for example `item_tag(ranchrails:western_saddles)`
or `or(item(a)item(b))`. The pack's own tags are in `overrides/kubejs/server_scripts/quest_tags.js`.

Every id is checked against what a real server registers: `pack/registered-items.json` and
`pack/registered-other.json` (blocks, entities, tags, advancements, stats, biomes, structures). They are
dumped by a test-only KubeJS script on the sandbox server. Re-dump them after adding mods.

**Our checks** (`quest_checks.js`) watch for things FTB Quests can't see on its own, then complete the task
with `ftbquests change_progress <player> complete <task id>`. The task ids come from `quest_check_ids.js`,
which the generator writes. Each check runs once per player (remembered in the player's data).

* Horses, every 5 s, for horses you own within 48 blocks: tamed, tack on (bridle, blanket, saddle, girth strap,
  saddle bag), led on a lead or tied to a post, Speed/Jump/Health/Affinity levels, no missed meals or drinks,
  mare and stallion, pregnant, foals born and grown, a second generation, a herd of 6, a horse on an airship
  (160 blocks up).
* Right-clicking your horse with a golden treat, lapis (coat change) or opened Rose Feed (two horses).
* Out and about: riding 500 blocks from spawn, two riders side by side 300+ blocks out, sleeping in a
  sleeping bag 300+ blocks out, eating a cooked meal 300+ blocks out, all four seasons, being in a team.
* Selling (`shipping_bin.js`): first sale, first cooked sale, 16 cooked in total, 16 cooked in one day,
  3 kinds in one day, a 500 Spur payout.

To add a check: write it in `quest_checks.js` as `rrCheck(player, 'rr_name')`, use `["ours", "rr_name", title]`
in a quest, regenerate. Use `let`, not `const`, inside functions there: Rhino throws "redeclaration" errors
for `const` inside `try` blocks.

## Tested

On a sandbox NeoForge 21.1.268 server, 2026-11-29:

* All 76 files load; every required dependency present (server and client sides checked from jar metadata).
* All 6 stage files pass `progressivestages validate`.
* FTB Quests loads 7 chapter groups, 37 chapters, 285 quests. Every quest item id is a registered item.
* KubeJS: 2 startup and 3 server scripts load with 0 errors; the payout tick runs without errors across a day change.
* Server ready in about 48 seconds after the first boot.

## Not tested yet (needs a real client)

* Chunky pausing when a player joins (the test server has no players). Resuming with nobody on, and after a restart, is tested.
* Client-only mods (Sodium, Iris, Iris Veil Compat, SwemCull, Mouse Tweaks) and the shipping bin texture.
* Right-click selling and the sunrise payout with a real player.
* Whether Create machines can make a locked item (press, mixer, deployer). If they can, remove those recipes in KubeJS or switch to Restage.
* Claiming gate rewards and seeing the stage unlock in game.
* Airships flying over FTB Chunks claims.
* Server RAM with a full stable of SWEM horses.

## Server features

All server-side. Players' launchers don't download any of this. Server-only settings live in `server-overrides/`
(copied into the server zip and the test server, never sent to players).

| Feature | How | Where to change it |
| --- | --- | --- |
| Backups every 6 h, keep 12 (3 days) | Simple Backups | `server-overrides/config/simplebackups-common.toml`; backups go to `simplebackups/` on the server |
| Daily restart 05:00 Pacific, warnings at 10/5/1 min | systemd timer `ranchrails-restart.timer` on the wings host (CT 101) running `/root/ranchandrails/daily-restart.sh`; log `/var/log/ranchrails-restart.log` | the script; it also handles the "container hangs after stop" issue |
| Lag checks | spark: `/spark tps`, `/spark profiler start` / `stop` | admins |
| Whitelist | vanilla, on; shadowflee and LoveHorses1234 added | `/whitelist add <name>` |
| Welcome message, starter kit (first join: bread, torches, bed, Quest Book, Book of Dragons, Engineer's Manual, AE2 Guide), `/rules` | KubeJS `server_features.js` | `RR_RULES`, `RR_STARTER`, `RR_STARTER_BOOKS` at the top of the script. Alex's Mobs gives its own Animal Dictionary. |
| Tips every 20 min | KubeJS | `RR_TIPS`, `RR_TIP_EVERY` |
| AFK after 5 min idle, `/afk` | KubeJS (announces only, no kick) | `RR_AFK_AFTER` |
| Daily login reward: a Sprocket, plus a Cog every 7th day in a row (Pacific days) | KubeJS | `RR_DAILY`, `RR_DAILY_STREAK` |
| `/top`: most earned from the Shipping Bin; `/leaderboard`: playtime, deaths... | KubeJS + FTB Essentials | |
| One-player sleep | gamerule `playersSleepingPercentage 1` | |
| No phantoms | gamerule `doInsomnia false` (saved in the world) | `/gamerule doInsomnia true` to bring them back |
| No explosions or mob griefing in claimed land | FTB Chunks defaults (`def_allow_explosions`, `def_mob_griefing`) | `config/ftbchunks-world.snbt` |
| Block logging: who placed/broke/took what | GriefLogger 9.1.0: `/grieflogger inspect`, `/grieflogger lookup u.<name> t.1d r.20` (filters use a dot since 9.x; `user:`/`time:` are refused) | admins |
| Rollback | None since 1.17.4. The GriefLogger Rollback Addon was removed (it read the wrong database and failed with "no such table: blocks", and GriefLogger 9 turns it off) | admins |
| Vanish | Vanishmod: `/vanish` | admins |
| Staff chat | KubeJS: `/sc <message>` (ops only) | |
| Horse races | KubeJS: `/race start`, `/race finish` (stand on the line), `/race go`, `/race stop`. Everyone within 30 blocks of the start races; top 3 win a Cog / 2 Sprockets / 1 Sprocket | `RR_RACE_PRIZES` |
| Warps | FTB Essentials: admins `/setwarp <name>`, everyone `/warp <name>`, `/listwarps` | |
| World pre-generation, only overnight (01:00-09:00 Pacific) and only while nobody is online | Chunky + KubeJS `chunky_pause.js`: pauses the moment anyone joins, runs only in the night window with the server empty (checked every 10 s, re-sent every 2.5 min, so it also resumes after the daily restart). Progress is logged once a minute. Admins: `/chunky progress`, `/chunky pause`, `/chunky continue`, `/chunky cancel` | `server-overrides/kubejs/server_scripts/chunky_pause.js`, `server-overrides/config/chunky/config.json`. First task (1.7.0): overworld, square 3000 blocks around spawn (~140k chunks, ~3 h of empty-server time, ~3 GB) |
| Log spam guard | Log Begone drops log lines containing a listed phrase. Added after the 2026-12-01 freeze, when Sable (Create Aeronautics) wrote ~20 full error reports a second for "Aborting entity get for abnormally large AABB" (66 MB in 20 min). Filtered lines are gone from both the console and latest.log, so remove a phrase while debugging | `server-overrides/config/logbegone.json` (`phrases`) |
| Instant respawn | Game rule `doImmediateRespawn true` (set live 2026-12-09, owner request): no "You Died" screen, you respawn at once. Your items stay in your grave and 80% of your experience waits there too (see Experience after death) | world game rule (in `level.dat`), not a file in this repo |
| No fire spread | Game rule `doFireTick false` (set live 2026-12-08, owner request). Fire still burns in place and campfires, furnaces and flint and steel work; it just does not spread or burn blocks away | world game rule (in `level.dat`), not a file in this repo |
| Web map | BlueMap, 1 render thread. Reachable inside the network at http://192.168.0.101:8100 through the forwarder `ranchrails-map.service` on the wings host | `server-overrides/config/bluemap/` |

**Web map, public address (not done):** `*.ethernode.org` is a wildcard pointing at the Aegis box (184.23.228.150),
and ethernode.org's DNS can't be edited from the session's tools. To make it public, add a `map.ethernode.org`
record and route it to 192.168.0.101:8100 (for example a reverse proxy on CT 102, which already serves ethernode.org).

## Commands and permissions

Server-only mods (players don't need them): **FTB Essentials** (commands) and **FTB Ranks** (permissions).

| Who | Gets |
| --- | --- |
| Everyone (rank `member`) | `/home`, `/sethome`, `/delhome`, `/listhomes` (3 homes), `/spawn`, `/tpa`, `/tpahere`, `/tpaccept`, `/tpdeny`, `/rtp`, `/warp`, `/listwarps`, `/trashcan` (no `/back`, `/near`) |
| `vip` (added by an admin: `/ftbranks add <player> vip`) | Same, 6 homes, `/enderchest` |
| Ops (rank `admin`) | Every command, 20 homes, `/back`, `/near`, `/setspawn`, `/setwarp`, `/fly`, `/heal`, `/invsee` ... |

`/setspawn` (admins) sets the world spawn where you stand, so `/spawn` and new players land there. It is a KubeJS
command in `overrides/kubejs/server_scripts/commands.js`.

Ranks live in `world/serverconfig/ftbranks/ranks.snbt` on the server (reload with `/ftbranks reload`). New worlds
copy `overrides/defaultconfigs/ftbranks/ranks.snbt`. Any command can be allowed or blocked per rank with
`"command.<name>": true/false`; the full list of command nodes is in `world/serverconfig/ftbranks/README.txt`.
FTB Essentials' own settings (cooldowns, warmups) are in `config/ftbessentials.snbt` (the copy in `world/serverconfig/` only says the file moved). Shipped from `server-overrides/config/ftbessentials.snbt`. Every teleport command (`/home`, `/spawn`, `/tpa`, `/warp`, `/rtp`, `/back`, player spawn) has a **5 second warmup**: stand still for 5 s before it teleports (set 2026-12-02 at the owner's request; first 10 s, then 5 s). Ranks could override it with `ftbessentials.<cmd>.warmup`; none do.

Waystones cost no experience: `enableCosts = false` in `overrides/config/waystones-common.toml` (owner request, 2026-12-02). Cooldowns and warp-stone durability are unchanged.

## Experience after death

You keep **80%** of your experience when you die (owner request 2026-12-02). GraveStone keeps items only; vanilla drops 7 x level, max 100 points. `overrides/kubejs/server_scripts/grave_xp.js` saves 80% of your total experience points at death (and zeroes your level first, so no vanilla orbs drop) and gives it back when you break your own grave within 16 blocks sideways of the death spot, same dimension. Change `RR_GRAVE_XP_SHARE` to adjust. A death with no grave keeps its saved experience until you break a grave near that spot.

## Server list

New installs start with **Ranch & Rails** (`wings.ethernode.org:25577`) in the Multiplayer list. The file is `overrides/servers.dat`, made by `tools/make_servers_dat.py` (edit `SERVERS` there, re-run, then `tools/packwiz.py`). In packwiz it is marked `preserve = true`: it is only installed when the player has no `servers.dat` yet, so updates never overwrite a player's own server list (tested with packwiz-installer 2026-12-02: fresh install got it; a changed list survived an update). Existing installs keep their own list.

## Keys

Press **K** in game to open Keybind Atlas: a picture of the keyboard and mouse showing what every key does.
You can change keys right on that picture.

The pack moves some mods' keys so they don't clash (`overrides/config/defaultoptions/keybindings.txt`,
read by Default Options). A player's key only moves if they never changed it, so their own choices are kept.

| What | Key |
| --- | --- |
| Horse speed up / slow down | H / G |
| Horse flight / tank controls / wings | J / N / . |
| Horse saddlebag and bedroll | I |
| Map | M |
| Backpack | B |
| Tom's Storage terminal | R |
| Quiver | Z |
| Voice chat menu / mute mic / voice on-off | V / U / Y |
| Shader menu / shaders on-off | O / Alt+O |
| Mekanism suit and tool modes | Alt + N, V, G, J, B, H |
| Ultimine | ` (key left of 1) |

Voice group and hide icons have no key; they are buttons in the V menu. Shader reload and the KubeJS item
list also have no key (EMI shows items). Shared on purpose because they only apply in one situation:
Shift / Space for horse flight, Alt for horse camera lock and Create's tool menu, Ctrl for sprint and
Mekanism boost, Tab for the player list and the airship rotate mode, middle mouse for pick block, horse
frost walk and the IE railgun zoom. Immersive Engineering's magnet key is S by its own default.

## Known issues

* The world is on spinning disks (ZFS raidz1, pool `data`). With `sync-chunk-writes=true` (the vanilla default) every
  chunk save is forced to disk one by one. Chunky made saves faster than that, and players who joined waited behind the
  backlog: black screen, 0% CPU, 3-4 minute freezes (2026-12-02). Fixed by `sync-chunk-writes=false` in the live
  server.properties (that file is not in this repo, so set it again on any new server) and by keeping Chunky to the night.
* With the world mods, 4 achievements don't load (two from When Dungeons Arise, plus `wander_add_map` and
  `give_quest_trader_trade`) because an achievement they hang off isn't there. Nothing else is affected.
* IDAS (Integrated Dungeons and Structures) was left out on purpose: it requires Quark, which changes a lot
  of normal gameplay and overlaps Supplementaries.
* Tre's Tack Shop 5.2.1 logs about 90 errors at boot: some of its own recipes and loot tables point at items
  it doesn't register. Those few recipes just don't load. It's a bug in that mod, not the pack.
* Tre's Tack Shop's Modrinth page lists SWEM's old Modrinth project as a requirement. We get SWEM 1.6.14 from
  CurseForge instead, which is the build that has 1.21.1 files.

## Mod list

### Horses

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| SWEM | swem-1.21.1-1.6.14.jar | 2026-10-13 | both | curseforge |
| Tre's Tack Shop | 5.2.1--1.21.1 | 2026-10-19 | both | modrinth |
| SwemCull | swemcull-1.21.1-1.1.0.jar | 2026-10-14 | client | curseforge |
| GeckoLib | 4.9.6 | 2026-11-30 | both | modrinth |
| PlayerAnimator | 2.0.4+1.21.1-forge | 2025-12-28 | both | modrinth |

### Create and flight

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| Create | 6.0.10+mc1.21.1 | 2026-04-21 | both | modrinth |
| Create Aeronautics | 1.3.3+mc1.21.1 | 2026-11-20 | both | modrinth |
| Sable | 2.0.7+mc1.21.1 | 2026-12-20 | both | modrinth |
| Create Crafts & Additions | neoforge-1.21.1-1.7.2 | 2026-10-01 | both | modrinth |
| Create Central Kitchen | 2.6.2b | 2026-10-09 | both | modrinth |

### Heavy tech

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| Immersive Engineering | 12.4.2-194 | 2025-07-05 | both | modrinth |
| Mekanism | 10.7.20.86 | 2026-12-20 | both | modrinth |
| Mekanism Generators | 10.7.20.86 | 2026-12-20 | both | modrinth |
| Applied Energistics 2 | 19.2.20 | 2026-11-18 | both | modrinth |

### Quests and gating

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| FTB Quests | ftb-quests-neoforge-2101.1.42.jar | 2026-12-18 | both | curseforge |
| FTB Filter System | ftb-filter-system-neoforge-21.1.5.jar | 2026-11-19 | both | curseforge |
| FTB Library | ftb-library-neoforge-2101.1.41.jar | 2026-12-07 | both | curseforge |
| FTB Teams | ftb-teams-neoforge-2101.1.12.jar | 2026-11-04 | both | curseforge |
| ProgressiveStages | 3.2.0 | 2026-12-17 | both | modrinth |
| KubeJS | 2101.7.2-build.381 | 2026-11-01 | both | modrinth |

### Ranch, building and cozy

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| Farmer's Delight | 1.21.1-1.3.4 | 2026-08-29 | both | modrinth |
| Let's Do Farm & Charm | 1.1.31 | 2026-12-08 | both | modrinth |
| Let's Do Vinery | 1.5.6 | 2026-10-16 | both | modrinth |
| Let's Do Brewery | 2.1.15 | 2026-12-08 | both | modrinth |
| Let's Do Bakery | 2.1.12 | 2026-11-22 | both | modrinth |
| Let's Do HerbalBrews | 1.1.4 | 2026-09-19 | both | modrinth |
| Handcrafted | 4.0.3 | 2025-03-22 | both | modrinth |
| Macaw's Furniture | 3.4.1 | 2025-11-24 | both | modrinth |
| Macaw's Roofs | 2.3.2 | 2025-05-04 | both | modrinth |
| Supplementaries | 1.21.1-4.1.8 | 2026-12-20 | both | modrinth |
| Comforts | 9.0.5+1.21.1 | 2026-01-24 | both | modrinth |
| Plushie Buddies | 1.0.1-neofroge-1.21.1 | 2026-06-01 | both | modrinth |
| Serene Seasons | 10.1.0.9 | 2026-09-05 | both | modrinth |

### Home decor

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| Another Furniture | 4.0.3 | 2026-09-23 | both | modrinth |
| Macaw's Lights and Lamps | 1.1.5 | 2025-12-07 | both | modrinth |
| Macaw's Windows | 2.4.2 | 2025-12-10 | both | modrinth |
| Macaw's Doors | 1.1.5 | 2026-02-13 | both | modrinth |
| Macaw's Paintings | 1.1.0 | 2026-03-30 | both | modrinth |
| Macaw's Trapdoors | 1.1.5 | 2025-11-24 | both | modrinth |
| Chipped | 4.0.2 | 2024-10-15 | both | modrinth |
| Amendments | 1.21-2.3.7 | 2026-12-18 | both | modrinth |
| Every Compat | 1.21-2.11.65 | 2026-12-20 | both | modrinth |

### Market and fishing

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| Create Numismatics | 1.1.0+neoforge-mc1.21.1 | 2026-08-27 | both | modrinth |
| Farming for Blockheads | 21.1.14+neoforge-1.21.1 | 2026-09-25 | both | modrinth |
| Aquaculture | 2.7.22 | 2026-11-03 | both | modrinth |

### Quality of life

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| EMI | 1.1.24+1.21.1+neoforge | 2026-05-13 | both | modrinth |
| Jade | 15.10.6+neoforge | 2026-08-06 | both | modrinth |
| FTB Chunks | ftb-chunks-neoforge-2101.1.25.jar | 2026-12-07 | both | curseforge |
| Waystones | 21.1.48+neoforge-1.21.1 | 2026-12-04 | both | modrinth |
| Sophisticated Backpacks | 1.21.1-3.26.27.2292 | 2026-12-11 | both | modrinth |
| Sophisticated Storage | 1.21.1-1.6.31.2284 | 2026-12-20 | both | modrinth |
| FTB Ultimine | ftb-ultimine-neoforge-2101.1.16.jar | 2026-12-08 | both | curseforge |
| Mouse Tweaks | 1.21-2.26.1-neoforge | 2024-08-17 | client | modrinth |
| AppleSkin | 3.0.9+mc1.21 | 2026-04-01 | both | modrinth |
| Carry On | 2.2.8 | 2026-12-21 | both | modrinth |
| GraveStone | neoforge-1.21.1-1.0.40 | 2026-08-17 | both | modrinth |
| Polymorph | 1.1.0+1.21.1 | 2025-07-21 | both | modrinth |
| Clumps | 19.0.0.1 | 2024-08-13 | both | modrinth |
| Simple Voice Chat | neoforge-1.21.1-2.6.22 | 2026-08-08 | both | modrinth |
| Alex's Mobs Continued | 2.3.0+1.21.1-neoforge | 2026-11-07 | both | modrinth |
| Alex's Mobs Continued Delight | 1.0.1+1.21.1-neoforge | 2026-08-21 | both | modrinth |
| CodxLib | 1.6.1+neoforge-1.21.1 | 2026-09-16 | both | modrinth |
| FTB Essentials | ftb-essentials-neoforge-2101.1.10.jar | 2026-07-16 | server | curseforge |
| FTB Ranks | ftb-ranks-neoforge-2101.1.5.jar | 2026-09-14 | server | curseforge |
| Simple Backups | 1.21-4.0.21 | 2025-10-26 | server | modrinth |
| spark | 1.10.124-neoforge | 2025-02-23 | server | modrinth |
| GriefLogger | 9.1.0 | 2026-12-18 | server | modrinth |
| Knot | 9.2.1 | 2026-12-20 | server | modrinth |
| YAML Config | 9.1.0 | 2026-12-18 | server | modrinth |
| SuperMartijn642's Config Lib | 1.1.8-neoforge-mc1.21 | 2024-07-19 | server | modrinth |
| BlueMap | 5.7-neoforge | 2025-02-26 | server | modrinth |
| Vanishmod | 1.1.21 | 2026-02-23 | server | modrinth |
| Chunky | 1.4.23 | 2025-04-04 | server | modrinth |
| Log Begone | 1.0.3 | 2024-08-08 | server | modrinth |
| Tom's Simple Storage | 1.21-2.4.2 | 2026-08-30 | both | modrinth |
| Keybind Atlas | 3.0.0 | 2026-11-11 | client | modrinth |
| Default Options | 21.1.8+neoforge-1.21.1 | 2026-07-24 | client | modrinth |

### Tools (Tinkers): removed

Modern Foundry 4.1.8 (an unofficial Tinkers' Construct port, built from upstream tag v4.1.8) was added in 1.8.0 and removed again in 1.8.1 the same evening (2026-12-03 UTC). The owner does not want a mod that could risk world corruption: it is a small, AI-assisted, unofficial port with an uncertain update future, and its items would not carry over to the official Tinkers' Construct. Wait for the official 1.21.1 release. The built jar stays on the `jars` branch for reference.

### Far view (Distant Horizons)

**Distant Horizons** 3.4.1 (added 1.10.0, client and server) draws far land as low-detail LODs. The server sends LODs to players, so they see far without raising `view-distance` (still 10). `server-overrides/config/DistantHorizons.toml` sets `chunkGeneratorMode = "PRE_EXISTING_ONLY"`: the server only makes LODs from chunks that already exist (the pre-generated 3000-block square and anything explored), and never generates new land for the far view (HDD server, many worldgen mods). LOD data is stored per dimension in `world/.../data/DistantHorizons.sqlite`. Players can turn it off or change the distance in its own settings (DH button in Video Settings). Tested on the sandbox server: boots and stops cleanly. A test stop sent ~10 s after boot threw an InterruptedException in DH shutdown because BlueMap (no internet in the sandbox) was still loading; with a normal delay it stops cleanly. Not tested on a real client with the Sodium 0.8 backport + Iris beta.

## Automation (Industrial Foregoing, Pipez, QuarryPlus)

Added in 1.11.0 at the owner's request ("auto farm, auto fish, auto tree farm", "item pipes and quarries that work together").
* **Industrial Foregoing** 3.6.40 (CurseForge; Modrinth only had a 2025 build) + **Titanium** library. Plant Sower + Plant Gatherer make crop and tree farms; lots of other machines. FE power (Mekanism / IE generators work).
* **Pipez**: item, fluid and energy pipes, low lag, connect to any NeoForge inventory/tank/FE block.
* **QuarryPlus** (Additional Enchanted Miner) 21.1.171 + **Scalable Cat's Force** library: FE quarry; output goes into an adjacent inventory or pipe.
* **Quest chapter "Automation"** (side group, `quests-src/automation.json`, 26 quests, added 1.11.2): three tracks: Industrial Foregoing (gears, frames, power, latex, plastic, sower/gatherer, Dissolution Chamber, fertilizer, Marine Fisher), Pipez (wrench, item/energy/fluid/universal pipes, upgrades), QuarryPlus (markers, Solid Fuel Quarry, Quarry, placing it, pump/filter modules), and a "Fully automatic" capstone. Recipe text was read from the mod jars.
* Crops and trees can also be done with Create (Mechanical Harvester / Saw on a contraption). No auto-fishing mod was added.
* Sandbox test: boots, all KubeJS scripts load, world saves. On stop the JVM sometimes stays alive because of a non-daemon `Timer-0` thread started at shutdown (source not found; not any of the new mods' own Timer calls). World is already saved when this happens; the live server has the same kind of stop hang, handled by force-stopping after "All dimensions are saved".

Same release also updated 17 mods (all "release" builds): GeckoLib, FTB Quests/Library/Chunks/Ultimine, Let's Do Farm & Charm/Brewery, Supplementaries, Amendments, Every Compat, Waystones, Sophisticated Backpacks/Storage/Core, Sodium 0.8.15, Moonlight 3.9.6, Balm.

## Update check and 1.17.6 (tested on a world copy 2026-12-30, NOT live; waits for the owner's yes)

Owner asked 2026-12-30: "Check for updates that will not mess the save we have up". `tools/check_updates.py` (read-only, same pick rules as `build.py resolve`) found 27 mods with a newer 1.21.1 NeoForge file and NeoForge 21.1.269.

**1.17.6 (branch `update-1.17.6`, not merged):** 12 fix updates. Farm & Charm 1.1.32 and [Let's Do] Foundation 1.1.5 (Foundation fixes wardrobes deleting armor, unlocked recipes lost after a restart, food portions lost; F&C fixes the last pet food vanishing and a Crafting Bowl eating a whole stack), Vinery 1.5.7, Supplementaries 4.1.10, Moonlight 3.9.12, Amendments 2.3.8 (cauldron dupe), Every Compat 2.11.66, Sophisticated Core 1.5.56, Backpacks 3.26.30 and Storage 1.6.33 (item loss from storage controllers, dupes in shared crafting, anvil and smithing upgrades), Create: Dragons Plus 1.11.10 (a recipe race that could stop the server starting), CC: Tweaked 1.123.1 (queued HTTP requests not starting, pocket computer screens not syncing).

**Held back** (pins in `pack/mods.json`): SWEM 7 and SwemCull (owner's decision, Tre's tack). Book of Dragons 1.4.3 + FAUNA Engine 1.4: moves dragon data to a new format and re-rolls stats; on the copy all 10 tamed dragons kept owner, name, looks, saddle and chest, but most Deadly Nadders lost 15-20% max health and about half their attack damage, the Night Fury and Hobgobbler gained a little. Owner to decide. Distant Horizons 3.5.0: large release, the test client can't judge rendering. Plushie Buddies 1.0.3: deletes 6 Star Wars plushies (none found anywhere in the live world, inventories and AE2 included) and adds nothing.

**Not worth it now:** NeoForge 21.1.269 (only a loader library bump; every player would have to change their launcher's NeoForge version), GriefLogger 9.1.1 + Knot 9.3.2 + YAML Config 9.2.0 (no listed fixes we see; a sheep killed on the copy dropped the right wool colour on the current Knot), ModernFix 5.29 (option docs only for 1.21.1), FTB Ultimine 2101.1.17, Titanium 4.0.58, CodeChicken Lib 537, CB Multipart 175, Biomes O' Plenty 0.15 (translation). SuperMartijn642's Config Lib: the project was renamed (Papyrus Config Lib) and restarted its version numbers; leave it.

**How it was tested** (scripts in `tools/server/updates/`, work folder `/root/rr-work/upd/` on CT 101):
1. Fresh copy of the live world (`sb-sync.sh`, then `sb-prep.sh`: ComputerCraft http and websockets off so the copy's turtles can't report to the live turtle dashboard, GriefLogger database copied, chunky pause off, registry dump script added).
2. Boot on the current jars, dump every registry (`zz_rr_regdump.js`, 186 registries, 66,422 ids). Swap jars, boot, dump again, `regdiff.py`. For the 12: no block, item, entity, biome, structure or feature removed; only an unused Farm & Charm armor material (`farm_and_charm:jewelry`, 0 hits in the world) and one sound. `jardiff.py` lists asset files that vanished from jars (Farm & Charm, Vinery); the registry dump shows those were unused leftovers.
3. `ents.py` before and after with the dragons' chunks force-loaded: all 10 tamed dragons identical (owner, health, attributes, gear). 939 SWEM horses before and after, no owner changes.
4. New boot lines: only config files gaining new keys (existing values unchanged) and Distant Horizons' far-view cache noting the Cooking Pot (new `on_cauldron` property) and Way Sign states. One error gone (`foundation:claim_allowed_items` tag).
5. Test client (`rr-client`, NeoForge 21.1.268) with the 12 joined, moved between the main base and the dragon roost, no new errors. A client on the current 1.17.5 files is refused ("Incompatible client"), so every player needs 1.17.6: Prism gets it on Play; an ATLauncher install (Tornadoboi12) needs the 12 jars swapped by hand.
6. Update path: a fresh packwiz install of `main` (1.17.5), then the installer pointed at the branch's `pack.toml`: it swapped exactly the 12 jars, removed the old ones, and the 121 client mods match the lock by sha1.
7. Test client launcher (`/root/rr-work/client/run-client.sh` on CT 101): portablemc needs `neoforge::21.1.268` (two colons). With one colon it silently started 21.1.269; earlier client tests ran on 21.1.269.

## Keep inventory for one player: 1.17.5 (owner request 2026-12-28, for Tornadoboi12)

Vanilla `keepInventory` covers everyone, so this is a server-only KubeJS script, `server-overrides/kubejs/server_scripts/keep_inventory.js`, plus one line in `grave_xp.js`.
- **Admin command (operators):** `/keepinv add <player>`, `/keepinv remove <player>`, `/keepinv list`. Stored by account UUID in the server's KubeJS persistent data, so it survives restarts and name changes. Tornadoboi12 = `ebf0fb4e-9596-403e-8a37-fee91046426c` (usercache and login log).
- **How:** when a listed player dies, the script switches the vanilla `keepInventory` rule on for that one death only (from the death event until the game has worked out the drops, at most one tick) and back off. So nothing drops, GraveStone makes no grave and no XP orbs drop. On respawn it copies the kept inventory, armor, offhand and XP to the new player, as vanilla does when the rule is on. `grave_xp.js` skips listed players, so they keep all their XP. If the server stopped in the middle of such a death, the rule is switched off at the next start.
- **Copy test (2026-12-28, two test players, one listed):** listed player: inventory, armor, worn backpack, offhand and XP identical before and after (`data get entity`) after 6 deaths (/kill, a zombie, both players killed in the same tick, after a server restart and rejoin, after `/reload`, and after quitting while dead with a server restart before rejoining); no grave block, no dropped items, an obituary already carried was not doubled. Other player: normal grave with all items, 80% XP saved for the grave, `/deathback` took them to the grave. `/keepinv remove` gave the listed player a normal grave again. No extra equipment-slot mod (Curios, Accessories) is installed, so there are no other slots.
- **Known:** GraveStone still writes its admin death record (world/deaths) for a kept death, so an admin `/restore` of that record would duplicate items. Don't restore kept deaths.
- **Live:** `deploy-1.17.5.sh` (copy in `tools/server/keepinv/`) waits for an empty server via `wait-and-deploy-1.17.5.sh` (checks every 3 min, needs 2 empty checks, skips the daily restart window, log `/root/ranchandrails/deploy-1.17.5.log`). It backs up, puts in the building files, copies the scripts, restarts, adds Tornadoboi12 and checks the UUID. Players download one changed server script (`grave_xp.js`), no mods.
- **Undo:** `/root/ranchandrails/rollback-1.17.5.sh` (restores `grave_xp.js`, removes `keep_inventory.js`, takes the building files out), then restart. Or just `/keepinv remove Tornadoboi12`.

## Old-format building files: teleport freeze (tested on the copy 2026-12-28; owner OK 13:55 PT, goes live with 1.17.5)

**Cause (measured).** On 2026-12-28 04:50 UTC LeonFulbuster's `/deathback` to a grave at -2396 76 4858 froze the server for about 10 s. The spark recording (`/root/ranchandrails/spark-profiles-kept/profile-2026-12-28_05.15.22.sparkprofile`, read with `tools/sparkcaller.py`) shows the server thread in `ChunkSerializer.unpackStructureStart -> SinglePoolElement.getBoundingBox -> StructureTemplateManager.loadFromResource`, with DataFixerUpper below it: loading the chunk that holds a Keep Kayra (When Dungeons Arise) made the game read that building's template file and convert it from an old Minecraft format first. The game keeps a template in memory once read, so this cost comes back once per template after every restart.

**Scope (measured).** `tools/structver.py` scan of `mods/`: 4,196 structure files below DataVersion 3955 (1.21.1). By mod: Dungeons and Taverns 3,308 (namespaces `nova_structures` and `minecraft`, the vanilla buildings it replaces), When Dungeons Arise 778, small numbers in 10 other mods. `swem:barn_NOBASEMENT` has capital letters, so the game cannot load it at all (unchanged).

**Fix tested on the copy.** The game itself converted every file (sandbox-only KubeJS script `tools/server/structs/zz_test_structs.js.sandbox-only`, `rrst convert`, which calls `StructureTemplateManager.save`). It writes them to `world/generated/<ns>/structures/`, which the game reads before the mod jars. Results on the copy with the live world:

| | before | after |
|---|---|---|
| Loading the grave chunk on a fresh start (3 runs) | 7.5, 8.1, 8.8 s | 1.5, 1.2, 1.3 s (1.8 s with only the 2 big mods) |
| Loading Keep Kayra's main file alone | 5.2 to 7.7 s | 0.8 to 1.2 s |
| Loading all 4,195 old files once | 170 s | 19 s |

The remaining 1.2 to 1.8 s is reading Keep Kayra's 44.8 MB file, with no conversion left in the recording. Checks: all 4,195 converted files are identical to what the game makes from the jar files (`rrst verify`, tag-by-tag); same block and entity counts; a new Keep Kayra placed with 109 spawners (with mobs), 57 chests and 75 loot containers; a test player joined and teleported to the grave; all 945 horses in `world/swem/horseData.json` still there. Errors seen while generating ("Block-attached entity at invalid position", "unknown attribute forge:entity_gravity") already appear in the live logs (317 and 1006 times), so they are not from this change.

**Going live (owner OK 2026-12-28 13:55 PT, "put it live when no one is on"): only When Dungeons Arise and Dungeons and Taverns** (4,086 files, 98% of the measured time). Files ready in `/root/ranchandrails/structs-20261228/stage/` with `files.sha256` and `structs-manifest.json`. `deploy.sh` (copy in `tools/server/structs/`) checks the jars, the file hashes and that nobody is online, then renames the folder into `world/generated` in one step; no restart, players download nothing (server-side only). `deploy.sh test` / `undo.sh test` were run on the copy.
- **Undo:** `structs-20261228/undo.sh` moves `world/generated` out to `/root/ranchandrails/structs-removed-<date>`. No restart needed.
- **Before updating or removing either mod:** run `/root/ranchandrails/structs-check.sh`. After an update the old copies would hide the mod's new buildings, so remake them on the copy (`rrst convert`) or run the undo. Removing Dungeons and Taverns also needs the undo, because `world/generated/minecraft` holds its replacements of vanilla buildings.
- **Not measured:** how often this hits players in practice; the Dec 22 teleport freezes have no recording.

## GriefLogger lag: 1.17.4 (found and tested 2026-12-24, live after owner OK)

**Live since 2026-12-24 23:21 UTC** (0 players online; `deploy-1.17.4.sh` on CT 101). Backup: `/root/ranchandrails/bak-1.17.4-20261224-2318` (world, `database.db`, `config/grieflogger`, the two removed jars). Undo: `/root/ranchandrails/rollback-1.17.4.sh`, then reset GitHub `main` and `next` to `5f032c6`. Checked on live: clean start (new boot warnings are the expected "version differences" line and Knot's optional Apothic Enchanting mixin), all database row counts kept, integrity check ok, and clients download nothing new. New entries and a player lookup were checked on the copy; on live they will show with the first player.

The profiler caught a 3.9 s freeze at 20:55-20:56 UTC on Dec 24: 3,864 ms of the server thread in GriefLogger 1.2.10 `DB.prepare`, called from its `ServerPlayer` tick mixin (`ItemService.insertMap`).

- **Cause (checked in the 1.2.10 bytecode):** GriefLogger prepares its SQL statements on the game thread, on the same SQLite connection that its background thread uses to write. sqlite-jdbc 3.47.2 makes `prepare` and `executeBatch` `synchronized`, so the game thread waits for every background write to finish. When a write is slow (disk sync on the shared pool; fsync measured at 20 ms typical, 240 ms max while idle), the server freezes.
- **Copy test (Dec 24, live world and database):** a test client sent a command every ~2 s so GriefLogger logged it, while a script held the database write lock for 3 s, five times. With 1.2.10: 3,480 ms of slow ticks, all in GriefLogger `DB.prepare`, the same call as on live. With 9.1.0: no GriefLogger time in slow ticks, and every command was still logged (written after each lock was released).
- **GriefLogger 9.1.0** queues each write as a task and prepares it on its own thread. It needs two more server-only mods: Knot 9.2.1 and YAML Config 9.1.0. Clients need nothing (the test client joined without them). Config moves to `config/grieflogger/grieflogger-server.yaml` (defaults match ours).
- **History:** 9.1.0 opens `config/grieflogger/database.db` instead of `/database.db`. Moving the old file there keeps everything: all row counts matched, the integrity check passed, and a lookup as a player showed DemonicSet's entries from before the move. Lookup syntax changed from `user:Name time:1d` to `u.Name t.1d r.20` (dot, not colon). In 9.1.0, `a.craft` was refused.
- **Rollback Addon:** it does not work today. Its `dbFile` points at `config/grieflogger/grieflogger.sqlite`, which has no `blocks` table, so `/gl rollback` fails with "no such table: blocks" (reproduced on the copy). With GriefLogger 9.1.0 it turns itself off at boot ("No suitable driver found"), because it used the SQLite driver bundled in GriefLogger 1.2.10.
- **Undo (tested on the copy):** put the 1.2.10 jar back, remove the three 9.x jars, and copy `config/grieflogger/database.db` back to `/database.db`. 1.2.10 started cleanly on the database that 9.1.0 had used.
- **Tools:** `tools/sparkblame.py <file> HH:MM` groups one minute of a saved profile by mod. `tools/sparkwindows.py <file> [HH:MM]` lists the minutes with slow ticks and the heaviest call chains. `tools/sparkpaths.py <file>` prints the heaviest call chains overall. All three expect `sparkread.py` at `/root/ranchandrails/tools/`.
- **Profiler limit:** spark keeps only the last 60 minutes of a running recording (`ProfilingWindowUtils.HISTORY_SIZE`). A spike has to be saved (`lagprofile.sh save`) within an hour, or it is lost.

## Lag profiler (spark, slow ticks only, 2026-12-23)

The owner asked to profile the next lag spike. spark 1.10.124 is already in the pack, so this needed no mod or config change.

- `tools/server/lagprofile.sh` (copy on CT 101 at `/root/ranchandrails/lagprofile.sh`) sends console commands through the Wings API. `start` runs `spark profiler start --only-ticks-over 500`, which records only ticks slower than 500 ms. `save` stops it with `--save-to-file` and starts a new one. `stop` saves without restarting. `read` prints a breakdown of the newest saved profile.
- Profiles are saved on the server as `config/spark/profile-<date>.sparkprofile`. `--save-to-file` means nothing is uploaded to spark.lucko.me. Uploading for the web viewer is an external upload, so ask the owner first.
- `daily-restart.sh` runs `lagprofile.sh stop` before its `save-all`, and `lagprofile.sh start` 30 s after the server is back up. Backup of the old script: `daily-restart.sh.bak-20261223`. Undo: copy the backup back and run `spark profiler cancel`.
- `tools/sparkread.py <file>` reads a `.sparkprofile` without the protobuf schema and prints, for the server thread: time per mod (self and inclusive) and the slowest methods. Tested on a server copy, where it caught a 2 s chunk-loading spike after `forceload`.
- Saving stops spark's normal background profiler for a moment; spark restarts it by itself (log line "Restarted the background profiler").
- **Every 30 minutes (since 2026-12-24, owner OK):** `ranchrails-lagsave.timer` on CT 101 runs `lagprofile-timer.sh` at :15 and :45 (copies in `tools/server/`). It saves the recording (`lagprofile.sh save`, about 10 s with nothing recorded each time) and deletes `config/spark/profile-*.sparkprofile` files older than 7 days. It skips 04:50-05:10 PT (the daily restart saves and restarts the profiler itself) and does nothing while the server is down. Profiles behind the findings above are copied to `/root/ranchandrails/spark-profiles-kept/`, which the cleanup never touches. Undo: `systemctl disable --now ranchrails-lagsave.timer`.
- **Nothing in chat:** spark sends its profiler lines to every operator's chat by default (about 15 lines per save, tested on the copy with an operator test player; normal players saw nothing). `"disableResponseBroadcast": true` in `config/spark/config.json` stops that: with it, the operator saw nothing and the save still worked. It is on live since a restart at 2026-12-24 23:43 UTC with nobody on (old file: `/root/ranchandrails/spark-config.json.bak-20261224`). The timer only runs while that setting is on and `/root/ranchandrails/lagsave.enabled` exists.

## Night Fury rubber-banding: I'm Fast (1.17.3)

Added 2026-12-22 with the owner's OK. Morgan's Night Fury jumped back while flying fast. The log showed why: right after a short server stall, the server read a burst of queued movement packets (9 in 12 ms), found the dragon more than 10 blocks from where it last saw it ("moved too quickly") or 0.25 blocks off its own calculation ("moved wrongly", values 0.25 to 0.27), and pulled it back. Stalls come from the spinning disks (see Known issues).

**I'm Fast 1.0.3** (server-only, MIT, [Modrinth](https://modrinth.com/mod/im-fast)) raises vanilla's limits in `ServerGamePacketListenerImpl.handleMovePlayer` and `handleMoveVehicle` (the 100.0 and 0.0625 checks) so the server no longer pulls players or mounts back. Trade-off: those checks are also vanilla's defense against movement cheats, which only matters with untrusted players (the server is whitelisted). Too Fast 0.4.3.5 was the other option, but its mods.toml only allows Minecraft 1.21.0. To undo: remove the line from `pack/mods.json` and the jar from the server.

Tested on the world copy: boots clean (only a harmless "refmap could not be read" mixin warning, because the jar ships no refmap and production uses Mojang names), a test player joined and rode a horse with it. A dragon flight could not be scripted in the test client.

## AE2 help (1.17.2)

Done 2026-12-22. The owner chose to stay on AE2 (Refined Storage did not keep items reliably), so this release makes AE2 exports and imports easier to learn:

* **Help under the item name** (`kubejs/client_scripts/ae2_help_tooltips.js`, client only): one to three plain lines on the Export, Import and Storage Bus, ME Interface, Pattern Provider, Capacity, Acceleration and Crafting Card, and ExtendedAE's Mod, Tag and Precise Export Bus. KubeJS 7 event `ItemEvents.modifyTooltips`.
* **Two new Electric Age quests** after "Import and Export Bus": `electric.export_card` "Send items out" (make a Capacity Card; teaches the filter slots) and `electric.easy_buses` "Send a whole mod or tag" (have a Mod or Tag Export Bus from ExtendedAE, which needs no slots filled).
* **New guide page** `guide_ae2.p12` "Easier buses (ExtendedAE)".
* **Fixed a wrong number from 1.17.1:** in AE2 19.2 an Import, Export or Storage Bus has **18 filter slots**, and each Capacity Card adds 9 (up to 5 cards, 63 slots). Checked in the jar (`IOBusPart.availableSlots`, `StorageBusPart`). The old guide said 1 slot and "two cards give 9". Acceleration Cards: 1, 2, 3, 4 cards move 8, 32, 64, 96 items per operation. ExtendedAE's Extended Export Bus is 8 times faster (`extended_io_bus_multiplier = 8`).
* `pack/registered-items.json` was missing ExtendedAE (the export predates it). A fresh dump on the test server found 1,370 new ids (Ender IO, MEGA Cells, ExtendedAE, Project Red, ComputerCraft and others, none removed). Only the 74 `extendedae:` ids were added this time; re-export the whole file before using ids from the other mods in quests.

Tested on a copy of the live world: clean boot (only the expected offline-test lines), 1443 quests, every team's completed count unchanged, KubeJS 0 errors. A client installed from the exact packwiz files joined, received the book (7,368 objects), loaded 0 client-script errors, and a test-only script logged the real tooltips, for example "Put it in a bus: 9 more filter slots."

## Quest book pass (1.17.1)

Done 2026-12-22 after reading the in-game chat and the quest audit. Highlights:

* **AE2 guide rewritten for this server.** Channels are off here (`channels = "INFINITE"` in `config/ae2-common.toml`), but the old guide and the Electric Age quests taught channel planning, dense cable and P2P. Players said in chat that exporting with AE2 was confusing after Refined Storage. The guide (`guide_ae2`) now has: channels are off, a Refined Storage to AE2 name map, Export Bus step by step, Import and Storage Bus, upgrade cards (slot counts corrected in 1.17.2), keeping a chest stocked with an Interface, and "hold G over an item" for the built-in AE2 guide. `electric.channels`, `electric.controller` and `electric.buses` were rewritten to match.
* **Text that was wrong:** halter (it is for looks; the lead leads), `exploration.village` (the task is a trade), `endgame.town` (now really gives the Amethyst Horse Armor it talks about), `fishing.bottle` vs `exploration.bottle`, `exploration.nether`, `market.vendor`, `steel.gate`.
* **New quest:** `ranch_building.whitewash`, "Whitewashed wood" (a player asked in chat where it comes from): white dye + Star Worm Goop make 16 Whitewash Finish, finish + any log = Whitewash Log, 1 log = 4 planks.
* **Rewards that completed a later teaching quest** (magnet/pickup/feeding/stack/refill upgrades, backpacks, quiver, warp stone, waystones, schedules, the horse-armor ladder) were swapped for other useful rewards.
* **Double pays:** second copies got a new step (Tomato Sauce, Electric Bow, ocean ruin, Deployer + Cutting Board). Where a player had already finished the quest, its task was left as it was (see below).
* **Collections:** row prizes no longer hand over the tool the row needed.
* **Text:** every description is at most 6 lines, about 60 words and 80 characters a line (one player is dyslexic). American spelling.
* **Steel capstone** needs 10 earlier quests instead of 22; 12 side quests are optional; the chapter map was re-laid (16 crossing lines to 2).
* **Bundle hand-ins** that paid less than the shop price now pay more. Small item rewards for `market.ship`, `market.first_sale`, `getting_started.claim`, `automation.wrench`.
* `automation.upgrade` no longer hangs off an optional quest. Stage files lost their dependencies (see Main path and stages).

**Keeping players' progress.** FTB Quests ids come from `hid(chapter, key)`, task ids from `hid(quest, "task", index)` and reward ids from `hid(quest, "reward", index)` (coins expand to one reward per coin type). Before changing a quest's task, check the team files in `world/ftbquests/*.snbt` on the server: if any team has finished it, keep the task as it is, because a changed task can make a finished quest count as unfinished. In 1.17.1 this kept 8 quests on their old tasks. Reward changes on finished quests are safe, but a reward at a new index shows up as a new, unclaimed reward: 9 finished quests got small extras this way (a few coins, 300 XP on the stable bundle).

## Mod updates and how they are tested (1.17.0)

1.17.0 (2026-12-22) updates 13 mods to their newest release builds: Sable 2.0.7, Mekanism and Mekanism Generators 10.7.20, FTB Quests 2101.1.42, ProgressiveStages 3.2.0, Supplementaries 4.1.8, Amendments 2.3.7, Every Compat 2.11.65, Sophisticated Storage 1.6.31 and Core 1.5.52, Carry On 2.2.8, [Let's Do] Foundation 1.1.2, Sodium 0.8.15 (pin removed, see Compatibility check).

**Held back on purpose** (`"pin"` and `"pin_reason"` in `pack/mods.json`):

| Mod | Kept at | Newest | Why |
| --- | --- | --- | --- |
| SWEM | 1.6.14 | 7.0.1 (2026-12-19) | Tested on a world copy 2026-12-22: owned horses carry over, but SWEM 7 needs the new Star Worm Core, removes 30 classes Tre's Tack Shop uses (so Tre's, about 2,900 tack items, would have to go), and deletes some old items (rivets, plates, treated leather, whitewash, gold/copper/diamond horse armor, riding boots, Galaxy Coat books). The owner chose to stay on 1.6 to keep Tre's tack. Hold until Tre's Tack Shop supports SWEM 7. |
| SwemCull | 1.1.0 | 1.2.0 | Follows SWEM. |

[Let's Do] Foundation 1.1.2 adds its own land claims. They are off by default (`enableClaims = false` in `config/foundation-common.toml`); FTB Chunks stays the claim system. Sophisticated Core 1.5.52 rewrites its config from `enabledItems` (all true) to `disabledItems = []`, which means the same.

### Test method (wings host, CT 101, `/root/rr-work/`)

The build tools need Python 3.11+ and git, which CT 101 does not have, so they run in a `python:3.12` container with the repo mounted at `/home/claude/ranch-and-rails` (the paths the tools expect).

1. **Server, on a copy of the live world:** `save-all`, copy the live volume (without backups, logs and BlueMap) to `sandbox/`, swap in the new server-side jars, set `server-port=25599`, and boot it in the `yolks:java_21` image (`docker run --name rr-sandbox ... bash run.sh nogui` with a FIFO for console commands). Compare the normalized ERROR/WARN lines up to `Done` with the live server's last boot. `forceload` the main base and let it tick.
2. **Client, with the exact files players download:** serve `packwiz/` over HTTP, install with `packwiz-installer-bootstrap -s client` into an empty folder, launch NeoForge 21.1.268 with portablemc under Xvfb and Mesa software OpenGL (`rr-client-test` image), and auto-join the sandbox (set to `online-mode=false` for the test only). Compare the client's ERROR/WARN lines with a client built from the current `main`.
3. **Update path:** run the installer over a `main` install pointed at the new pack; the mods folder must equal a fresh install.

1.17.0 results: server boots in 6 s on the world copy; the only new boot lines are the expected config rewrites above, a harmless missing-tag line from Foundation (`foundation:claim_allowed_items`, optional entries for mods we don't have) and messages caused by the test container having no internet. No new errors while the base ticked. The test client loaded, joined, rendered the base in spectator and stayed connected; it logged no ERROR or WARN line that the current pack's client doesn't also log. The update path gives the same 121 client mods as a fresh install.

## Compatibility check (`tools/compat.py`)

Run `python3 -I tools/compat.py` after any mod change. It reads every jar in the lock (and the libraries bundled inside them, newest bundled copy wins), then checks every declared dependency for client and server: required mods and their versions, **incompatible** and **discouraged** rules, optional version ranges, and duplicate mods. `tools/build.py check` only checks that required mods exist.

Known OK findings: When Dungeons Arise and Iris declare `minecraft [1.21,1.21.1)` but load fine on 1.21.1.

**1.11.1 (pin removed in 1.17.0):** Sodium was pinned to 0.8.13 (`"pin"` in `pack/mods.json`). Sodium 0.8.15 marks Veil below 4.5.3 incompatible, and Sable 2.0.6 (Create Aeronautics) bundles Veil 4.3.2, so the game refused to start. Sable 2.0.7 bundles Veil 4.6.0 and itself needs Sodium 0.8.14-beta.3 or newer, so 1.17.0 removed the pin (Sodium 0.8.15).

## /deathback (server script)

`kubejs/server_scripts/deathback.js`: `/deathback` takes a player to where they last died, once per death, with 15 s of fire resistance. It uses vanilla's last-death record. FTB Essentials' `/back` stays blocked for members (`"command.back": false` in ranks.snbt) because it also returns from `/home`, `/tpa` and other teleports. Live since 2026-12-20 via `/reload`, no restart.

## Text for server-only mods (1.16.1)

Server-only mods have no language file on the client, so their chat messages showed as raw keys (for example `ftbessentials.tpa.request_sent` after `/tpa`). Their `en_us.json` files now ship in `overrides/kubejs/assets/<mod>/lang/`, which KubeJS loads on the client as a resource pack: FTB Essentials, GriefLogger, GriefLogger Rollback Addon and Simple Backups. The other server-only mods (BlueMap, Chunky, FTB Ranks, Log Begone, spark, SuperMartijn642's Config Lib, Vanish) have no language file. Client-only change, no server restart. If a server-only mod is updated, copy its new `en_us.json` too.

## Refined Storage replaced by AE2 (1.16.0)

At the owner's request, everything built with Refined Storage was switched to AE2 in place, with the stored items, and RS was removed from the pack (Refined Storage 2.0.9 + its EMI and Mekanism integrations).

* **How:** `tools/rs2ae2.py` reads the RS block entities (found by `rs_extract.py` on node4), the disk contents (`world/data/refinedstorage_storages.dat`) and the RS patterns, and writes one `convert.mcfunction`. It runs once on the server after RS is removed (RS blocks are air by then) and places every AE2 block with its contents already inside. Each spot is set to air first, so the function is safe to run again.
* **Mapping:** RS cable → AE2 cable bus with fluix covered cable. Controllers → AE2 controller (only the touching pair; a lone one becomes an energy acceptor, since two separate controllers on one network conflict). Disk drives → ME drives with 64k item and fluid cells (45 types per cell, plus 10 empty item cells and 1 empty fluid cell). Grid, crafting grid, pattern grid → terminal, crafting terminal, pattern encoding terminal (same facing). Exporters/importers → export/import buses with the same filters (capacity cards added for more than 1 filter). Constructors → formation planes. Wireless transmitter → wireless access point with 64 wireless boosters. Autocrafter wall → checkerboard of ExtendedAE extended pattern providers and molecular assemblers; the side column → 2 crafting CPUs (64k storage + accelerators). RS Bridges → ME Bridges (the turtle code already accepts both).
* **Patterns:** AE2 crafting patterns need the recipe id. A KubeJS command on the test copy (`/rsmap`) looked up each RS grid in the real recipe manager; all 298 matched. Patterns that make RS items, and duplicates, were left out.
* **Not carried over:** RS items themselves (spare cables, processors, quartz-enriched iron and the like) and RS items in bus filters, because the mod is gone. They are listed in `report.json` next to the function.
* **AE2 channels:** set to `INFINITE` in `config/ae2-common.toml` (kept in `server-overrides/config/ae2-common.toml` since 1.17.1), so the old RS layout works without channel planning.
* **Gotchas found on the test copy:** AE2 drives and the access point do not connect through their front face, so they are placed facing open space or a non-network block. `/setblock` empties a block entity before placing, and skips an identical block, so the air-first step matters.
* **Test (full copy of the world in a separate container on node4):** all 281 blocks placed; 10 drives, 24 cells, 500 item types / 66,889 items and 2 fluids visible through an ME Bridge; 250 craftable items, 2 CPUs; a test craft (1 iron block) used 9 ingots and finished.
* **Live switch** 2026-12-21 01:04–01:10 UTC (`deploy-1.16.0.sh` on node4): all 285 AE2 blocks verified in place, controller online. Full 30 GB backup taken before, plus a world backup at the switch. The one-time conversion datapack was moved out of the world afterwards (running it again would reset storage to the snapshot).
* The old gift functions `rr:patterns` and `rr:create_patterns` (RS pattern kits in the `turtle-base` datapack) no longer load and were removed from the live world.

## Performance and Refined Storage ghost fix (1.15.0)

* Profiled 2026-12-20 with spark (2 players): 20 TPS, median tick 21.5 ms, 95th percentile 29.5 ms, one spike to 314 ms; heap use about 3 GB; 406 entities. Biggest tick users: NeoForge 7%, Sable 4%, Refined Storage 1.9%, Alex's Mobs 1.8%.
* **Lithium** mc1.21.1-0.15.4-neoforge added (client and server). Sable disables the Lithium parts it conflicts with (`unpushable_cramming`, `world.chunk_access`) by itself. Sandbox: boots and stops cleanly, no mixin failures.
* **JVM flags** (live `user_jvm_args.txt`, not in the repo): `-Xms12G -Xmx12G` plus Aikar-style G1 flags: `-XX:+UseG1GC -XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=200 -XX:+UnlockExperimentalVMOptions -XX:+DisableExplicitGC -XX:G1NewSizePercent=30 -XX:G1MaxNewSizePercent=40 -XX:G1HeapRegionSize=8M -XX:G1ReservePercent=20 -XX:G1HeapWastePercent=5 -XX:G1MixedGCCountTarget=4 -XX:InitiatingHeapOccupancyPercent=15 -XX:G1MixedGCLiveThresholdPercent=90 -XX:G1RSetUpdatingPauseTimePercent=5 -XX:SurvivorRatio=32 -XX:+PerfDisableSharedMem -XX:MaxTenuringThreshold=1`. 12 GB (not 13) leaves room for native memory inside the 16 GiB container limit.
* simulation-distance stays 8 (owner: fine as is).
* **Refined Storage ghost items:** items whose data components hold a full ItemStack (ComputerCraft turtles with upgrades) cannot be matched on extraction (RS "inaccurate extraction"). `tools/rsfix.py` removes chosen component entries from `world/data/refinedstorage_storages.dat` (byte-identical round trip checked) and writes give commands with all components. Removed while the server was stopped: 7 turtles (5 entries), the IE "Super Special BluPrintz" blueprint, a Create Schematicannon and a Sophisticated backpack; given back to shadowflee in a shulker box. Keep turtles and other items with special data in chests, not RS.

## Elevators and Ender IO (1.14.0)

* **ElevatorMod** 1.11.4 (VsnGamer): elevator blocks (8 wool + ender pearl, dyeable). Stack them in a column: jump to go up, sneak to go down.
* **Ender IO** v8.2.15-beta: conduits (several types in one block) and machines (SAG Mill, Alloy Smelter, solar, soul binder...). Beta is the only 1.21.1 line; the owner chose to add it after being told. Bundles its own modules in one jar.
* Test: sandbox boots and stops cleanly; no Ender IO errors (the rest of the log errors are the old tretackshop recipe ones). `tools/compat.py`: no new findings.
* Release flow from 1.14.0: the packwiz update is pushed to branch `next` first and to `main` only right when the server restarts (1.13.0 was pushed early and players could not join for 1.5 h).

## Refined Storage (1.13.0, removed in 1.16.0)

Removed in 1.16.0 and replaced by AE2 (see above). Added at the owner's request as an easier, mid-game storage network next to AE2. **Refined Storage** 2.0.9 + official **EMI Integration** 1.0.0 and **Mekanism Integration** 1.2.0 (chemical storage). Advanced Peripherals' RS Bridge lets CC computers use it. ReDone Storage (bigger RS disks) was looked at and left out: 104 downloads, CurseForge page lists 1.20.1 while the file says 1.21.1, single uploader. MEGA Cells covers very large storage on the AE2 side. Test: boots and stops cleanly; a mixin warning about `refinedstorage.block.shape.ShapeCache` comes from another mod's optional RS1 mixin and is harmless. `tools/compat.py`: no new findings. No quests for RS yet.

## Computers, redstone and AE2 add-ons (1.12.0)

* **CC: Tweaked** 1.122.0: computers, turtles, monitors, modems. Ties in:
  * **Advanced Peripherals** 0.7.62b (beta, the only 1.21.1 line): ME Bridge (AE2), Mekanism integration, Chat Box, Player/Environment detectors, and more.
  * **CC:C Bridge** 1.7.3: Create peripherals (train stations, display sources and more). Create, Mekanism and Create Crafts & Additions also expose their own CC peripherals.
* **ProjectRed** 4.23.0 (Core, Transmission, Integration) + CodeChicken Lib + CB Multipart: red alloy wire, insulated wire, **bundled cable** (16 colours in one cable) and logic gates. Bundled cables talk to CC computers directly: `redstone.getBundledInput(side)`, `redstone.setBundledOutput(side, colors.combine(...))`, `colors.test(...)`.
* **Create power to FE and back** was already possible with **Create Crafts & Additions**: the Alternator (rotation to FE) and the Electric Motor (FE to rotation).
* **AE2 add-ons:** MEGA Cells 4.11.0 (1M to 256M cells, MEGA crafting CPUs), ExtendedAE 2.2.35 (+ Glodium; extended pattern providers, Assembler Matrix, wireless connector and more), Applied Mekanistics 1.6.3 (Mekanism chemicals in ME cells).
* AE2 is in the main "Electric" chapter (main 5 of 7) of the quest book.
* Test: sandbox boots and stops cleanly with all of these. `tools/compat.py`: no new findings. Harmless: ExtendedAE logs a loot-table error for `ex_emc_interface` (ProjectE block, not installed). ProjectRed/CB Multipart rendering with the Sodium 0.8 backport has not been checked on a real client.

## Dragons

**Book of Dragons** by MrMagister (How to Train Your Dragon-style dragons: tame, raise, breed by genes, ride with 3D flight), on its **FAUNA Engine**. Dragons only come from **roosts** (cliff, cave, glade, wetland, barrens structures) that generate in NEW chunks, so in this world they are past the 3000-block pre-generated square. Book of Dragons only tags vanilla and Terralith biomes for roosts; `quest_tags.js` adds matching Biomes O' Plenty biomes (our own picks; the third-party BOP compat datapack was not used because it also replaces the roost spawn table with an older copy). `overrides/config/bookofdragons-common.toml`: fire and block breaking stay off (defaults), `strangerReaction = 0.0` so dragons leave SWEM horses and other modded animals alone.

**Quest chapter "Dragons"** (side group, `quests-src/dragons.json`, 25 quests): Book, Viking Anvil and Hooligan trades, roost maps, finding a roost, reading what a wild dragon asks, riding out the bucking, taming, flying, whistle and Rattle-Staff, a home Dragon Roost, bonding, scales and scalemail, Night Fury, and "tame every species" as the capstone. Almost every task is one of Book of Dragons' own advancements, so the game checks it. Facts in the text were read from the mod jar (recipes, trades, lang). `pack/registered-*.json` were re-dumped 2026-12-12 so the checker knows the mod's ids.

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| Book of Dragons | 1.4.2-1.21.1 | 2026-11-18 | both | modrinth |
| FAUNA Engine | 1.3 | 2026-11-18 | both | modrinth |

### Worlds and dungeons

New biomes, better versions of normal dungeons, big new dungeons, and the Twilight Forest dimension.
These only change land nobody has visited yet. Land you've already explored stays the same.

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| Biomes O' Plenty | 21.1.0.14 | 2026-06-20 | both | modrinth |
| The Twilight Forest | twilightforest-1.21.1-4.8.3345-universal.jar | 2026-03-22 | both | curseforge |
| YUNG's Better Dungeons | 1.21.1-NeoForge-5.1.4 | 2024-12-01 | both | modrinth |
| YUNG's Better Mineshafts | 1.21.1-NeoForge-5.1.1 | 2024-10-14 | both | modrinth |
| YUNG's Better Strongholds | 1.21.1-NeoForge-5.1.3 | 2025-03-06 | both | modrinth |
| YUNG's Better Desert Temples | 1.21.1-NeoForge-4.1.5 | 2025-03-07 | both | modrinth |
| YUNG's Better Jungle Temples | 1.21.1-NeoForge-3.1.2 | 2024-11-21 | both | modrinth |
| YUNG's Better Ocean Monuments | 1.21.1-NeoForge-4.1.2 | 2024-11-21 | both | modrinth |
| YUNG's Better Witch Huts | 1.21.1-NeoForge-4.1.1 | 2024-10-14 | both | modrinth |
| YUNG's Better Nether Fortresses | 1.21.1-NeoForge-3.1.5 | 2025-06-01 | both | modrinth |
| YUNG's Better End Island | 1.21.1-NeoForge-3.1.2 | 2025-03-13 | both | modrinth |
| When Dungeons Arise | 2.1.68 | 2025-10-26 | both | modrinth |
| Dungeons and Taverns | v4.4.4+mod | 2024-09-29 | both | modrinth |
| TerraBlender | 4.1.0.8 | 2025-01-05 | both | modrinth |
| YUNG's API | 1.21.1-NeoForge-5.1.9 | 2026-09-16 | both | modrinth |

### Performance and visuals

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| ModernFix | 5.28.0+mc1.21.1 | 2026-11-28 | both | modrinth |
| FerriteCore | 7.0.3-neoforge | 2026-01-25 | both | modrinth |
| Sodium | mc1.21.1-0.8.15-neoforge | 2026-12-08 | client | modrinth |
| Iris | 1.8.14-beta.1+1.21.1-neoforge | 2026-06-13 | client | modrinth |
| Iris Veil Compat | 1.21.1+0.3.0-beta | 2026-06-19 | client | modrinth |
| Distant Horizons | 3.4.1-1.21.1 | 2026-12-09 | both | modrinth |

### Libraries

| Mod | Version | Updated | Side | Source |
| --- | --- | --- | --- | --- |
| Filters API | 1.1.0+1.21.1 | 2026-06-29 | both | modrinth |
| Create: Dragons Plus | 1.11.9 | 2026-09-17 | both | modrinth |
| GuideME | 21.1.22 | 2026-10-29 | both | modrinth |
| Better Advanced Tooltips | 2101.1.0-build.5 | 2026-08-04 | both | modrinth |
| Rhino | 2101.2.7-build.85+Rhino-1.21 | 2026-06-08 | both | modrinth |
| Architectury API | 13.0.12+neoforge | 2026-11-14 | both | modrinth |
| [Let's Do] Foundation | 1.1.2-neoforge | 2026-12-20 | both | modrinth |
| Resourceful Lib | 3.0.12 | 2024-12-08 | both | modrinth |
| Moonlight Lib | 1.21.1-3.9.6 | 2026-12-13 | both | modrinth |
| GlitchCore | 2.1.0.2 | 2026-05-18 | both | modrinth |
| Athena | 4.0.6 | 2026-05-09 | both | modrinth |
| Balm | 21.0.68+neoforge-1.21.1 | 2026-12-04 | both | modrinth |
| Sophisticated Core | 1.21.1-1.5.52.2544 | 2026-12-20 | both | modrinth |
| Industrial Foregoing | industrialforegoing-1.21-3.6.40.jar | 2026-11-29 | both | curseforge |
| Titanium | 1.21-4.0.57 | 2026-11-29 | both | modrinth |
| Pipez | neoforge-1.21.1-1.2.31 | 2026-07-01 | both | modrinth |
| QuarryPlus | 21.1.171 | 2026-11-28 | both | modrinth |
| Scalable Cat's Force | 3.7.1-build-11 | 2025-07-06 | both | modrinth |
| CC: Tweaked | 1.122.0 | 2026-11-19 | both | modrinth |
| Advanced Peripherals | 1.21.1-0.7.62b | 2026-06-10 | both | modrinth |
| CC:C Bridge | 1.7.3 | 2026-06-11 | both | modrinth |
| ProjectRed Core | 4.23.0 | 2026-07-25 | both | modrinth |
| ProjectRed Transmission | 4.23.0 | 2026-07-25 | both | modrinth |
| ProjectRed Integration | 4.23.0 | 2026-07-25 | both | modrinth |
| CodeChicken Lib | 4.6.1.529 | 2026-07-23 | both | modrinth |
| CB Multipart | 3.5.0.155 | 2025-12-01 | both | modrinth |
| MEGA Cells | 4.11.0 | 2026-04-19 | both | modrinth |
| ExtendedAE | 1.21-2.2.35-neoforge | 2026-08-08 | both | modrinth |
| Applied Mekanistics | 1.6.3 | 2025-10-12 | both | modrinth |
| Glodium | 1.21-2.2-neoforge | 2025-02-04 | both | modrinth |
| ElevatorMod | neoforge-1.21.1-1.11.4 | 2025-02-16 | both | modrinth |
| Ender IO | v8.2.15-beta | 2026-12-14 | both | modrinth |
| Lithium | mc1.21.1-0.15.4-neoforge | 2026-06-27 | both | modrinth |