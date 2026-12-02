// Ranch & Rails quest checks.
// Some quests ask for things FTB Quests can't see on its own (a horse wearing a saddle, a foal
// growing up, selling in the Shipping Bin...). This script watches for them and completes the
// matching quest task with "ftbquests change_progress <player> complete <task id>".
// The task ids come from quest_check_ids.js, which tools/gen_quests.py writes.
// No quest in the book can be finished by clicking: every task is checked by the game or here.

const RR_FAR = 300          // blocks from home (bed or respawn point) that count as "far from home"
const RR_SCAN = 48          // how far around a player we look for their horses

// ---------- completing a check ----------
// rrCheck records that the player did the thing (a "fact"). A task is only completed once its quest
// is unlocked (all the quests before it are done), so nothing finishes out of order. Facts are kept,
// and rrTryFacts runs every 5 seconds, so a task completes as soon as its quest unlocks later.
function rrFacts(player) {
  let facts = []
  for (let key of ['rr_facts', 'rr_checks']) {  // rr_checks: the list 1.3.0 used, merged in
    let raw = player.persistentData.getString(key)
    if (!raw) continue
    try { for (let c of JSON.parse(raw)) if (facts.indexOf(c) < 0) facts.push(c) } catch (e) { }
  }
  return facts
}

// Task lookup by id text. (Quest ids are 64-bit; passing them through JavaScript numbers loses digits.)
let rrTaskCache = { file: null, map: {} }
function rrTask(file, id) {
  if (rrTaskCache.file !== file || !rrTaskCache.map[id]) {
    rrTaskCache = { file: file, map: {} }
    file.getAllTasks().forEach(t => { rrTaskCache.map[String(t.getCodeString())] = t })
  }
  return rrTaskCache.map[id] || null
}

function rrTryTasks(player, check) {
  let tasks = RR_CHECK_TASKS[check]
  if (!tasks) return
  let SQF = Java.loadClass('dev.ftb.mods.ftbquests.quest.ServerQuestFile')
  let file = SQF.INSTANCE
  let data = file.getTeamData(player)
  if (!data.isPresent()) return
  data = data.get()
  for (let id of tasks) {
    let task = rrTask(file, id)
    if (task == null || data.isCompleted(task)) continue
    if (!data.canStartTasks(task.getQuest())) continue
    player.server.runCommandSilent(`ftbquests change_progress ${player.username} complete ${id}`)
  }
}

function rrCheck(player, check) {
  if (!player || typeof RR_CHECK_TASKS === 'undefined' || !RR_CHECK_TASKS[check]) return
  let facts = rrFacts(player)
  if (facts.indexOf(check) < 0) {
    facts.push(check)
    player.persistentData.putString('rr_facts', JSON.stringify(facts))
    console.info(`[rr quests] ${player.username}: ${check}`)
  }
  try { rrTryTasks(player, check) } catch (e) { console.warn('[rr quests] complete: ' + e) }
}

// Stuck-task fixer. FTB Quests only completes a task when its progress number changes. If the progress
// filled up while the quest was still locked (an earlier quest not done), it never changes again, so the
// task stays "full but not done" forever (seen 2026-12-02: One kilometer at 100000/100000, Warp Stone, Rope,
// Find a village, Feed Room). Every 20 s, for each online player: any task that is full, not done, and whose
// quest is now unlocked gets completed. Locked quests are left alone, so the order still holds.
function rrUnstickTasks(player) {
  let SQF = Java.loadClass('dev.ftb.mods.ftbquests.quest.ServerQuestFile')
  let file = SQF.INSTANCE
  let data = file.getTeamData(player)
  if (!data.isPresent()) return
  data = data.get()
  file.getAllTasks().forEach(task => {
    if (data.isCompleted(task)) return
    let max = Number(task.getMaxProgress())
    if (!(max > 0) || Number(data.getProgress(task)) < max) return
    if (!data.canStartTasks(task.getQuest())) return
    let id = String(task.getCodeString())
    console.info(`[rr quests] ${player.username}: unstuck task ${id} (${task.getQuest().getTitle().getString()})`)
    // "complete" alone is a no-op here: the progress is already at max, so nothing changes.
    // Reset to 0 first so the complete is a real change and FTB marks the task done.
    player.server.runCommandSilent(`ftbquests change_progress ${player.username} reset ${id}`)
    player.server.runCommandSilent(`ftbquests change_progress ${player.username} complete ${id}`)
  })
}

function rrTryFacts(player) {
  for (let check of rrFacts(player)) {
    try { rrTryTasks(player, check) } catch (e) { console.warn('[rr quests] complete: ' + e) }
  }
}

function rrJson(player, key, fallback) {
  let raw = player.persistentData.getString(key)
  if (!raw) return fallback
  try { return JSON.parse(raw) } catch (e) { return fallback }
}

// Distance from home: the player's bed or respawn point, or world spawn if they have none.
function rrFromHome(player) {
  let s = null
  try { s = player.getRespawnPosition() } catch (e) { s = null }
  if (s == null) s = player.level.getSharedSpawnPos()
  let dx = player.x - s.x, dz = player.z - s.z
  return Math.sqrt(dx * dx + dz * dz)
}

function rrAboveGround(e) {
  let HM = Java.loadClass('net.minecraft.world.level.levelgen.Heightmap$Types')
  // Physics ships are not part of the world's height map, so this is the real ground under the horse.
  let ground = e.level.getHeight(HM.MOTION_BLOCKING_NO_LEAVES, Math.floor(e.x), Math.floor(e.z))
  return e.y - ground
}

// Plain distance between two entities (Entity.distanceTo is ambiguous to Rhino).
function rrDist(a, b) {
  let dx = a.x - b.x, dy = a.y - b.y, dz = a.z - b.z
  return Math.sqrt(dx * dx + dy * dy + dz * dz)
}

function rrIsSwemHorse(e) { return e && String(e.type) === 'swem:swem_horse' }

function rrOwns(player, horse) {
  try {
    let o = horse.getOwnerUUID()
    return o != null && String(o) === String(player.uuid)
  } catch (e) { return false }
}

// ---------- horse data ----------
function rrBehavior(nbt, id) {
  let list = nbt.getList('Behaviors', 10)
  for (let i = 0; i < list.size(); i++) {
    let b = list.getCompound(i)
    if (b.getString('Id') === id) return b
  }
  return null
}

// What tack a SWEM horse wears, using SWEM's own getters (the inventory field is not visible to scripts).
function rrTack(horse) {
  let worn = {}
  for (let part of ['Bridle', 'Blanket', 'Saddle', 'GirthStrap', 'SaddleBag']) {
    try { worn[part] = !horse['get' + part]().isEmpty() } catch (e) { worn[part] = false }
  }
  return worn
}

function rrScanHorses(player) {
  let AABB = Java.loadClass('net.minecraft.world.phys.AABB')
  let box = new AABB(player.x - RR_SCAN, player.y - 24, player.z - RR_SCAN, player.x + RR_SCAN, player.y + 64, player.z + RR_SCAN)
  let mine = []
  player.level.getEntities(player, box).forEach(e => { if (rrIsSwemHorse(e) && rrOwns(player, e)) mine.push(e) })
  if (mine.length === 0) return
  rrCheck(player, 'rr_horse_owned')

  let foals = rrJson(player, 'rr_foals', [])
  let foalsChanged = false
  let mare = false, stallion = false, bornHere = 0, careMissed = false, careFed = false
  for (let h of mine) {
    let nbt = h.nbt
    let uuid = String(h.uuid)
    let baby = h.isBaby()
    let breeding = rrBehavior(nbt, 'swem:breeding')
    let female = breeding ? breeding.getBoolean('Female') : false

    // Tack
    let tack = rrTack(h)
    if (tack.Bridle) rrCheck(player, 'rr_tack_bridle')
    if (tack.Blanket) rrCheck(player, 'rr_tack_blanket')
    if (tack.Saddle) rrCheck(player, 'rr_tack_saddle')
    if (tack.GirthStrap) rrCheck(player, 'rr_tack_girth')
    if (tack.SaddleBag) rrCheck(player, 'rr_tack_saddlebag')

    // Leading and tying up
    if (h.isLeashed()) {
      let holder = h.getLeashHolder()
      if (holder && String(holder.uuid) === String(player.uuid)) rrCheck(player, 'rr_horse_led')
      else if (holder && !holder.isPlayer()) rrCheck(player, 'rr_horse_tied')
    }

    // Levels (SWEM stores level 1 as 0)
    if (nbt.getInt('SpeedLevel') >= 1) rrCheck(player, 'rr_speed_2')
    if (nbt.getInt('SpeedLevel') >= 4) rrCheck(player, 'rr_speed_5')
    if (nbt.getInt('JumpLevel') >= 1) rrCheck(player, 'rr_jump_2')
    if (nbt.getInt('JumpLevel') >= 4) rrCheck(player, 'rr_jump_5')
    if (nbt.getInt('HealthLevel') >= 1) rrCheck(player, 'rr_health_2')
    if (nbt.getInt('AffinityLevel') >= 1) rrCheck(player, 'rr_affinity_1')

    // Daily care: fed a few times and nothing missed
    let needs = nbt.getCompound('Needs')
    let hunger = needs.getCompound('Hunger'), thirst = needs.getCompound('Thirst')
    if (hunger.getInt('MissedMeals') > 0 || thirst.getInt('MissedDrinks') > 0) careMissed = true
    if (hunger.getInt('TotalTimesFed') >= 1) careFed = true

    // Breeding
    if (!baby && female) mare = true
    if (!baby && !female && !(breeding && breeding.getBoolean('Infertile'))) stallion = true
    if (breeding && breeding.getBoolean('Pregnant')) rrCheck(player, 'rr_horse_pregnant')
    if (baby) {
      rrCheck(player, 'rr_foal_owned')
      if (foals.indexOf(uuid) < 0) { foals.push(uuid); foalsChanged = true }
    }
    if (foals.indexOf(uuid) >= 0) {
      bornHere++
      if (!baby) rrCheck(player, 'rr_foal_grown')
      if (breeding && breeding.getInt('TotalOffsprings') >= 1) rrCheck(player, 'rr_second_gen')
    }

    // A horse high in the sky, near its owner: it is on an airship
    if (!h.isPassenger() && rrDist(h, player) < 32 && rrAboveGround(h) >= 50) rrCheck(player, 'rr_horse_flew')
  }
  if (mare && stallion) rrCheck(player, 'rr_mare_stallion')
  // A week of good care: 7 in-game days in a row where your horses were fed and missed nothing.
  let day = Math.floor(Number(player.level.getDayTime()) / 24000)
  let care = rrJson(player, 'rr_care', { day: -1, streak: 0 })
  if (careMissed) care.streak = 0
  else if (careFed && day !== care.day) care.streak = (care.day === day - 1 ? care.streak : 0) + 1
  if (day !== care.day && !careMissed && careFed) care.day = day
  player.persistentData.putString('rr_care', JSON.stringify(care))
  if (care.streak >= 7) rrCheck(player, 'rr_care_routine')
  if (mine.length >= 6 && bornHere >= 2) rrCheck(player, 'rr_herd')
  if (foalsChanged) player.persistentData.putString('rr_foals', JSON.stringify(foals))
}

// ---------- the player out and about ----------
function rrScanPlayer(player) {
  let far = rrFromHome(player)
  let vehicle = player.getVehicle()
  let onHorse = rrIsSwemHorse(vehicle)
  if (onHorse && far >= 500) rrCheck(player, 'rr_far_ride')
  if (onHorse && far >= RR_FAR) {
    player.server.players.forEach(other => {
      if (String(other.uuid) !== String(player.uuid) && rrIsSwemHorse(other.getVehicle()) &&
          other.level === player.level && rrDist(other, player) <= 16) {
        rrCheck(player, 'rr_ride_together'); rrCheck(other, 'rr_ride_together')
        if (far >= 1000) { rrCheck(player, 'rr_ride_together_far'); rrCheck(other, 'rr_ride_together_far') }
      }
    })
  }

  // Team (FTB Teams party)
  try {
    let FTBTeamsAPI = Java.loadClass('dev.ftb.mods.ftbteams.api.FTBTeamsAPI')
    let team = FTBTeamsAPI.api().getManager().getTeamForPlayer(player)
    if (team.isPresent() && team.get().isPartyTeam()) rrCheck(player, 'rr_in_party')
  } catch (e) { }

  // Land claimed / force-loaded (FTB Chunks)
  try {
    let Teams = Java.loadClass('dev.ftb.mods.ftbteams.api.FTBTeamsAPI')
    let Chunks = Java.loadClass('dev.ftb.mods.ftbchunks.api.FTBChunksAPI')
    let team = Teams.api().getManager().getTeamForPlayer(player)
    if (team.isPresent()) {
      let data = Chunks.api().getManager().getOrCreateData(team.get())
      if (data.getClaimedChunks().size() > 0) rrCheck(player, 'rr_land_claimed')
      if (data.getForceLoadedChunks().size() > 0) rrCheck(player, 'rr_land_forceloaded')
    }
  } catch (e) { }

  // Seasons seen (Serene Seasons)
  try {
    let SeasonHelper = Java.loadClass('sereneseasons.api.season.SeasonHelper')
    let season = String(SeasonHelper.getSeasonState(player.level).getSeason())
    let seen = rrJson(player, 'rr_seasons', [])
    if (seen.indexOf(season) < 0) {
      seen.push(season)
      player.persistentData.putString('rr_seasons', JSON.stringify(seen))
    }
    if (seen.length >= 4) rrCheck(player, 'rr_all_seasons')
  } catch (e) { }
}

function rrScanSleep(player) {
  if (!player.isSleeping()) return
  let pos = player.getSleepingPos()
  if (!pos.isPresent()) return
  let id = String(player.level.getBlock(pos.get()).id)
  if (id.indexOf('comforts:sleeping_bag') === 0 && rrFromHome(player) >= RR_FAR) rrCheck(player, 'rr_camp_trail')
}

ServerEvents.tick(event => {
  let t = event.server.tickCount
  if (t % 20 === 7) event.server.players.forEach(p => { try { rrScanSleep(p) } catch (e) { console.warn('[rr quests] sleep: ' + e) } })
  if (t % 100 !== 13) return
  event.server.players.forEach(p => {
    try { rrScanHorses(p) } catch (e) { console.warn('[rr quests] horses: ' + e) }
    try { rrScanPlayer(p) } catch (e) { console.warn('[rr quests] player: ' + e) }
    try { rrTryFacts(p) } catch (e) { console.warn('[rr quests] facts: ' + e) }
  })
  if (t % 400 === 113) event.server.players.forEach(p => {
    try { rrUnstickTasks(p) } catch (e) { console.warn('[rr quests] unstick: ' + e) }
  })
})

// Show jumps: in this SWEM version you don't place jump blocks yourself. You throw an
// "XC Jump Spawn" item (bronze/silver/gold, straight or diagonal), and its egg builds the whole jump.
// So the thrown egg counts as building a show jump for the player who threw it (nearest within 8 blocks).
EntityEvents.spawned(event => {
  let e = event.entity
  if (String(e.type) !== 'swem:egg_jump') return
  let p = e.level.getNearestPlayer(e, 8)
  if (p) rrCheck(p, 'rr_place_jumps')
})

// ---------- right-clicking your horse with something ----------
const RR_GOLDEN = ['minecraft:golden_carrot', 'swem:glistening_melon', 'minecraft:golden_apple', 'minecraft:enchanted_golden_apple']
ItemEvents.entityInteracted(event => {
  let player = event.player, horse = event.target
  if (!player || !rrIsSwemHorse(horse) || !rrOwns(player, horse)) return
  let id = String(event.item.id)
  if (RR_GOLDEN.indexOf(id) >= 0) rrCheck(player, 'rr_golden_treat')
  if (id === 'minecraft:lapis_lazuli') rrCheck(player, 'rr_coat_lapis')
  if (id === 'swem:feed_rose_open') {
    let fed = rrJson(player, 'rr_rose_fed', [])
    let uuid = String(horse.uuid)
    if (fed.indexOf(uuid) < 0) { fed.push(uuid); player.persistentData.putString('rr_rose_fed', JSON.stringify(fed)) }
    if (fed.length >= 2) rrCheck(player, 'rr_rose_feed')
  }
})

// ---------- a meal far from home ----------
ItemEvents.foodEaten(event => {
  let player = event.player
  if (!player || rrFromHome(player) < RR_FAR) return
  if (rrIsMadeFood(event.item)) rrCheck(player, 'rr_picnic')
})

// Cooked or brewed: not a raw crop, seed, fruit, berry or raw meat/fish. Used here and by shipping_bin.js.
function rrIsMadeFood(stack) {
  let raw = ['c:crops', 'c:seeds', 'c:foods/raw_meat', 'c:foods/raw_fish', 'c:foods/fruit', 'c:foods/berry', 'c:foods/vegetable']
  if (raw.some(t => stack.hasTag(t))) return false
  let id = String(stack.id)
  if (/^vinery:.*(_wine|mead|cider|eiswein|creepers_crush)$/.test(id) || /^brewery:(beer_|whiskey_)/.test(id) || /^herbalbrews:(?!dried_).*(tea|coffee)$/.test(id)) return true
  let food = null
  try { food = stack.getFoodProperties(null) } catch (e) { food = null }
  return food != null
}


// ---------- blocks you placed yourself ----------
// "Look at it" tasks would also count blocks every village has (gates, lanterns, carpets...).
// These count only blocks the player places.
const RR_PLACED = [
  ['rr_placed_gate', b => b.hasTag('minecraft:fence_gates')],
  ['rr_placed_lamp', b => b.hasTag('ranchrails:lamps')],
  ['rr_placed_candle', b => b.hasTag('ranchrails:candles')],
  ['rr_placed_rug', b => b.hasTag('ranchrails:carpets')],
  ['rr_placed_bath', b => b.hasTag('ranchrails:baths')],
  ['rr_placed_torch', b => /^minecraft:(wall_)?torch$/.test(String(b.id)) || String(b.id).indexOf('lantern') >= 0],
  ['rr_placed_way_sign', b => String(b.id).indexOf('supplementaries:way_sign') === 0]
]
BlockEvents.placed(event => {
  let player = event.player
  if (!player || !player.isPlayer()) return
  let b = event.block
  for (let [check, test] of RR_PLACED) { try { if (test(b)) rrCheck(player, check) } catch (e) { } }
  // Place-it-yourself quest tasks (rules written by tools/gen_quests.py into quest_check_ids.js)
  if (typeof RR_PLACE_RULES !== 'undefined') {
    let id = String(b.id)
    for (let check in RR_PLACE_RULES) {
      let rule = RR_PLACE_RULES[check]
      if (rule.charAt(0) === '@') continue
      try { if (rule.charAt(0) === '#' ? b.hasTag(rule.substring(1)) : id === rule) rrCheck(player, check) } catch (e) { }
    }
  }
  if (String(b.id) === 'minecraft:glass' || b.hasTag('c:glass_blocks')) {
    let n = player.persistentData.getInt('rr_glass_placed') + 1
    player.persistentData.putInt('rr_glass_placed', n)
    if (n >= 32) rrCheck(player, 'rr_placed_glass_32')
  }
})

// A path made with a shovel (village paths don't count)
BlockEvents.rightClicked(event => {
  let player = event.player
  if (!player || String(event.block.id) !== 'minecraft:grass_block') return
  if (event.item.hasTag('minecraft:shovels') || String(event.item.id).indexOf('shovel') >= 0) rrCheck(player, 'rr_made_path')
})


// Hanging a painting or a fish mount: these are entities, not blocks. Credit the nearest player.
EntityEvents.spawned(event => {
  if (typeof RR_PLACE_RULES === 'undefined') return
  let e = event.entity
  let type = String(e.type)
  for (let check in RR_PLACE_RULES) {
    let rule = RR_PLACE_RULES[check]
    if (rule.charAt(0) !== '@') continue
    let match = false
    try { match = rule.charAt(1) === '#' ? (RR_ENTITY_TAGS[rule.substring(2)] || /^$/).test(type) : type === rule.substring(1) } catch (err) { match = false }
    if (!match) continue
    let p = e.level.getNearestPlayer(e, 8)
    if (p) rrCheck(p, check)
  }
})
