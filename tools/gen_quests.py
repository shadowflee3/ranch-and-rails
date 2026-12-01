#!/usr/bin/env python3
"""Generate the Ranch & Rails FTB Quests book (FTB Quests 2101.x SNBT + lang file).

Every quest is written here as compact data, then turned into:
  overrides/config/ftbquests/quests/data.snbt
  overrides/config/ftbquests/quests/chapter_groups.snbt
  overrides/config/ftbquests/quests/chapters/<name>.snbt
  overrides/config/ftbquests/quests/lang/en_us.snbt
Item ids are checked against pack/item-index.json (built from the mod jars) before anything is written.
"""
import hashlib, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "overrides", "config", "ftbquests", "quests")
INDEX = json.load(open(os.path.join(ROOT, "pack", "item-index.json")))
INDEX.setdefault("kubejs", {})["shipping_bin"] = "Shipping Bin"
# Ground truth: every item id registered on the test server (exported by a test-only KubeJS script).
REGISTERED = set(json.load(open(os.path.join(ROOT, "pack", "registered-items.json")))["items"]) | {"kubejs:shipping_bin"}

VANILLA = set("""
wooden_axe wooden_pickaxe stone_pickaxe stone_axe iron_pickaxe iron_axe iron_hoe iron_ingot copper_ingot gold_ingot diamond emerald coal
oak_log oak_planks crafting_table furnace chest barrel torch lantern bread wheat wheat_seeds carrot potato beetroot pumpkin melon sugar_cane
apple egg milk_bucket white_wool leather hay_block composter bone_meal campfire water_bucket bucket lead saddle golden_carrot
cod salmon cooked_cod cooked_salmon tropical_fish pufferfish fishing_rod nautilus_shell glass glass_pane flower_pot candle white_bed
redstone quartz amethyst_shard lapis_lazuli raw_iron raw_copper raw_gold obsidian ender_pearl blaze_rod netherite_ingot sweet_berries
honey_bottle honeycomb beehive cooked_beef cooked_porkchop cooked_chicken cake cookie pumpkin_pie stone_bricks bricks oak_door oak_fence
book writable_book painting item_frame anvil smithing_table blast_furnace smoker cauldron brewing_stand clock compass map spyglass
iron_block gold_block diamond_block emerald_block copper_block nether_star dragon_egg elytra cobblestone dirt sand gravel clay_ball
""".split())

problems = []
for _a in sys.argv:
    if _a.startswith("--only="):
        pass


def iid(item):
    if item not in REGISTERED:
        prob(f"not a registered item: {item}")
    return item


def hid(*parts):
    h = hashlib.md5("/".join(parts).encode()).hexdigest().upper()
    return "%X" % (int(h[0], 16) & 7) + h[1:16]


# ---------- SNBT writer ----------
def snbt(v, ind=0):
    pad = "\t" * ind
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, D):
        return f"{v.v}d"
    if isinstance(v, L):
        return f"{v.v}L"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return f"{v}d"
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        if not v:
            return "[ ]"
        if all(not isinstance(x, (dict, list)) for x in v):
            return "[" + ", ".join(snbt(x) for x in v) + "]"
        return "[\n" + "\n".join(pad + "\t" + snbt(x, ind + 1) for x in v) + "\n" + pad + "]"
    if isinstance(v, dict):
        lines = []
        for k in sorted(v):
            key = k if re.fullmatch(r"[A-Za-z0-9_.+-]+", k) else json.dumps(k)
            lines.append(pad + "\t" + key + ": " + snbt(v[k], ind + 1))
        return "{\n" + "\n".join(lines) + "\n" + pad + "}"
    raise TypeError(v)


class D:
    def __init__(self, v): self.v = float(v)


class L:
    def __init__(self, v): self.v = int(v)


# ---------- quest DSL ----------
# task:   ("item", id, count) | ("give", id, count)  (give = consumed) | ("check",)
# reward: ("item", id, count) | ("coins", spurs) | ("stage", "rr:x") | ("xp", n)
COINS = [("numismatics:sun", 4096), ("numismatics:crown", 512), ("numismatics:cog", 64),
         ("numismatics:sprocket", 16), ("numismatics:bevel", 8), ("numismatics:spur", 1)]

lang = {}
quest_ids = {}  # chapter-local key -> id ; "chapter.key" -> id (global)


OTHER = json.load(open(os.path.join(ROOT, "pack", "registered-other.json")))
OTHER = {k: set(v) for k, v in OTHER.items()}
# Item tags the pack adds itself (overrides/kubejs/server_scripts/quest_tags.js) also count as real.
PACK_TAGS = set(re.findall(r"'(ranchrails:[a-z0-9_/]+)'", open(os.path.join(ROOT, "overrides", "kubejs", "server_scripts", "quest_tags.js")).read())) \
    if os.path.exists(os.path.join(ROOT, "overrides", "kubejs", "server_scripts", "quest_tags.js")) else set()
PLACE_RULES = {}  # rr_place_x -> block id, #block tag, @entity or @#entity tag
OURS = {}  # rr_check -> [task ids], written to kubejs/server_scripts/quest_check_ids.js
# Checks the pack's KubeJS script can complete (overrides/kubejs/server_scripts/quest_checks.js).
PACK_STAGES = set()
for _js in ("quest_checks.js", "shipping_bin.js"):
    _p = os.path.join(ROOT, "overrides", "kubejs", "server_scripts", _js)
    if os.path.exists(_p):
        _t = open(_p).read()
        PACK_STAGES |= set(re.findall(r"rrCheck\([a-z]+, '(rr_[a-z0-9_]+)'\)", _t))
        PACK_STAGES |= set(re.findall(r"\['(rr_placed_[a-z0-9_]+)', b =>", _t))  # RR_PLACED table


def real(kind, v):
    """Check a non-item target (block, entity, advancement, ...) against the test server dump."""
    if v.startswith("#"):
        pool = {"blocks": "block_tags", "entities": "entity_tags", "biomes": "biome_tags", "structures": "structure_tags"}[kind]
        if v[1:] not in OTHER[pool] and v[1:] not in PACK_TAGS:
            prob(f"not a registered {pool[:-1]}: {v}")
    elif v not in OTHER[kind]:
        prob(f"not a registered {kind[:-1]}: {v}")
    return v


def item_or_filter(spec):
    """An item id, or an FTB Filter System filter such as item_tag(ranchrails:western_saddles) / or(item(a)item(b))."""
    if "(" not in spec:
        return {"id": iid(spec), "count": 1}
    for kind, val in re.findall(r"(item_tag|item)\(([^()]+)\)", spec):
        if kind == "item":
            iid(val)
        elif val not in OTHER["item_tags"] and val not in PACK_TAGS:
            prob(f"not an item tag: {val}")
    return {"id": "ftbfiltersystem:smart_filter", "count": 1, "components": {"ftbfiltersystem:filter": spec}}


def title(tid, t, n):
    if len(t) > n and t[n]:
        lang[f"task.{tid}.title"] = t[n]


def build_task(qid, i, t):
    """Task kinds. Every one of them is checked by the game; there is no click-to-complete task.
    ("item"|"give", item-or-filter, count[, title])  have it on you | hand it in (consumed)
    ("adv", advancement[, title])                      earn an advancement
    ("stat", stat, value[, title])                     a vanilla/mod stat reaches value (cm for *_one_cm stats)
    ("place", "#tag"|block|"@entity"|"@#entity_tag"[, title])  place it yourself (or hang it), checked by quest_checks.js
    ("look", type, target, seconds[, title])           look at a block/entity - shows a progress bar, so the book does not use it
    ("use", type, target[, title])                     right-click a block/entity
    ("ours", rr_check[, title])                        completed by our KubeJS checks (quest_checks.js)
    ("kill", entity, count[, title]) ("biome", id[, title]) ("structure", id[, title]) ("dim", id[, title])
    ("auto", title)                                    completes by itself as soon as the quest unlocks (prize quests)
    """
    tid = hid(qid, "task", str(i))
    k = t[0]
    if k in ("item", "give"):
        d = {"id": tid, "type": "item", "item": item_or_filter(t[1])}
        if t[2] > 1:
            d["count"] = L(t[2])
        if k == "give":
            d["consume_items"] = True
        title(tid, t, 3)
        return d
    if k == "adv":
        title(tid, t, 2)
        return {"id": tid, "type": "advancement", "advancement": real("advancements", t[1]), "criterion": ""}
    if k == "stat":
        if t[1] not in OTHER["custom_stats"]:
            prob(f"not a custom stat: {t[1]}")
        title(tid, t, 3)
        return {"id": tid, "type": "stat", "stat": t[1], "value": int(t[2])}
    if k == "auto":
        title(tid, t, 1)
        return {"id": tid, "type": "stat", "stat": "minecraft:play_time", "value": 1}
    if k in ("look", "use"):
        typ, target = t[1], t[2]
        pool = "entities" if typ.startswith("entity") else "blocks"
        real(pool, ("#" + target) if typ.endswith("_tag") else target)
        if k == "look":
            title(tid, t, 4)
            return {"id": tid, "type": "observation", "observation_type": typ, "to_observe": target, "timer": L(int(t[3] * 20))}
        title(tid, t, 3)
        return {"id": tid, "type": "interaction", "interaction_type": typ, "to_interact": target}
    if k == "place":
        # Place a block yourself (or hang a painting / fish mount): completed by quest_checks.js.
        target = t[1]
        if target.startswith("@"):
            ent = target[1:]
            real("entities", ent)
        else:
            real("blocks", target)
        check = "rr_place_" + re.sub(r"[^a-z0-9]+", "_", target.lstrip("@#").split(":")[-1]).strip("_")
        if PLACE_RULES.get(check, target) != target:
            prob(f"two place targets share a check name: {check}")
        PLACE_RULES[check] = target
        OURS.setdefault(check, []).append(tid)
        title(tid, t, 2)
        return {"id": tid, "type": "custom"}
    if k == "ours":
        # Completed by our KubeJS checks (quest_checks.js) with "ftbquests change_progress <player> complete <task id>".
        if t[1] not in PACK_STAGES:
            prob(f"check not done by quest_checks.js: {t[1]}")
        OURS.setdefault(t[1], []).append(tid)
        title(tid, t, 2)
        return {"id": tid, "type": "custom"}
    if k == "kill":
        title(tid, t, 3)
        return {"id": tid, "type": "kill", "entity": real("entities", t[1]), "value": L(t[2])}
    if k == "biome":
        title(tid, t, 2)
        return {"id": tid, "type": "biome", "biome": real("biomes", t[1])}
    if k == "structure":
        title(tid, t, 2)
        return {"id": tid, "type": "structure", "structure": real("structures", t[1])}
    if k == "dim":
        title(tid, t, 2)
        return {"id": tid, "type": "dimension", "dimension": t[1]}
    if k == "check":
        prob(f"checkmark task in {qid} - every task must be something the game checks")
        return {"id": tid, "type": "checkmark"}
    raise ValueError(t)


def build_rewards(qid, rewards):
    out = []
    n = 0
    for r in rewards:
        if r[0] == "coins":
            spurs = r[1]
            if spurs <= 0:
                continue
            for coin, val in COINS:
                c = spurs // val
                if c:
                    out.append({"id": hid(qid, "reward", str(n)), "type": "item", "item": {"id": coin, "count": 1}, **({"count": c} if c > 1 else {})})
                    n += 1
                    spurs -= c * val
            continue
        rid = hid(qid, "reward", str(n)); n += 1
        if r[0] == "item":
            d = {"id": rid, "type": "item", "item": {"id": iid(r[1]), "count": 1}}
            if r[2] > 1:
                d["count"] = r[2]
            out.append(d)
        elif r[0] == "stage":
            out.append({"id": rid, "type": "stage", "stage": r[1], "team_reward": True})
        elif r[0] == "xp":
            out.append({"id": rid, "type": "xp", "xp": r[1]})
        else:
            raise ValueError(r)
    return out


SRC = os.path.join(ROOT, "quests-src")
SEEN = set()
ONLY = next((set(a[7:].split(",")) for a in sys.argv if a.startswith("--only=")), None)
CUR = [None]


def prob(msg):
    if ONLY is None or CUR[0] in ONLY:
        problems.append(f"[{CUR[0]}] {msg}")


def _load_src(name):
    path = os.path.join(SRC, name + ".json")
    if not os.path.exists(path):
        return None
    try:
        return json.load(open(path))
    except Exception as e:
        CUR[0] = name
        prob(f"JSON does not parse: {e}")
        return None


def chapter(name, title, icon, group, order, quests, subtitle=None, repeatable=False):
    CUR[0] = name
    SEEN.add(name)
    src = _load_src(name)
    if src:
        title, icon, order = src["title"], src["icon"], src.get("order", order)
        subtitle, repeatable = src.get("subtitle"), src.get("repeatable", repeatable)
        group = G[src["group"]] if src.get("group") else ""
        quests = [dict(q) for q in src["quests"]]
    elif os.environ.get("RR_EXPORT"):
        os.makedirs(SRC, exist_ok=True)
        gk = next((k for k, v in G.items() if v == group), "")
        json.dump({"name": name, "title": title, "icon": icon, "group": gk, "order": order, "subtitle": subtitle,
                   "repeatable": repeatable, "quests": quests}, open(os.path.join(SRC, name + ".json"), "w"), indent=1, ensure_ascii=False)
    # structural checks
    keys = [q.get("key") for q in quests]
    for k in set(keys):
        if keys.count(k) > 1:
            prob(f"duplicate quest key {k}")
    spots = {}
    for q in quests:
        for f in ("key", "title", "pos"):
            if f not in q:
                prob(f"quest {q.get('key')} is missing '{f}'")
        if "pos" in q:
            for k2, (x2, y2) in spots.items():
                if abs(q["pos"][0] - x2) < 1.0 and abs(q["pos"][1] - y2) < 1.0:
                    prob(f"quests {q['key']} and {k2} overlap (positions closer than 1.0)")
            spots[q.get("key")] = tuple(q["pos"])
        for line in ([q.get("title", ""), q.get("sub", "")] + list(q.get("desc", []))):
            if len(line) > 140:
                prob(f"quest {q.get('key')}: a text line is over 140 characters")
    quests = [q for q in quests if "key" in q and "title" in q and "pos" in q]
    cid = hid("chapter", name)
    lang[f"chapter.{cid}.title"] = title
    if subtitle:
        lang[f"chapter.{cid}.chapter_subtitle"] = [subtitle]
    for q in quests:
        quest_ids[f"{name}.{q['key']}"] = hid(name, q["key"])
    built = []
    for q in quests:
        qid = quest_ids[f"{name}.{q['key']}"]
        lang[f"quest.{qid}.title"] = q["title"]
        if q.get("sub"):
            lang[f"quest.{qid}.quest_subtitle"] = q["sub"]
        if q.get("desc"):
            lang[f"quest.{qid}.quest_desc"] = q["desc"]
        rw = list(q.get("rewards", []))
        if q.get("info"):
            # Info pages: something to read, no task and no reward.
            if q.get("tasks") or rw:
                prob(f"info page with a task or reward: {q['key']}")
            rw = []
        else:
            if not q.get("tasks"):
                prob(f"quest with no task: {q['key']} ({q['title']})")
            if not rw:
                prob(f"quest with no reward: {q['key']} ({q['title']})")
            if not any(r[0] == "xp" for r in rw) and not (repeatable or q.get("repeat")):
                rw.append(("xp", 25))
        q["rewards"] = rw
        deps = []
        for dkey in q.get("deps", []):
            full = dkey if "." in dkey else f"{name}.{dkey}"
            deps.append(full)
        qd = {"id": qid, "x": D(q["pos"][0]), "y": D(q["pos"][1]),
              "tasks": [build_task(qid, i, t) for i, t in enumerate(q.get("tasks") or [])],
              "rewards": build_rewards(qid, q.get("rewards", []))}
        if deps:
            qd["_deps"] = deps
        if q.get("size"):
            qd["size"] = D(q["size"])
        if q.get("shape"):
            qd["shape"] = q["shape"]
        if q.get("icon"):
            qd["icon"] = {"id": iid(q["icon"]), "count": 1}
        if repeatable or q.get("repeat"):
            qd["can_repeat"] = True
        if q.get("optional"):
            qd["optional"] = True
        built.append(qd)
    return {"name": name, "id": cid, "group": group, "order": order, "icon": iid(icon), "quests": built}


# =====================================================================================
# CONTENT
# =====================================================================================
G = {k: hid("group", k) for k in ["shop", "main", "side", "bundles", "guides", "collection"]}
GROUP_TITLES = {"shop": "Shop", "main": "Main Path", "side": "Side Chapters", "bundles": "Bundles",
                "guides": "Guides", "collection": "Collection"}
CH = []

# ---------------- Welcome ----------------
CH.append(chapter("welcome", "Welcome", "minecraft:book", "", 0, [
    dict(key="start", title="Welcome to Ranch & Rails", sub="Start here", size=2.0, shape="gear", pos=(0, 0),
         desc=["You start with nothing but a field and a dream.",
               "",
               "Raise horses, grow food, and build a ranch town.",
               "Then build machines, trains and airships.",
               "",
               "The &6Main Path&r unlocks new mods one chapter at a time.",
               "The &aSide Chapters&r are open any time. Their rewards help a lot.",
               "",
               "Tick the box to get a few things to start."],
         rewards=[("item", "minecraft:bread", 8), ("item", "minecraft:oak_log", 16), ("coins", 64)]),
    dict(key="money", title="How money works", sub="Coins and the shipping bin", deps=["start"], pos=(2.5, -1),
         icon="numismatics:cog",
         desc=["Money is Numismatics coins.",
               "Small to big: Spur, Bevel (8), Sprocket (16), Cog (64), Crown (512), Sun (4096).",
               "",
               "Sell food and goods in a &6Shipping Bin&r.",
               "Right-click it while holding a stack.",
               "You get paid at sunrise.",
               "",
               "Cooked food and drinks pay much more than raw crops."], rewards=[("coins", 16)]),
    dict(key="bin", title="Build a Shipping Bin", deps=["money"], pos=(5, -1), tasks=[("item", "kubejs:shipping_bin", 1)],
         desc=["Make a Shipping Bin from planks, slabs and a chest.", "Put it near your house."],
         rewards=[("coins", 32)]),
    dict(key="stages", title="Locked items", sub="Why some items have a lock", deps=["start"], pos=(2.5, 1), icon="create:cogwheel",
         desc=["Some mods start locked.", "Finish a chapter on the Main Path to unlock the next set of mods.",
               "Locked items show a lock in EMI and can't be crafted yet.",
               "", "Type &e/stage&r to see the progression map."], rewards=[("coins", 16)]),
    dict(key="team", title="Play together", sub="Teams share quests", deps=["start"], pos=(0, 2.5), icon="minecraft:white_bed",
         desc=["Make a team with &e/ftbteams party create&r.", "Your team shares quest progress and unlocks.",
               "Claim land on the map (press M) so nobody breaks your stuff."], rewards=[("item", "minecraft:white_bed", 1), ("coins", 16)]),
]))

# ---------------- Main path ----------------
def main_ch(name, order, title, icon, sub, quests):
    CH.append(chapter(name, title, icon, G["main"], order, quests, subtitle=sub))

main_ch("homestead", 0, "1 · Homestead", "swem:western_saddle_brown", "Hand tools, a first horse, a barn and a paddock", [
    dict(key="wood", title="Punch a tree", pos=(0, 0), tasks=[("item", "minecraft:oak_log", 16)],
         desc=["Every ranch starts with wood."], rewards=[("item", "minecraft:apple", 4)]),
    dict(key="tools", title="Stone tools", deps=["wood"], pos=(2, 0), tasks=[("item", "minecraft:stone_pickaxe", 1)],
         desc=["Make a stone pickaxe."], rewards=[("item", "minecraft:torch", 16)]),
    dict(key="farm", title="First field", deps=["tools"], pos=(4, -1.5), tasks=[("item", "minecraft:wheat", 16)],
         desc=["Plant wheat seeds near water.", "Crops grow faster in the right season."], rewards=[("item", "minecraft:bone_meal", 16)]),
    dict(key="pot", title="Cooking Pot", deps=["farm"], pos=(6, -2.5), tasks=[("item", "farmersdelight:cooking_pot", 1)],
         desc=["Cooked meals fill you up and sell for more."], rewards=[("coins", 24)]),
    dict(key="iron", title="Iron age", deps=["tools"], pos=(4, 1.5), tasks=[("item", "minecraft:iron_ingot", 16)],
         desc=["Find iron and smelt it."], rewards=[("item", "minecraft:raw_copper", 8)]),
    dict(key="horse", title="Find a horse", deps=["tools"], pos=(4, 0), size=1.25, icon="swem:halter_brown",
         tasks=[("check",)],
         desc=["SWEM horses spawn in plains and savannas.", "Make a halter so you can lead one home.",
               "Look in EMI for how to tame and care for them."], rewards=[("item", "swem:timothy_bushel", 8)]),
    dict(key="saddle", title="Tack up", deps=["horse", "iron"], pos=(6, 0.5), tasks=[("check",), ("check",)],
         desc=["A horse needs a saddle and a bridle before you can ride.", "Western tack is a good place to start."],
         rewards=[("item", "swem:western_blanket_brown", 1)]),
    dict(key="water", title="Water trough", deps=["horse"], pos=(6, 2), tasks=[("item", "swem:water_trough", 1)],
         desc=["Horses get thirsty. Keep a trough by the stable."], rewards=[("item", "swem:oat_bushel", 8)]),
    dict(key="stall", title="A barn of your own", deps=["saddle", "water"], pos=(8, 1), tasks=[("item", "swem:oak_stall_horse", 4)],
         desc=["Build a barn with a few stalls.", "Put hay and water in each one."], rewards=[("item", "sophisticatedbackpacks:backpack", 1), ("coins", 64)]),
    dict(key="gate", title="Gate: The Mechanical Age", sub="Unlocks Create", deps=["stall", "pot"], pos=(10, 0), size=2.0, shape="hexagon",
         icon="create:cogwheel", tasks=[("check",)],
         desc=["Your homestead is up and running.", "", "Claim this to unlock &6Create&r for your whole team."],
         rewards=[("stage", "rr:mechanical"), ("item", "waystones:waystone", 1), ("item", "swem:all_xp_potion", 1), ("coins", 128), ("xp", 100)]),
])

main_ch("mechanical", 1, "2 · Mechanical Age", "create:water_wheel", "Create basics: water wheels, auto feed and water", [
    dict(key="alloy", title="Andesite Alloy", deps=["homestead.gate"], pos=(0, 0), tasks=[("item", "create:andesite_alloy", 16)],
         desc=["The base of every early Create machine.", "Mix andesite with iron nuggets."], rewards=[("item", "create:cogwheel", 8)]),
    dict(key="wheel", title="Water power", deps=["alloy"], pos=(2, 0), tasks=[("item", "create:water_wheel", 1)],
         desc=["Water wheels turn flowing water into rotation."], rewards=[("item", "create:shaft", 16)]),
    dict(key="goggles", title="See the stress", deps=["alloy"], pos=(2, -1.5), tasks=[("item", "create:goggles", 1)],
         desc=["Engineer's Goggles show how much power a machine needs."], rewards=[("coins", 16)]),
    dict(key="mill", title="Millstone", deps=["wheel"], pos=(4, -1), tasks=[("item", "create:millstone", 1)],
         desc=["Grind wheat into flour for bread and baking."], rewards=[("item", "minecraft:wheat", 32)]),
    dict(key="press", title="Mechanical Press", deps=["wheel"], pos=(4, 1), tasks=[("item", "create:mechanical_press", 1)],
         desc=["Press iron into sheets for better machines."], rewards=[("item", "minecraft:iron_ingot", 8)]),
    dict(key="harvest", title="Auto harvest", deps=["mill"], pos=(6, -1.5), tasks=[("item", "create:mechanical_harvester", 2)],
         desc=["Put harvesters on a moving frame to farm for you."], rewards=[("coins", 48)]),
    dict(key="mixer", title="Mixer and basin", deps=["press"], pos=(6, 1), tasks=[("item", "create:mechanical_mixer", 1), ("item", "create:basin", 1)],
         desc=["Mixers make dough, alloys and horse feed in bulk."], rewards=[("item", "create:zinc_ingot", 8)]),
    dict(key="feed", title="Automatic feed", deps=["harvest", "mixer"], pos=(8, 0), tasks=[("item", "swem:timothy_bale", 16)],
         desc=["Set up a farm that keeps the barn full of hay."], rewards=[("coins", 64)]),
    dict(key="gate", title="Gate: Brass and Rail", sub="Unlocks brass and trains", deps=["feed"], pos=(10, 0), size=2.0, shape="hexagon",
         icon="create:brass_ingot", tasks=[("item", "create:blaze_burner", 1)],
         desc=["A Blaze Burner heats the mixer hot enough for brass.", "", "Bring one to unlock &6brass, trains and Crafts & Additions&r."],
         rewards=[("stage", "rr:brass"), ("item", "sophisticatedbackpacks:iron_backpack", 1), ("item", "sophisticatedbackpacks:pickup_upgrade", 1), ("coins", 192), ("xp", 200)]),
])

main_ch("brass", 2, "3 · Brass and Rail", "create:track", "Brass, trains, Create power turned into FE", [
    dict(key="brass", title="Brass", deps=["mechanical.gate"], pos=(0, 0), tasks=[("item", "create:brass_ingot", 32)],
         desc=["Mix copper and zinc with heat."], rewards=[("item", "create:brass_casing", 8)]),
    dict(key="tube", title="Electron Tube", deps=["brass"], pos=(2, -1), tasks=[("item", "create:electron_tube", 8)], rewards=[("coins", 32)]),
    dict(key="precision", title="Precision Mechanism", deps=["tube"], pos=(4, -1.5), tasks=[("item", "create:precision_mechanism", 2)],
         desc=["Made on a belt with deployers. Take your time."], rewards=[("coins", 64)]),
    dict(key="track", title="Lay track", deps=["brass"], pos=(2, 1), tasks=[("item", "create:track", 64)],
         desc=["Plan a line from your ranch to your mine."], rewards=[("item", "minecraft:iron_ingot", 16)]),
    dict(key="station", title="Train station", deps=["track"], pos=(4, 1), tasks=[("item", "create:track_station", 2), ("item", "create:controls", 1)],
         desc=["Two stations and a set of controls make a train line."], rewards=[("item", "create:schedule", 2)]),
    dict(key="motor", title="Electric Motor", deps=["precision"], pos=(6, -1), tasks=[("item", "createaddition:electric_motor", 1)],
         desc=["Crafts & Additions turns power into rotation and back."], rewards=[("item", "createaddition:copper_wire", 16)]),
    dict(key="alt", title="Alternator", deps=["motor"], pos=(8, -1), tasks=[("item", "createaddition:alternator", 1)],
         desc=["Make FE power from Create rotation.", "Later machines run on FE."], rewards=[("coins", 96)]),
    dict(key="vendor", title="Open a shop", deps=["brass"], pos=(2, 2.5), tasks=[("item", "numismatics:vendor", 1)], optional=True,
         desc=["A Vendor sells your goods to other players for coins."], rewards=[("coins", 64)]),
    dict(key="gate", title="Gate: Steam and Steel", sub="Unlocks Immersive Engineering", deps=["alt", "station"], pos=(10, 0), size=2.0, shape="hexagon",
         icon="immersiveengineering:ingot_steel", tasks=[("item", "create:steam_engine", 1)],
         desc=["Build a steam engine to show you're ready for heavy industry.", "", "Unlocks &6Immersive Engineering&r."],
         rewards=[("stage", "rr:steel"), ("item", "swem:horse_armor_gold", 1), ("item", "waystones:warp_stone", 1), ("coins", 256), ("xp", 300)]),
])

main_ch("steel", 3, "4 · Steam and Steel", "immersiveengineering:ingot_steel", "Immersive Engineering: steel, steam, multiblocks", [
    dict(key="manual", title="Engineer's Manual", deps=["brass.gate"], pos=(0, 0), tasks=[("item", "immersiveengineering:manual", 1)],
         desc=["The manual shows how to build every multiblock."], rewards=[("item", "immersiveengineering:hammer", 1)]),
    dict(key="coke", title="Coke oven", deps=["manual"], pos=(2, -1), tasks=[("item", "immersiveengineering:cokebrick", 27)],
         desc=["Build a 3x3x3 coke oven and hit it with the hammer."], rewards=[("item", "minecraft:coal", 32)]),
    dict(key="cokefuel", title="Coal coke", deps=["coke"], pos=(4, -1), tasks=[("item", "immersiveengineering:coal_coke", 16)], rewards=[("coins", 32)]),
    dict(key="blast", title="Blast furnace", deps=["cokefuel"], pos=(6, -1), tasks=[("item", "immersiveengineering:blastbrick", 27)], rewards=[("coins", 48)]),
    dict(key="steel", title="Steel", deps=["blast"], pos=(8, -1), tasks=[("item", "immersiveengineering:ingot_steel", 32)],
         desc=["Steel goes into almost everything from here on."], rewards=[("coins", 96)]),
    dict(key="wood", title="Treated wood", deps=["manual"], pos=(2, 1), tasks=[("item", "immersiveengineering:treated_wood_horizontal", 32)],
         desc=["Treated wood looks great on barns and fences too."], rewards=[("coins", 24)]),
    dict(key="wire", title="Power lines", deps=["wood"], pos=(4, 1), tasks=[("item", "immersiveengineering:wirecoil_copper", 8), ("item", "immersiveengineering:connector_lv", 4)],
         rewards=[("item", "immersiveengineering:capacitor_lv", 1)]),
    dict(key="windmill", title="Windmill", deps=["wire"], pos=(6, 1), tasks=[("item", "immersiveengineering:windmill", 1)],
         desc=["Free power on any windy hill."], rewards=[("coins", 48)]),
    dict(key="light", title="Engineering blocks", deps=["steel", "windmill"], pos=(8, 1), tasks=[("item", "immersiveengineering:light_engineering", 16), ("item", "immersiveengineering:heavy_engineering", 8)],
         rewards=[("coins", 96)]),
    dict(key="gate", title="Gate: Flight", sub="Unlocks Create Aeronautics", deps=["light"], pos=(10, 0), size=2.0, shape="hexagon",
         icon="aeronautics:propeller_bearing", tasks=[("item", "immersiveengineering:plate_steel", 16)],
         desc=["Steel plates for a strong airframe.", "", "Unlocks &6Create Aeronautics&r."],
         rewards=[("stage", "rr:flight"), ("item", "sophisticatedbackpacks:gold_backpack", 1), ("item", "sophisticatedbackpacks:magnet_upgrade", 1), ("coins", 384), ("xp", 400)]),
])

main_ch("flight", 4, "5 · Flight", "aeronautics:white_envelope", "Aeronautics airships, including horse transport", [
    dict(key="goggles", title="Aviator's Goggles", deps=["steel.gate"], pos=(0, 0), tasks=[("item", "aeronautics:aviators_goggles", 1)], rewards=[("coins", 32)]),
    dict(key="envelope", title="Balloon envelope", deps=["goggles"], pos=(2, -1), tasks=[("item", "aeronautics:white_envelope", 32)],
         desc=["Envelopes hold hot air. More envelope means more lift."], rewards=[("coins", 48)]),
    dict(key="burner", title="Hot air", deps=["envelope"], pos=(4, -1), tasks=[("item", "aeronautics:adjustable_burner", 1)], rewards=[("coins", 48)]),
    dict(key="assembler", title="Physics Assembler", deps=["goggles"], pos=(2, 1), tasks=[("item", "simulated:physics_assembler", 1)],
         desc=["Turns a build into a moving vehicle."], rewards=[("coins", 48)]),
    dict(key="wheel", title="Take the helm", deps=["assembler"], pos=(4, 1), tasks=[("item", "simulated:steering_wheel", 1), ("item", "simulated:throttle_lever", 1)], rewards=[("coins", 48)]),
    dict(key="balloon", title="First balloon", sub="Get off the ground", deps=["burner", "wheel"], pos=(6, 0), size=1.5, tasks=[("check",)],
         desc=["Build a small balloon and fly it over your ranch."], rewards=[("coins", 128)]),
    dict(key="prop", title="Propellers", deps=["balloon"], pos=(8, -1), tasks=[("item", "aeronautics:propeller_bearing", 2), ("item", "aeronautics:andesite_propeller", 2)], rewards=[("coins", 96)]),
    dict(key="levitite", title="Levitite", deps=["balloon"], pos=(8, 1), tasks=[("item", "aeronautics:levitite", 8)],
         desc=["Magic floating rock. Lift without a balloon."], rewards=[("coins", 96)]),
    dict(key="horsebox", title="Flying horse box", sub="Fly your horses between towns", deps=["prop", "levitite"], pos=(10, 0), size=1.5, tasks=[("check",)],
         desc=["Build an airship with a stall big enough for a horse.", "Fly it to another town and back."], rewards=[("coins", 256)]),
    dict(key="gate", title="Gate: Electric Age", sub="Unlocks Mekanism and AE2", deps=["horsebox"], pos=(12, 0), size=2.0, shape="hexagon",
         icon="mekanism:metallurgic_infuser", tasks=[("item", "createaddition:modular_accumulator", 4)],
         desc=["Store enough power to run real machines.", "", "Unlocks &6Mekanism&r and &6Applied Energistics 2&r."],
         rewards=[("stage", "rr:electric"), ("item", "minecraft:elytra", 1), ("item", "swem:horse_armor_diamond", 1), ("coins", 512), ("xp", 500)]),
])

main_ch("electric", 5, "6 · Electric Age", "mekanism:metallurgic_infuser", "Mekanism power and ore doubling, AE2 storage", [
    dict(key="osmium", title="Osmium", deps=["flight.gate"], pos=(0, -1), tasks=[("item", "mekanism:ingot_osmium", 16)], rewards=[("coins", 32)]),
    dict(key="infuser", title="Metallurgic Infuser", deps=["osmium"], pos=(2, -1), tasks=[("item", "mekanism:metallurgic_infuser", 1)], rewards=[("coins", 48)]),
    dict(key="enrich", title="Ore doubling", deps=["infuser"], pos=(4, -1), tasks=[("item", "mekanism:enrichment_chamber", 1)],
         desc=["Two ingots from every ore."], rewards=[("coins", 64)]),
    dict(key="cube", title="Energy Cube", deps=["infuser"], pos=(4, -2.5), tasks=[("item", "mekanism:basic_energy_cube", 1)], rewards=[("coins", 48)]),
    dict(key="gen", title="Clean power", deps=["cube"], pos=(6, -2.5), tasks=[("item", "mekanismgenerators:wind_generator", 2)], rewards=[("coins", 96)]),
    dict(key="certus", title="Certus Quartz", deps=["flight.gate"], pos=(0, 1), tasks=[("item", "ae2:certus_quartz_crystal", 16)],
         desc=["Find meteorites with a Meteorite Compass."], rewards=[("item", "ae2:charged_certus_quartz_crystal", 4)]),
    dict(key="inscriber", title="Inscriber", deps=["certus"], pos=(2, 1), tasks=[("item", "ae2:inscriber", 1)], rewards=[("coins", 48)]),
    dict(key="processors", title="Processors", deps=["inscriber"], pos=(4, 1), tasks=[("item", "ae2:logic_processor", 4), ("item", "ae2:calculation_processor", 4), ("item", "ae2:engineering_processor", 4)], rewards=[("coins", 96)]),
    dict(key="me", title="ME network", deps=["processors"], pos=(6, 1), tasks=[("item", "ae2:controller", 1), ("item", "ae2:drive", 1), ("item", "ae2:crafting_terminal", 1)],
         desc=["All your items in one searchable screen."], rewards=[("item", "ae2:item_storage_cell_1k", 2)]),
    dict(key="gate", title="Gate: Endgame", sub="Unlocks fusion and the MekaSuit", deps=["enrich", "gen", "me"], pos=(9, 0), size=2.0, shape="hexagon",
         icon="mekanismgenerators:fusion_reactor_controller", tasks=[("item", "mekanism:digital_miner", 1)],
         desc=["A Digital Miner proves your factory is ready.", "", "Unlocks the &6Endgame&r."],
         rewards=[("stage", "rr:endgame"), ("item", "sophisticatedbackpacks:diamond_backpack", 1), ("item", "minecraft:netherite_ingot", 4), ("coins", 1024), ("xp", 800)]),
])

main_ch("endgame", 6, "7 · Endgame", "mekanismgenerators:fusion_reactor_controller", "Fusion power, big automation, the final builds", [
    dict(key="fusion", title="Fusion reactor", deps=["electric.gate"], pos=(0, 0), size=1.5, tasks=[("item", "mekanismgenerators:fusion_reactor_controller", 1)],
         desc=["The biggest power source in the pack."], rewards=[("coins", 1024)]),
    dict(key="suit", title="MekaSuit", deps=["fusion"], pos=(2, -1), tasks=[("item", "mekanism:mekasuit_helmet", 1), ("item", "mekanism:mekasuit_bodyarmor", 1), ("item", "mekanism:mekasuit_pants", 1), ("item", "mekanism:mekasuit_boots", 1)],
         rewards=[("coins", 2048)]),
    dict(key="sps", title="Antimatter", deps=["fusion"], pos=(2, 1), tasks=[("item", "mekanism:sps_casing", 16)], rewards=[("coins", 2048)]),
    dict(key="town", title="A finished ranch town", sub="The last quest", deps=["suit", "sps"], pos=(4, 0), size=2.5, shape="gear",
         icon="swem:western_saddle_brown", tasks=[("check",)],
         desc=["Barns, a train line, an airship port, shops and happy horses.", "", "Tick this when your town feels done. Congratulations!"],
         rewards=[("item", "numismatics:sun", 2), ("xp", 2000)]),
])

# ---------------- Side chapters ----------------
def side_ch(name, order, title, icon, quests, sub=None):
    CH.append(chapter(name, title, icon, G["side"], order, quests, subtitle=sub))

side_ch("horse_training", 0, "Horse Training and Shows", "swem:jump_xc_gold", [
    dict(key="brush", title="Grooming", pos=(0, 0), tasks=[("item", "swem:brush", 1)], desc=["A brushed horse is a happy horse."], rewards=[("coins", 16)]),
    dict(key="cones", title="Practice course", deps=["brush"], pos=(2, 0), tasks=[("check",)], desc=["Set up cones and practice turns."], rewards=[("coins", 24)]),
    dict(key="speed", title="Speed training", deps=["cones"], pos=(4, -1), tasks=[("item", "swem:speed_xp_potion", 1)], rewards=[("coins", 48)]),
    dict(key="jump", title="Jump training", deps=["cones"], pos=(4, 1), tasks=[("item", "swem:jump_xp_potion", 1)], rewards=[("coins", 48)]),
    dict(key="xc", title="Cross-country course", deps=["speed", "jump"], pos=(6, 0), tasks=[("item", "swem:jump_xc_bronze", 4)], rewards=[("item", "waystones:waystone", 1)]),
    dict(key="show", title="Host a horse show", sub="Invite your friends", deps=["xc"], pos=(8, 0), size=1.5, tasks=[("item", "swem:jump_xc_gold", 4)],
         desc=["Build a show ring and hold an event."], rewards=[("item", "sophisticatedbackpacks:iron_backpack", 1), ("coins", 256)]),
])
side_ch("horse_care", 1, "Breeding and Horse Care", "swem:booster_health", [
    dict(key="feeder", title="Grain feeder", pos=(0, 0), tasks=[("check",)], rewards=[("item", "swem:oat_bushel", 16)]),
    dict(key="hay", title="Good hay", deps=["feeder"], pos=(2, 0), tasks=[("item", "swem:alfalfa_bale", 8)], rewards=[("coins", 32)]),
    dict(key="quality", title="Quality bale", deps=["hay"], pos=(4, 0), tasks=[("item", "swem:quality_bale", 4)], desc=["The best feed for a growing foal."], rewards=[("coins", 64)]),
    dict(key="heal", title="First aid", pos=(0, 2), tasks=[("item", "swem:booster_health", 2)], rewards=[("coins", 32)]),
    dict(key="tack_box", title="Tack room", deps=["feeder"], pos=(2, -2), tasks=[("check",), ("item", "swem:saddle_rack", 2)], rewards=[("coins", 48)]),
    dict(key="breed", title="A new foal", sub="Breed two horses", deps=["quality", "heal"], pos=(6, 0), size=1.5, tasks=[("check",)], rewards=[("coins", 256), ("item", "plushie_buddies:plushie_donkey", 1)]),
])
side_ch("kitchen", 2, "Kitchen and Brewing", "farmersdelight:cooking_pot", [
    dict(key="board", title="Cutting board", pos=(0, 0), tasks=[("item", "farmersdelight:cutting_board", 1), ("item", "farmersdelight:iron_knife", 1)], rewards=[("coins", 16)]),
    dict(key="stew", title="Beef stew", deps=["board"], pos=(2, -1), tasks=[("item", "farmersdelight:beef_stew", 4)], rewards=[("coins", 32)]),
    dict(key="dough", title="Dough", deps=["board"], pos=(2, 1), tasks=[("item", "farm_and_charm:dough", 8)], rewards=[("coins", 16)]),
    dict(key="bakery", title="Bake a cake", deps=["dough"], pos=(4, 1), tasks=[("item", "bakery:strawberry_cake", 1)], rewards=[("item", "bakery:cake_stand", 1)]),
    dict(key="tea", title="Tea time", deps=["board"], pos=(2, -2.5), tasks=[("item", "herbalbrews:tea_kettle", 1)], rewards=[("coins", 24)]),
    dict(key="wine", title="Wine press", deps=["stew"], pos=(4, -1), tasks=[("item", "vinery:apple_press", 1), ("item", "vinery:fermentation_barrel", 1)], rewards=[("coins", 48)]),
    dict(key="vintage", title="First vintage", deps=["wine"], pos=(6, -1), tasks=[("item", "vinery:red_wine", 4)], desc=["Wine sells for a lot in the shipping bin."], rewards=[("coins", 96)]),
    dict(key="beer", title="Brewhouse", deps=["dough"], pos=(4, 2.5), tasks=[("item", "brewery:copper_brewingstation", 1)], rewards=[("coins", 48)]),
    dict(key="pint", title="A cold one", deps=["beer"], pos=(6, 2.5), tasks=[("item", "brewery:beer_wheat", 4)], rewards=[("coins", 64)]),
    dict(key="feast", title="Ranch feast", sub="Cook for the whole town", deps=["vintage", "bakery", "pint"], pos=(8, 0.5), size=1.5, tasks=[("check",)], rewards=[("coins", 256)]),
])
side_ch("farm", 3, "Farm, Garden and Fishing", "farmersdelight:rich_soil", [
    dict(key="compost", title="Organic compost", pos=(0, 0), tasks=[("item", "farmersdelight:organic_compost", 4)], rewards=[("item", "farmersdelight:rich_soil", 8)]),
    dict(key="veg", title="Vegetable patch", deps=["compost"], pos=(2, -1), tasks=[("item", "farmersdelight:tomato", 16), ("item", "farmersdelight:cabbage", 16), ("item", "farmersdelight:onion", 16)], rewards=[("coins", 32)]),
    dict(key="grains", title="Grain field", deps=["compost"], pos=(2, 1), tasks=[("item", "farm_and_charm:barley", 32), ("item", "farm_and_charm:oat", 32)], rewards=[("coins", 32)]),
    dict(key="grapes", title="Vineyard", deps=["veg"], pos=(4, -1), tasks=[("item", "vinery:red_grape", 32)], rewards=[("coins", 48)]),
    dict(key="market", title="Seed market", deps=["grains"], pos=(4, 1), tasks=[("item", "farmingforblockheads:market", 1)], desc=["Buy seeds and saplings you can't find."], rewards=[("coins", 64)]),
    dict(key="rod", title="Better rod", pos=(0, 3), tasks=[("item", "aquaculture:iron_fishing_rod", 1)], rewards=[("item", "aquaculture:iron_hook", 1)]),
    dict(key="catch", title="River catch", deps=["rod"], pos=(2, 3), tasks=[("item", "aquaculture:smallmouth_bass", 4), ("item", "aquaculture:brown_trout", 4), ("item", "aquaculture:catfish", 2)], rewards=[("coins", 48)]),
    dict(key="neptune", title="Neptune's Bounty", deps=["catch"], pos=(4, 3), tasks=[("item", "aquaculture:neptunes_bounty", 1)], desc=["A rare treasure chest from the sea."], rewards=[("coins", 128)]),
    dict(key="harvest", title="Harvest festival", sub="A full year of farming", deps=["grapes", "market", "neptune"], pos=(6, 1), size=1.5, tasks=[("check",)], rewards=[("coins", 256)]),
])
side_ch("ranch_building", 4, "Ranch Building", "mcwroofs:oak_roof" if "oak_roof" in INDEX.get("mcwroofs", {}) else "minecraft:oak_planks", [
    dict(key="chipped", title="Carpenter's Table", pos=(0, 0), tasks=[("item", "chipped:carpenters_table", 1)], desc=["Chipped benches turn one block into dozens of styles."], rewards=[("coins", 16)]),
    dict(key="mason", title="Mason's Table", deps=["chipped"], pos=(2, -1), tasks=[("item", "chipped:mason_table", 1)], rewards=[("coins", 16)]),
    dict(key="kitchen", title="Kitchen", deps=["chipped"], pos=(2, 1), tasks=[("item", "mcwfurnitures:oak_kitchen_cabinet", 4), ("item", "mcwfurnitures:oak_kitchen_sink", 1)], rewards=[("coins", 32)]),
    dict(key="living", title="Living room", deps=["kitchen"], pos=(4, 1), tasks=[("item", "another_furniture:oak_chair", 4), ("item", "another_furniture:oak_table", 1)], rewards=[("coins", 32)]),
    dict(key="lights", title="Lights and lamps", deps=["living"], pos=(6, 1), tasks=[("item", "mcwlights:bell_lantern", 4)], rewards=[("coins", 32)]),
    dict(key="decor", title="Little touches", deps=["mason"], pos=(4, -1), tasks=[("item", "supplementaries:flower_box", 4), ("item", "supplementaries:jar", 2), ("item", "supplementaries:globe", 2)], rewards=[("coins", 32)]),
    dict(key="bed", title="Cozy bedroom", deps=["decor"], pos=(6, -1), tasks=[("item", "comforts:hammock_white", 1), ("item", "handcrafted:white_sheet", 1)], rewards=[("coins", 32)]),
    dict(key="home", title="Dream home", sub="Show it off", deps=["lights", "bed"], pos=(8, 0), size=1.5, tasks=[("check",)], rewards=[("coins", 256), ("item", "plushie_buddies:plushie_cat", 1)]),
])
side_ch("market", 5, "Market and Trade", "numismatics:vendor", [
    dict(key="ship", title="First shipment", pos=(0, 0), tasks=[("item", "kubejs:shipping_bin", 1)], desc=["Sell anything you grow or cook."], rewards=[("coins", 16)]),
    dict(key="cog", title="Your first Cog", deps=["ship"], pos=(2, 0), tasks=[("item", "numismatics:cog", 1)], desc=["Earn 64 spurs from shipping."], rewards=[("coins", 32)]),
    dict(key="crown", title="A Crown", deps=["cog"], pos=(4, 0), tasks=[("item", "numismatics:crown", 1)], desc=["Earn 512 spurs."], rewards=[("coins", 128)]),
    dict(key="sun", title="A Sun", sub="Rich rancher", deps=["crown"], pos=(6, 0), size=1.5, tasks=[("item", "numismatics:sun", 1)], desc=["Earn 4096 spurs."], rewards=[("item", "plushie_buddies:plushie_allay", 1)]),
    dict(key="bank", title="Open a bank account", deps=["cog"], pos=(4, 1.5), tasks=[("item", "numismatics:bank_terminal", 1)], optional=True, rewards=[("coins", 64)]),
])
side_ch("getting_started", 6, "Getting Started (QoL tips)", "minecraft:compass", [
    dict(key="emi", title="Look things up", pos=(0, 0), desc=["Press R on any item to see how to make it.", "Press U to see what it's used for."], rewards=[("coins", 8)]),
    dict(key="map", title="Map and minimap", deps=["emi"], pos=(2, 0), desc=["Press M for the map. Claim land there so it's safe."], rewards=[("coins", 8)]),
    dict(key="bag", title="Backpack", deps=["map"], pos=(4, 0), tasks=[("item", "sophisticatedbackpacks:backpack", 1)], rewards=[("coins", 16)]),
    dict(key="ultimine", title="Mine a whole vein", deps=["bag"], pos=(6, 0), desc=["Hold the backtick key (`) while you mine to break a whole vein or tree."], rewards=[("coins", 8)]),
    dict(key="waystone", title="Fast travel", deps=["ultimine"], pos=(8, 0), tasks=[("item", "waystones:waystone", 1)], rewards=[("item", "waystones:warp_stone", 1)]),
])

# ---------------- Shop (repeatable) ----------------
def shop_q(key, title, cost_item, cost_n, reward, pos):
    return dict(key=key, title=title, pos=pos, repeat=True, tasks=[("give", cost_item, cost_n)], rewards=[reward],
                desc=[f"Hand in coins, get goods. You can do this as many times as you like."])
CH.append(chapter("building_shop", "Building Shop", "minecraft:bricks", G["shop"], 0, [
    shop_q("logs", "64 Oak Logs", "numismatics:sprocket", 2, ("item", "minecraft:oak_log", 64), (0, 0)),
    shop_q("bricks", "64 Bricks", "numismatics:sprocket", 3, ("item", "minecraft:bricks", 64), (1.5, 0)),
    shop_q("stone", "64 Stone Bricks", "numismatics:sprocket", 2, ("item", "minecraft:stone_bricks", 64), (3, 0)),
    shop_q("glass", "64 Glass", "numismatics:sprocket", 2, ("item", "minecraft:glass", 64), (4.5, 0)),
    shop_q("lantern", "16 Lanterns", "numismatics:sprocket", 2, ("item", "minecraft:lantern", 16), (0, 1.5)),
    shop_q("treated", "64 Treated Wood", "numismatics:cog", 1, ("item", "immersiveengineering:treated_wood_horizontal", 64), (1.5, 1.5)),
    shop_q("sand", "64 Sand", "numismatics:bevel", 2, ("item", "minecraft:sand", 64), (3, 1.5)),
    shop_q("clay", "32 Clay", "numismatics:bevel", 3, ("item", "minecraft:clay_ball", 32), (4.5, 1.5)),
], repeatable=True))
CH.append(chapter("feed_shop", "Feed and Tack Shop", "swem:timothy_bale", G["shop"], 1, [
    shop_q("timothy", "16 Timothy Bales", "numismatics:sprocket", 2, ("item", "swem:timothy_bale", 16), (0, 0)),
    shop_q("alfalfa", "16 Alfalfa Bales", "numismatics:sprocket", 3, ("item", "swem:alfalfa_bale", 16), (1.5, 0)),
    shop_q("oats", "32 Oat Bushels", "numismatics:sprocket", 2, ("item", "swem:oat_bushel", 32), (3, 0)),
    shop_q("quality", "4 Quality Bales", "numismatics:cog", 1, ("item", "swem:quality_bale", 4), (4.5, 0)),
    shop_q("heal", "Horse Heal Potion", "numismatics:sprocket", 3, ("item", "swem:booster_health", 1), (0, 1.5)),
    shop_q("saddle", "Western Saddle", "numismatics:cog", 2, ("item", "swem:western_saddle_brown", 1), (1.5, 1.5)),
    shop_q("bridle", "Western Bridle", "numismatics:cog", 1, ("item", "swem:western_bridle_brown", 1), (3, 1.5)),
    shop_q("halter", "Halter", "numismatics:sprocket", 2, ("item", "swem:halter_brown", 1), (4.5, 1.5)),
], repeatable=True))

# ---------------- Bundles ----------------
# Each slot pays you back right away (coins worth more than shipping the items, plus XP).
# The finished bundle gives real items, not just coins.
def bundle(name, order, title, icon, slots, reward, note):
    qs = []
    for i, (item, n, pay) in enumerate(slots):
        qs.append(dict(key=f"s{i}", title=INDEX.get(item.split(':')[0], {}).get(item.split(':')[1], item.split(':')[1].replace('_', ' ').title()),
                       pos=((i % 3) * 1.5 - 1.5, -2 if i < 3 else 2), tasks=[("give", item, n)],
                       desc=[f"Hand in {n}. You get paid for it right away."],
                       rewards=[("coins", pay), ("xp", 30)]))
    qs.append(dict(key="hub", title=f"{title} Bundle", sub="Fill every slot", deps=[f"s{i}" for i in range(len(slots))],
                   pos=(0, 0), size=2.5, shape="gear", icon=icon, tasks=[("check",)], desc=[note, "", "Hand in every item around this bundle to claim the big reward."],
                   rewards=reward + [("xp", 250)]))
    CH.append(chapter(name, title, icon, G["bundles"], order, qs))

bundle("bundle_stable", 0, "Stable", "swem:timothy_bale",
       [("swem:timothy_bale", 16, 48), ("swem:alfalfa_bale", 16, 64), ("swem:oat_bushel", 16, 32), ("minecraft:carrot", 32, 24), ("minecraft:apple", 16, 24), ("minecraft:golden_carrot", 4, 48)],
       [("item", "swem:horse_armor_iron", 1), ("item", "swem:all_xp_potion", 2), ("item", "swem:quality_bale", 16), ("coins", 256)], "Everything a well-fed stable needs. Reward: iron horse armor and training potions.")
bundle("bundle_pantry", 1, "Pantry", "minecraft:bread",
       [("minecraft:bread", 16, 64), ("farmersdelight:beef_stew", 4, 64), ("bakery:croissant", 8, 64), ("farm_and_charm:flour", 16, 32), ("minecraft:egg", 16, 16), ("minecraft:milk_bucket", 1, 8)],
       [("item", "farmersdelight:stove", 1), ("item", "farmersdelight:diamond_knife", 1), ("item", "sophisticatedbackpacks:feeding_upgrade", 1), ("coins", 256)], "A full pantry for the winter. Reward: a stove, a diamond knife and a backpack that feeds you.")
bundle("bundle_workshop", 2, "Workshop", "create:cogwheel",
       [("create:andesite_alloy", 32, 48), ("create:cogwheel", 16, 32), ("create:shaft", 16, 24), ("minecraft:iron_ingot", 32, 64), ("minecraft:copper_ingot", 32, 48), ("create:zinc_ingot", 16, 48)],
       [("item", "create:blaze_burner", 1), ("item", "sophisticatedbackpacks:magnet_upgrade", 1), ("coins", 256)], "Spare parts for the machine shop. Reward: a Blaze Burner and a magnet upgrade for your backpack.")
bundle("bundle_fish", 3, "Fish Tank", "aquaculture:smallmouth_bass",
       [("aquaculture:smallmouth_bass", 4, 32), ("aquaculture:brown_trout", 4, 32), ("aquaculture:catfish", 2, 24), ("minecraft:salmon", 8, 24), ("minecraft:cod", 8, 16), ("minecraft:tropical_fish", 2, 24)],
       [("item", "aquaculture:neptunium_fishing_rod", 1), ("item", "aquaculture:tackle_box", 1), ("item", "aquaculture:double_hook", 1), ("coins", 256)], "Fish from every river and sea. Reward: the Neptunium rod, the best in the game.")
bundle("bundle_brewery", 4, "Brewery", "vinery:red_wine",
       [("vinery:red_wine", 2, 48), ("brewery:beer_wheat", 2, 32), ("herbalbrews:hibiscus", 8, 16), ("brewery:hops", 16, 24), ("vinery:red_grape", 32, 24), ("minecraft:honey_bottle", 4, 16)],
       [("item", "brewery:copper_brewingstation", 1), ("item", "brewery:brewfest_hat", 1), ("item", "vinery:oak_wine_rack_big", 2), ("coins", 384)], "The finest drinks in the valley. Reward: a copper brewing station and a brewfest hat.")
bundle("bundle_vault", 5, "Vault", "numismatics:crown",
       [("numismatics:crown", 1, 0), ("numismatics:cog", 4, 0), ("minecraft:emerald", 8, 32), ("minecraft:diamond", 4, 64), ("minecraft:gold_ingot", 16, 48), ("minecraft:amethyst_shard", 16, 16)],
       [("item", "numismatics:crown", 4), ("item", "minecraft:totem_of_undying", 1), ("item", "sophisticatedbackpacks:gold_backpack", 1), ("item", "plushie_buddies:plushie_allay", 1)], "An investment. Put in about 2 Crowns of value, get 4 Crowns back plus a gold backpack and a Totem.")

# ---------------- Guides (info only) ----------------
def guide(name, order, title, icon, pages):
    qs = []
    for i, (t, lines) in enumerate(pages):
        qs.append(dict(key=f"p{i}", title=t, pos=(i * 2, 0), deps=[f"p{i-1}"] if i else [], desc=lines, rewards=[("xp", 10)]))
    CH.append(chapter(name, title, icon, G["guides"], order, qs))

guide("guide_horses", 0, "Horses", "swem:halter_brown", [
    ("Finding a horse", ["SWEM horses spawn in grassy biomes.", "Lead one home with a halter."]),
    ("Care", ["Horses need hay, water and grooming.", "A hungry or thirsty horse won't train well."]),
    ("Levels", ["Horses gain XP as you ride.", "Higher levels unlock faster gaits and higher jumps."]),
    ("Tack", ["Saddle, bridle and blanket. Tre's Tack Shop adds many more colors."]),
])
guide("guide_create", 1, "Create Basics", "create:cogwheel", [
    ("Rotation", ["Create machines run on rotation, not electricity.", "Water wheels and windmills make rotation."]),
    ("Stress", ["Each machine uses stress. Goggles show how much you have."]),
    ("Ponder", ["Hold W over a Create item to watch a short tutorial."]),
])
guide("guide_airships", 2, "Airships", "aeronautics:white_envelope", [
    ("Lift", ["Hot air in envelopes or Levitite makes lift."]),
    ("Assembling", ["Build your ship, then use a Physics Assembler to make it move."]),
    ("Safety", ["Land before you log off. Leave room for horses to turn around."]),
])
guide("guide_economy", 3, "Economy", "numismatics:cog", [
    ("Coins", ["Spur 1, Bevel 8, Sprocket 16, Cog 64, Crown 512, Sun 4096."]),
    ("Shipping", ["Right-click a Shipping Bin with a stack to sell it.", "You're paid at sunrise.", "Each item has a daily limit, so sell a mix of goods."]),
    ("Best prices", ["Raw crops pay little. Cooked meals, wine, beer and whiskey pay a lot."]),
    ("Shops", ["Spend coins in the Building Shop and Feed Shop chapters, or open a Vendor."]),
])
guide("guide_seasons", 4, "Seasons", "sereneseasons:calendar" if "calendar" in INDEX.get("sereneseasons", {}) else "minecraft:clock", [
    ("Four seasons", ["Each season lasts a few weeks in game.", "Crops only grow in their seasons."]),
    ("Greenhouses", ["Glass roofs let you grow out of season."]),
])
guide("guide_travel", 5, "Travel", "waystones:waystone", [
    ("Waystones", ["Activate a waystone to teleport back to it later."]),
    ("Trains", ["Create trains carry you and your cargo on a schedule."]),
    ("Horses and airships", ["Ride for short trips, fly for long ones."]),
])

# ---------------- Collections ----------------
# Every entry pays a little when you first get it. Finishing a collection gives a themed item.
def collection(name, order, title, icon, items, reward, note):
    qs = []
    cols = 6
    for i, it in enumerate(items):
        nm = INDEX.get(it.split(':')[0], {}).get(it.split(':')[1], it.split(':')[1].replace('_', ' ').title())
        qs.append(dict(key=f"c{i}", title=nm, pos=((i % cols) * 1.25, (i // cols) * 1.25 + 2), tasks=[("item", it, 1)], icon=it,
                       rewards=[("coins", 8), ("xp", 20)]))
    qs.append(dict(key="done", title=f"{title} complete", sub="Collect them all", deps=[f"c{i}" for i in range(len(items))],
                   pos=((cols - 1) * 0.625, 0), size=2.0, shape="gear", icon=icon, tasks=[("check",)], desc=[note],
                   rewards=reward + [("xp", 500)]))
    CH.append(chapter(name, title, icon, G["collection"], order, qs))
    return f"{name}.done"

done = []
done.append(collection("col_crops", 0, "Crops", "minecraft:wheat", ["minecraft:wheat", "minecraft:carrot", "minecraft:potato", "minecraft:beetroot", "minecraft:pumpkin", "minecraft:melon",
    "farmersdelight:tomato", "farmersdelight:cabbage", "farmersdelight:onion", "farmersdelight:rice", "farm_and_charm:barley", "farm_and_charm:oat",
    "farm_and_charm:corn", "farm_and_charm:lettuce", "vinery:red_grape", "vinery:white_grape", "brewery:hops", "herbalbrews:green_tea_leaf"],
    [("item", "farmingforblockheads:green_fertilizer", 32), ("item", "farmingforblockheads:red_fertilizer", 32), ("item", "farmingforblockheads:yellow_fertilizer", 32), ("item", "farmersdelight:rich_soil", 32), ("coins", 512)],
    "Reward: a big stack of every fertilizer and rich soil for a top-tier farm."))
done.append(collection("col_fish", 1, "Fish", "aquaculture:smallmouth_bass", ["minecraft:cod", "minecraft:salmon", "minecraft:tropical_fish", "minecraft:pufferfish",
    "aquaculture:smallmouth_bass", "aquaculture:brown_trout", "aquaculture:catfish", "aquaculture:jellyfish"],
    [("item", "aquaculture:diamond_fishing_rod", 1), ("item", "aquaculture:diamond_hook", 1), ("item", "minecraft:heart_of_the_sea", 1), ("coins", 384)],
    "Reward: a diamond rod and hook, and a Heart of the Sea."))
done.append(collection("col_foods", 2, "Foods", "farmersdelight:beef_stew", ["minecraft:bread", "minecraft:cake", "minecraft:pumpkin_pie", "minecraft:cookie",
    "farmersdelight:beef_stew", "farmersdelight:fish_stew", "farmersdelight:fried_rice", "bakery:croissant", "bakery:strawberry_cake", "bakery:bread_with_jam",
    "farm_and_charm:barley_soup", "farm_and_charm:oatmeal_with_strawberries"],
    [("item", "sophisticatedbackpacks:advanced_feeding_upgrade", 1), ("item", "farmersdelight:skillet", 1), ("item", "minecraft:golden_apple", 4), ("coins", 512)],
    "Reward: an advanced feeding upgrade so your backpack keeps you fed with your best food."))
done.append(collection("col_drinks", 3, "Drinks", "vinery:red_wine", ["vinery:red_wine", "vinery:cherry_wine", "vinery:chenet_wine", "vinery:bolvar_wine",
    "brewery:beer_wheat", "brewery:beer_barley", "brewery:beer_hops", "brewery:whiskey_jojannik", "minecraft:honey_bottle"],
    [("item", "brewery:netherite_brewingstation", 1), ("item", "brewery:beer_mug", 4), ("coins", 768)],
    "Reward: the netherite brewing station, the best one there is."))
done.append(collection("col_plushies", 4, "Plushies", "plushie_buddies:plushie_cat", ["plushie_buddies:plushie_cat", "plushie_buddies:plushie_cow", "plushie_buddies:plushie_chicken",
    "plushie_buddies:plushie_donkey", "plushie_buddies:plushie_allay", "plushie_buddies:plushie_axolotl", "plushie_buddies:plushie_bee", "plushie_buddies:plushie_camel",
    "plushie_buddies:plushie_dolphin", "plushie_buddies:plushie_armadillo", "plushie_buddies:plushie_bat", "plushie_buddies:plushie_creeper"],
    [("item", "plushie_buddies:plushie_enderdragon", 1), ("item", "plushie_buddies:plushie_warden", 1), ("item", "plushie_buddies:plushie_horse", 1), ("coins", 512)],
    "Reward: three rare plushies - Ender Dragon, Warden and Horse."))
done.append(collection("col_tack", 5, "Tack", "swem:western_saddle_brown", ["swem:western_saddle_brown", "swem:western_bridle_brown", "swem:western_blanket_brown",
    "swem:english_saddle_brown", "swem:english_bridle_brown", "swem:english_blanket_brown", "swem:english_breast_collar_brown", "swem:english_girth_strap_brown",
    "swem:english_leg_wraps_brown", "swem:adventure_saddle", "swem:adventure_bridle", "swem:adventure_blanket"],
    [("item", "swem:horse_armor_diamond", 1), ("item", "swem:adventure_saddle_elven", 1), ("item", "swem:all_xp_potion", 4), ("coins", 512)],
    "Reward: diamond horse armor and the Elven adventure saddle."))
done.append(collection("col_minerals", 6, "Minerals", "minecraft:diamond", ["minecraft:coal", "minecraft:raw_iron", "minecraft:raw_copper", "minecraft:raw_gold",
    "minecraft:redstone", "minecraft:lapis_lazuli", "minecraft:diamond", "minecraft:emerald", "minecraft:amethyst_shard", "minecraft:quartz",
    "create:zinc_ingot", "mekanism:raw_osmium", "ae2:certus_quartz_crystal"],
    [("item", "sophisticatedbackpacks:diamond_backpack", 1), ("item", "sophisticatedbackpacks:advanced_magnet_upgrade", 1), ("item", "minecraft:diamond_pickaxe", 1), ("coins", 512)],
    "Reward: a diamond backpack with an advanced magnet upgrade."))
CH.append(chapter("col_perfection", "Perfection", "minecraft:nether_star", G["collection"], 7, [
    dict(key="perfect", title="Perfection", sub="Finish every collection", deps=done, pos=(0, 0), size=3.0, shape="gear", icon="minecraft:nether_star",
         tasks=[("check",)], desc=["You collected everything the valley has to offer.", "", "Reward: an Elytra, a Totem, the Wither plushie and 4 Suns."],
         rewards=[("item", "minecraft:elytra", 1), ("item", "minecraft:totem_of_undying", 1), ("item", "plushie_buddies:plushie_wither", 1), ("item", "numismatics:sun", 4), ("xp", 2000)]),
]))

# =====================================================================================
# WRITE
# =====================================================================================
for fn in sorted(os.listdir(SRC)) if os.path.isdir(SRC) else []:
    if fn.endswith(".json") and fn[:-5] not in SEEN:
        src = _load_src(fn[:-5])
        if src:
            CH.append(chapter(fn[:-5], src["title"], src["icon"], "", src.get("order", 99), []))

for c in CH:
    CUR[0] = c["name"]
    for q in c["quests"]:
        for d in q.get("_deps", []):
            if d not in quest_ids:
                prob(f"dependency on a quest that does not exist: {d}")
        q["_deps"] = [d for d in q.get("_deps", []) if d in quest_ids]

if problems:
    print("PROBLEMS:")
    for p in sorted(set(problems)):
        print("  ", p)
    sys.exit(1)

if "--check" in sys.argv:
    print(f"check OK: {len(CH)} chapters, {sum(len(c['quests']) for c in CH)} quests")
    sys.exit(0)

if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT, "chapters"))
os.makedirs(os.path.join(OUT, "lang"))

nquests = 0
for c in CH:
    quests = []
    for q in c["quests"]:
        deps = [quest_ids[d] for d in q.pop("_deps", [])]
        if deps:
            q["dependencies"] = deps
        quests.append(q)
    nquests += len(quests)
    data = {"id": c["id"], "filename": c["name"], "icon": {"id": c["icon"], "count": 1}, "order_index": c["order"],
            "default_hide_dependency_lines": False, "default_quest_shape": "", "quest_links": [], "quests": quests}
    if c["group"]:
        data["group"] = c["group"]
    open(os.path.join(OUT, "chapters", c["name"] + ".snbt"), "w").write(snbt(data) + "\n")

# Task ids for our own KubeJS checks (generated - do not edit by hand).
open(os.path.join(ROOT, "overrides", "kubejs", "server_scripts", "quest_check_ids.js"), "w").write(
    "// priority: 10\n// Generated by tools/gen_quests.py. Which FTB quest tasks each of our checks completes.\n"
    "const RR_CHECK_TASKS = " + json.dumps(dict(sorted(OURS.items())), indent=1) + "\n"
    "// Place-it-yourself tasks: check -> block id, #block tag, @entity or @#entity tag\n"
    "const RR_PLACE_RULES = " + json.dumps(dict(sorted(PLACE_RULES.items())), indent=1) + "\n")

groups = [{"id": G[k]} for k in ["shop", "main", "side", "bundles", "guides", "collection"]]
for k in G:
    lang[f"chapter_group.{G[k]}.title"] = GROUP_TITLES[k]
open(os.path.join(OUT, "chapter_groups.snbt"), "w").write(snbt({"chapter_groups": groups}) + "\n")
lang["file.0000000000000001.title"] = "Ranch & Rails"
open(os.path.join(OUT, "data.snbt"), "w").write(snbt({
    "version": 13, "default_reward_team": False, "default_consume_items": False, "default_autoclaim_rewards": "disabled",
    "default_quest_shape": "circle", "default_quest_disable_jei": False, "detection_delay": 20, "drop_loot_crates": False,
    "icon": {"id": "swem:western_saddle_brown", "count": 1}, "disable_gui": False, "grid_scale": 0.5,
    "pause_game": False, "progression_mode": "linear", "lock_message": "", "drop_book_on_death": False}) + "\n")
# FTB Quests reads & as a colour code; a literal "& " must be written as "\\& "
def _esc(v):
    if isinstance(v, list):
        return [_esc(x) for x in v]
    return re.sub(r"(?<!\\)& ", r"\\& ", v)
lang = {k: _esc(v) for k, v in lang.items()}
open(os.path.join(OUT, "lang", "en_us.snbt"), "w").write(snbt(lang) + "\n")
print(f"wrote {len(CH)} chapters, {nquests} quests, {len(lang)} lang entries")
