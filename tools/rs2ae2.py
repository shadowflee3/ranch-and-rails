#!/usr/bin/env python3
"""rs2ae2.py - build the Refined Storage -> AE2 conversion for Ranch & Rails.

Usage: rs2ae2.py <rs_blocks.json> <refinedstorage_storages.dat> <rs_patterns.json> <rs_patterns_out.json> <out_dir>

Inputs (all read-only):
  rs_blocks.json        from rs_extract.py: every RS block entity (+ RS bridges) with position, state, NBT
  storages.dat          world/data/refinedstorage_storages.dat (the disk contents)
  rs_patterns*.json     RS crafting grids, and the matching recipe ids found in-game by /rsmap
Outputs in out_dir:
  convert.mcfunction    one setblock per position, AE2 blocks with their contents already inside
  report.json           what went where, and anything that could not be carried over
Run the function with the RS mod already removed (RS blocks are then air)."""
import sys, os, json, math, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv_saved = sys.argv; sys.argv = ['x', 'x', 'x']
exec(open(os.path.join(HERE, 'rsfix.py')).read().split("if __name__")[0])   # typed NBT: load/get/snbt/plain
sys.argv = sys.argv_saved

CABLE = 'ae2:fluix_covered_cable'
TYPES_PER_CELL = 45          # AE2 cells hold 63 types; leave room to grow
EXTRA_ITEM_CELLS = 10        # empty cells added so the drives have free space
EXTRA_FLUID_CELLS = 1
BOOSTERS = 64

def q(s): return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'

def gstack(kind, rid, amount, comp_snbt=None):
    t = 'ae2:i' if kind == 'item' else 'ae2:f'
    c = (',components:' + comp_snbt) if comp_snbt else ''
    return '{"#t":%s,id:%s%s,"#":%dL}' % (q(t), q(rid), c, amount)

def main(blocks_p, dat_p, pats_p, pout_p, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    blocks = json.load(open(blocks_p))
    report = collections.OrderedDict(dropped_items=[], dropped_patterns=[], placed=collections.Counter(), notes=[])

    # ---------- stored items and fluids ----------
    raw, t, name, root = load(dat_p)
    _, data = get(root, b'data')
    items, fluids = [], []
    for skey, stt, st in data:
        _, res = get(st, b'resources')
        for e in res[1]:
            amt = get(e, b'amount')[1]
            _, r_ = get(e, b'resource')
            _, it = get(r_, b'item') or (None, None)
            flt = get(r_, b'fluid')
            ct, comp = get(r_, b'components') or (None, None)
            cs = snbt(ct, comp) if comp else None
            if it:
                rid = it.decode()
                if rid.startswith('refinedstorage:'):
                    report['dropped_items'].append({'item': rid, 'amount': amt}); continue
                items.append((rid, amt, cs))
            elif flt and flt[1]:
                fluids.append((flt[1].decode(), amt, cs))
    # merge duplicates (same id + components) across disks
    def merge(lst):
        m = collections.OrderedDict()
        for rid, amt, cs in lst: m[(rid, cs)] = m.get((rid, cs), 0) + amt
        return [(k[0], v, k[1]) for k, v in m.items()]
    items, fluids = merge(items), merge(fluids)
    items.sort(key=lambda x: x[0]); fluids.sort(key=lambda x: x[0])

    cells = []
    for i in range(0, len(items), TYPES_PER_CELL):
        chunk = items[i:i + TYPES_PER_CELL]
        inv = ','.join(gstack('item', r, a, c) for r, a, c in chunk)
        cells.append('{id:"ae2:item_storage_cell_64k",count:1,components:{"ae2:storage_cell_inv":[%s]}}' % inv)
    for i in range(0, len(fluids), TYPES_PER_CELL):
        chunk = fluids[i:i + TYPES_PER_CELL]
        inv = ','.join(gstack('fluid', r, a, c) for r, a, c in chunk)
        cells.append('{id:"ae2:fluid_storage_cell_64k",count:1,components:{"ae2:storage_cell_inv":[%s]}}' % inv)
    cells += ['{id:"ae2:item_storage_cell_64k",count:1}'] * EXTRA_ITEM_CELLS
    cells += ['{id:"ae2:fluid_storage_cell_64k",count:1}'] * EXTRA_FLUID_CELLS
    report['stored'] = {'item_types': len(items), 'items': sum(a for _, a, _ in items),
                        'fluid_types': len(fluids), 'fluid_mb': sum(a for _, a, _ in fluids), 'cells': len(cells)}

    # ---------- patterns ----------
    pats = json.load(open(pats_p)); pats = pats['pats'] if isinstance(pats, dict) else pats
    pout = json.load(open(pout_p)); pout = pout['out'] if isinstance(pout, dict) else pout
    pattern_items = []
    seen = set()
    # match each RS pattern to its recipe by the 3x3 grid (not by list position), so a recipe map made on the
    # test copy still fits if patterns were added or moved on the live server since.
    def grid_of(p):
        g = [None] * 9
        for r in range(p['h']):
            for c in range(p['w']):
                it = p['items'][r * p['w'] + c]
                g[(r + p.get('top', 0)) * 3 + (c + p.get('left', 0))] = it['id'] if it else None
        return tuple(g)
    by_grid = {tuple(po['grid']): po for po in pout}
    matched = []
    for p in pats:
        po = by_grid.get(grid_of(p))
        if po is None:
            report['dropped_patterns'].append('no recipe found for ' + str(grid_of(p))); continue
        matched.append((p, po))
    for p, po in matched:
        if not po.get('recipe') or po['recipe'].startswith('refinedstorage:') or po['result'].startswith('refinedstorage:') \
           or any(g and g.startswith('refinedstorage:') for g in po['grid']):
            report['dropped_patterns'].append(po.get('recipe') or str(po['grid'])); continue
        if po['recipe'] in seen:
            report['notes'].append('duplicate pattern skipped: ' + po['recipe']); continue
        seen.add(po['recipe'])
        ins = ','.join(('{id:%s,count:1}' % q(g)) if g else '{}' for g in po['grid'])
        sub = '1b' if p.get('fuzzy') else '0b'
        pattern_items.append('{id:"ae2:crafting_pattern",count:1,components:{"ae2:encoded_crafting_pattern":'
                             '{inputs:[%s],result:{id:%s,count:%d},recipeId:%s,canSubstitute:%s,canSubstituteFluids:0b}}}'
                             % (ins, q(po['result']), po['count'], q(po['recipe']), sub))
    report['patterns'] = len(pattern_items)

    # ---------- layout ----------
    by_id = collections.defaultdict(list)
    for e in blocks: by_id[e['id']].append(e)
    cmds = []
    def setb(pos, state, nbt=''):
        x, y, z = pos
        # air first: /setblock clears a block entity's inventory and then refuses to place an identical
        # block, which would leave it empty on a second run. Air first makes the function safe to re-run.
        cmds.append('setblock %d %d %d air replace' % (x, y, z))
        cmds.append('setblock %d %d %d %s%s replace' % (x, y, z, state, nbt))
        report['placed'][state.split('[')[0].split('{')[0]] += 1

    def cable_bus(side_parts):
        parts = ','.join('%s:%s' % (side, part) for side, part in side_parts)
        return 'ae2:cable_bus', '{cable:{id:%s}%s}' % (q(CABLE), (',' + parts) if parts else '')

    # cables
    for e in by_id['refinedstorage:cable']:
        s, n = cable_bus([]); setb(e['pos'], s, n)

    # controllers: AE2 allows only one controller cluster, so keep the 2 touching ones, the lone one becomes an energy acceptor
    ctrls = sorted(by_id['refinedstorage:controller'], key=lambda e: e['pos'][1])
    ctrl_pos = {tuple(e['pos']) for e in ctrls}
    for e in ctrls:
        x, y, z = e['pos']
        touching = (x, y + 1, z) in ctrl_pos or (x, y - 1, z) in ctrl_pos
        setb(e['pos'], 'ae2:controller' if touching else 'ae2:energy_acceptor')

    # grids -> terminals on a cable bus, facing the same way
    for rid, part in [('refinedstorage:grid', 'ae2:terminal'), ('refinedstorage:crafting_grid', 'ae2:crafting_terminal'),
                      ('refinedstorage:pattern_grid', 'ae2:pattern_encoding_terminal')]:
        for e in by_id[rid]:
            d = e['state']['props'].get('direction', 'south')
            s, n = cable_bus([(d, '{id:%s}' % q(part))]); setb(e['pos'], s, n)

    # drives with the cells
    drives = sorted(by_id['refinedstorage:disk_drive'], key=lambda e: (e['pos'][2], e['pos'][1]))
    if len(cells) > 10 * len(drives):
        sys.exit('not enough drive slots for %d cells' % len(cells))
    # AE2 drives (and the wireless access point) do not connect through their front face, so the front must
    # point at open space, never at another network block.
    def open_front(e):
        nb = e.get('neighbours') or {}
        want = (e['state'] or {}).get('props', {}).get('direction')
        def free(d):
            n = nb.get(d)
            # anything that is not part of the network (air, stone, ...) is fine in front
            return n is not None and not n.startswith('refinedstorage:') and not n.startswith('?') and \
                not n.startswith('advancedperipherals:rs_bridge')
        if want in ('north', 'south', 'east', 'west', 'up', 'down') and free(want): return want
        for d in ('west', 'east', 'north', 'south', 'up', 'down'):
            if free(d): return d
        report['notes'].append('no open side for %s at %s' % (e['id'], e['pos']))
        return want or 'north'
    for i, e in enumerate(drives):
        mine = cells[i * 10:(i + 1) * 10]
        inv = ','.join('item%d:%s' % (k, c) for k, c in enumerate(mine))
        setb(e['pos'], 'ae2:drive[facing=%s]' % open_front(e), '{inv:{%s}}' % inv if inv else '')

    # exporters / importers / constructors -> buses on a cable bus
    def cfg(rf):
        out = []
        for k in sorted(rf, key=lambda s: int(s[1:])):
            r = rf[k]['resource']
            if str(r.get('item', '')).startswith('refinedstorage:'):
                report['notes'].append('filter item dropped (RS removed): ' + r['item']); continue
            if r.get('type') == 'refinedstorage:fluid': out.append(gstack('fluid', r['fluid'], 1))
            else: out.append(gstack('item', r['item'], 1))
        return out
    for rid, part in [('refinedstorage:exporter', 'ae2:export_bus'), ('refinedstorage:importer', 'ae2:import_bus'),
                      ('refinedstorage:constructor', 'ae2:formation_plane')]:
        for e in by_id[rid]:
            d = e['state']['props']['direction']; n = e['nbt']
            c = cfg(n.get('rf') or {})
            extra = ''
            if c:
                extra += ',config:[%s]' % ','.join(c)
                cards = 0 if len(c) <= 1 else min(2, math.ceil((len(c) - 1) / 4))
                if part == 'ae2:formation_plane': cards = 0 if len(c) <= 18 else 0
                if cards and part != 'ae2:formation_plane':
                    extra += ',upgrades:[%s]' % ','.join('{Slot:%d,id:"ae2:capacity_card",count:1}' % i for i in range(cards))
            s, nb = cable_bus([(d, '{id:%s%s}' % (q(part), extra))]); setb(e['pos'], s, nb)

    # wireless transmitter -> wireless access point with boosters
    for e in by_id['refinedstorage:wireless_transmitter']:
        setb(e['pos'], 'ae2:wireless_access_point[facing=%s]' % open_front(e), '{inv:{item0:{id:"ae2:wireless_booster",count:%d}}}' % BOOSTERS)

    # autocrafters: the main wall becomes a checkerboard of ExtendedAE pattern providers and molecular assemblers;
    # the side column becomes crafting CPUs.
    acs = by_id['refinedstorage:autocrafter']
    zs = collections.Counter(e['pos'][2] for e in acs)
    wall_z = zs.most_common(1)[0][0]
    wall = sorted([e for e in acs if e['pos'][2] == wall_z], key=lambda e: (e['pos'][1], e['pos'][0]))
    side = sorted([e for e in acs if e['pos'][2] != wall_z], key=lambda e: e['pos'][1])
    providers = [e for e in wall if (e['pos'][0] + e['pos'][1]) % 2 == 0]
    assemblers = [e for e in wall if (e['pos'][0] + e['pos'][1]) % 2 == 1]
    per = math.ceil(len(pattern_items) / max(1, len(providers)))
    if per > 36: sys.exit('too many patterns per provider: %d' % per)
    for i, e in enumerate(providers):
        mine = pattern_items[i * per:(i + 1) * per]
        inv = ','.join('{Slot:%d,%s' % (k, c[1:]) for k, c in enumerate(mine))
        setb(e['pos'], 'extendedae:ex_pattern_provider', '{patterns:[%s]}' % inv if inv else '')
    for e in assemblers:
        setb(e['pos'], 'ae2:molecular_assembler')
    # side column: group touching blocks into CPUs (storage at the bottom, accelerators above)
    col = [tuple(e['pos']) for e in side]
    groups, cur = [], []
    for p in col:
        if cur and p[1] != cur[-1][1] + 1: groups.append(cur); cur = []
        cur.append(p)
    if cur: groups.append(cur)
    for g in groups:
        for k, p in enumerate(g):
            setb(p, 'ae2:64k_crafting_storage' if k == 0 else 'ae2:crafting_accelerator')
    report['crafting_cpus'] = len(groups)
    report['pattern_providers'] = len(providers); report['molecular_assemblers'] = len(assemblers)
    report['patterns_per_provider'] = per

    # RS bridges -> ME bridges (turtle code already accepts both)
    for e in by_id['advancedperipherals:rs_bridge']:
        o = e['state']['props'].get('orientation')
        setb(e['pos'], 'advancedperipherals:me_bridge' + ('[orientation=%s]' % o if o else ''))

    # forceload the area while placing
    xs = [e['pos'][0] for e in blocks]; zs_ = [e['pos'][2] for e in blocks]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs_), max(zs_)
    head = ['# Ranch & Rails RS -> AE2 conversion (generated by rs2ae2.py)',
            'forceload add %d %d %d %d' % (x0, z0, x1, z1)]
    tail = ['forceload remove %d %d %d %d' % (x0, z0, x1, z1),
            'say Refined Storage has been switched to AE2.']
    open(os.path.join(out_dir, 'convert.mcfunction'), 'w').write('\n'.join(head + cmds + tail) + '\n')
    report['placed'] = dict(report['placed']); report['commands'] = len(cmds)
    report['area'] = [x0, z0, x1, z1]
    json.dump(report, open(os.path.join(out_dir, 'report.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in report.items() if k not in ('dropped_items', 'dropped_patterns', 'notes')}, indent=1))
    print('dropped RS items:', len(report['dropped_items']), 'dropped patterns:', len(report['dropped_patterns']), 'notes:', len(report['notes']))

if __name__ == '__main__':
    main(*sys.argv[1:6])
