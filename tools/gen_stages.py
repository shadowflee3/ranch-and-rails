#!/usr/bin/env python3
"""Generate ProgressiveStages stage files for the main path. Each stage is granted by the gate quest
of the chapter before it (FTB Quests stage reward), so no triggers are defined here."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "overrides", "config", "progressivestages", "stages")

import json, re
_IX = json.load(open(os.path.join(ROOT, "pack", "item-index.json")))
_REG = set(json.load(open(os.path.join(ROOT, "pack", "registered-items.json")))["items"])


def raw_ores(ns):
    # exact ids only: ProgressiveStages' always_unlocked does not accept tags
    return [f'"{ns}:{k}"' for k in sorted(_IX[ns]) if f"{ns}:{k}" in _REG and re.search(r'(^|_)ore($|_)|^raw_|_raw_|^block_raw|^fluorite_gem$|^salt$', k)]


KEEP_RAW = []

LOCKS_ON = False

STAGES = [
    dict(key="mechanical", name="Mechanical Age", icon="create:cogwheel", color="#c9a26b", deps=[], order=10,
         desc="Water wheels, millstones and your first Create machines.",
         locked=['"mod:create"', '"mod:create_central_kitchen"', '"mod:create_dragons_plus"'],
         keep=[], toast="Homestead complete!"),
    dict(key="brass", name="Brass and Rail", icon="create:brass_ingot", color="#e0b84c", deps=["mechanical"], order=20,
         desc="Brass, trains and turning Create motion into power.",
         locked=['"create:brass_ingot"', '"create:brass_sheet"', '"create:brass_casing"', '"create:brass_block"',
                 '"create:electron_tube"', '"create:precision_mechanism"', '"create:track"', '"create:track_station"',
                 '"create:controls"', '"create:schedule"', '"create:mechanical_crafter"', '"mod:createaddition"'],
         keep=[], toast="Mechanical Age complete!"),
    dict(key="steel", name="Steam and Steel", icon="immersiveengineering:ingot_steel", color="#8a8f96", deps=["brass"], order=30,
         desc="Coke ovens, steel and Immersive Engineering multiblocks.",
         locked=['"mod:immersiveengineering"'], keep=raw_ores("immersiveengineering"), toast="Brass and Rail complete!"),
    dict(key="flight", name="Flight", icon="aeronautics:propeller_bearing", color="#7fb3d5", deps=["steel"], order=40,
         desc="Balloons, propellers and airships that can carry your horses.",
         locked=['"mod:aeronautics"', '"mod:simulated"', '"mod:offroad"'], keep=[], toast="Steam and Steel complete!"),
    dict(key="electric", name="Electric Age", icon="mekanism:metallurgic_infuser", color="#6fcf97", deps=["flight"], order=50,
         desc="Mekanism ore processing and power, and AE2 digital storage.",
         locked=['"mod:mekanism"', '"mod:mekanismgenerators"', '"mod:ae2"'],
         keep=raw_ores("mekanism") + ['"ae2:certus_quartz_crystal"', '"ae2:charged_certus_quartz_crystal"', '"ae2:certus_quartz_dust"',
                          '"ae2:sky_stone_block"'], toast="Flight complete!"),
    dict(key="endgame", name="Endgame", icon="mekanismgenerators:fusion_reactor_controller", color="#bb6bd9", deps=["electric"], order=60,
         desc="Fusion power, the SPS and the MekaSuit.",
         locked=['"mekanismgenerators:fusion_reactor_controller"', '"mekanismgenerators:fusion_reactor_frame"',
                 '"mekanismgenerators:fusion_reactor_port"', '"mekanismgenerators:fusion_reactor_logic_adapter"',
                 '"mekanism:sps_casing"', '"mekanism:sps_port"', '"mekanism:antiprotonic_nucleosynthesizer"',
                 '"name:mekasuit"', '"mekanism:meka_tool"', '"name:quantum"'], keep=[], toast="Electric Age complete!"),
]

for s in STAGES:
    d = os.path.join(OUT, s["key"])
    os.makedirs(d, exist_ok=True)
    # 2026-12-22: with gating off, a stage must not need the one before it. Chapters can be finished in any
    # order, and ProgressiveStages would refuse a stage whose dependency is missing (no toast, no stage).
    deps = ", ".join(f'"rr:{x}"' for x in s["deps"]) if LOCKS_ON else ""
    locked = ",\n    ".join(s["locked"])
    keep = ",\n    ".join(s["keep"])
    toml = f'''[schema]
version = 4

[stage]
id = "rr:{s["key"]}"
display_name = "{s["name"]}"
description = "{s["desc"]}"
icon = "{s["icon"]}"
dependencies = [{deps}]
dependency_mode = "all"
category = "Main Path"
color = "{s["color"]}"
hidden = false
scope = "team"
tags = ["ranch_and_rails", "main_path"]

[display]
frame = "goal"
reveal = "always"
sort_order = {s["order"]}

'''
    open(os.path.join(d, "stage.toml"), "w").write(toml)
    rules = f'''[items]
locked = [
    {locked}
]
always_unlocked = [
    {keep}
]

[recipes]
locked_outputs = [
    {locked}
]

'''
    # 2026-11-29: owner turned gating off - all items available from the start.
    # Stages stay (quest stage rewards reference them) but lock nothing. Set LOCKS_ON = True to restore.
    if LOCKS_ON:
        open(os.path.join(d, "rules.toml"), "w").write(rules)
    elif os.path.exists(os.path.join(d, "rules.toml")):
        os.remove(os.path.join(d, "rules.toml"))
    progression = f'''[unlock]
toast = "{s["toast"]}"
sound = "minecraft:ui.toast.challenge_complete"
'''
    open(os.path.join(d, "progression.toml"), "w").write(progression)
    print("wrote", d)
