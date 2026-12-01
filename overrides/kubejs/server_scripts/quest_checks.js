// Ranch & Rails quest checks.
// Some quests ask for things FTB Quests can't see on its own (a horse wearing a saddle, a foal
// growing up, selling in the Shipping Bin...). This script watches for them and completes the
// matching quest task with "ftbquests change_progress <player> complete <task id>".
// The task ids come from quest_check_ids.js, which tools/gen_quests.py writes.
// No quest in the book can be finished by clicking: every task is checked by the game or here.

const RR_FAR = 300          // blocks from world spawn that count as "far from home"
const RR_SCAN = 48          // how far around a player we look for their horses

// ---------- completing a check ----------
function rrDoneList(player) {
  let raw = player.persistentData.getString('rr_checks')
  if (!raw) return []
  try { return JSON.parse(raw) } catch (e) { return [] }
}

function rrCheck(player, check) {
  if (!player || typeof RR_CHECK_TASKS === 'undefined') return
  let tasks = RR_CHECK_TASKS[check]
  if (!tasks) return
  let done = rrDoneList(player)
  if (done.indexOf(check) >= 0) return
  for (let id of tasks) {
    player.server.runCommandSilent(`ftbquests change_progress ${player.username} complete ${id}`)
  }
  done.push(check)
  player.persistentData.putString('rr_checks', JSON.stringify(done))
  console.info(`[rr quests] ${player.username}: ${check}`)
}

function rrJson(player, key, fallback) {
  let raw = player.persistentData.getString(key)
  if (!raw) return fallback
  try { return JSON.parse(raw) } catch (e) { return fallback }
}

function rrFromSpawn(player) {
  let s = player.level.getSharedSpawnPos()
  let dx = player.x - s.x, dz = player.z - s.z
  return Math.sqrt(dx * dx + dz * dz)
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

function rrTack(horse) {
  let ids = []
  try {
    let box = horse.inventory
    for (let i = 0; i < box.getContainerSize(); i++) {
      let st = box.getItem(i)
      if (!st.isEmpty()) ids.push(String(st.id))
    }
  } catch (e) { }
  return ids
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
  let mare = false, stallion = false, bornHere = 0
  for (let h of mine) {
    let nbt = h.nbt
    let uuid = String(h.uuid)
    let baby = h.isBaby()
    let breeding = rrBehavior(nbt, 'swem:breeding')
    let female = breeding ? breeding.getBoolean('Female') : false

    // Tack
    let tack = rrTack(h)
    if (tack.some(i => i.indexOf('bridle') >= 0)) rrCheck(player, 'rr_tack_bridle')
    if (tack.some(i => i.indexOf('blanket') >= 0 && i.indexOf('pasture') < 0)) rrCheck(player, 'rr_tack_blanket')
    if (tack.some(i => /saddle(?!_bag|_rack)/.test(i))) rrCheck(player, 'rr_tack_saddle')
    if (tack.some(i => i.indexOf('girth_strap') >= 0)) rrCheck(player, 'rr_tack_girth')
    if (tack.some(i => i.indexOf('saddle_bag') >= 0)) rrCheck(player, 'rr_tack_saddlebag')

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
    if (hunger.getInt('TotalTimesFed') >= 3 && hunger.getInt('MissedMeals') === 0 && thirst.getInt('MissedDrinks') === 0) rrCheck(player, 'rr_care_routine')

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
    if (h.y >= 160 && !h.isPassenger() && h.distanceTo(player) < 32) rrCheck(player, 'rr_horse_flew')
  }
  if (mare && stallion) rrCheck(player, 'rr_mare_stallion')
  if (mine.length >= 6 && bornHere >= 2) rrCheck(player, 'rr_herd')
  if (foalsChanged) player.persistentData.putString('rr_foals', JSON.stringify(foals))
}

// ---------- the player out and about ----------
function rrScanPlayer(player) {
  let far = rrFromSpawn(player)
  let vehicle = player.getVehicle()
  let onHorse = rrIsSwemHorse(vehicle)
  if (onHorse && far >= 500) rrCheck(player, 'rr_far_ride')
  if (onHorse && far >= RR_FAR) {
    player.server.players.forEach(other => {
      if (String(other.uuid) !== String(player.uuid) && rrIsSwemHorse(other.getVehicle()) &&
          other.level === player.level && other.distanceTo(player) <= 16) {
        rrCheck(player, 'rr_ride_together'); rrCheck(other, 'rr_ride_together')
      }
    })
  }

  // Team (FTB Teams party)
  try {
    let FTBTeamsAPI = Java.loadClass('dev.ftb.mods.ftbteams.api.FTBTeamsAPI')
    let team = FTBTeamsAPI.api().getManager().getTeamForPlayer(player)
    if (team.isPresent() && team.get().isPartyTeam()) rrCheck(player, 'rr_in_party')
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
  if (id.indexOf('comforts:sleeping_bag') === 0 && rrFromSpawn(player) >= RR_FAR) rrCheck(player, 'rr_camp_trail')
}

ServerEvents.tick(event => {
  let t = event.server.tickCount
  if (t % 20 === 7) event.server.players.forEach(p => { try { rrScanSleep(p) } catch (e) { console.warn('[rr quests] sleep: ' + e) } })
  if (t % 100 !== 13) return
  event.server.players.forEach(p => {
    try { rrScanHorses(p) } catch (e) { console.warn('[rr quests] horses: ' + e) }
    try { rrScanPlayer(p) } catch (e) { console.warn('[rr quests] player: ' + e) }
  })
})

// ---------- right-clicking your horse with something ----------
const RR_GOLDEN = ['minecraft:golden_carrot', 'swem:glistening_melon', 'minecraft:golden_apple', 'minecraft:enchanted_golden_apple']
ItemEvents.entityInteracted(event => {
  let player = event.player, horse = event.target
  if (!player || !rrIsSwemHorse(horse) || !rrOwns(player, horse)) return
  let id = String(event.item.id)
  if (RR_GOLDEN.indexOf(id) >= 0) rrCheck(player, 'rr_golden_treat')
  if (id === 'minecraft:lapis_lazuli') rrCheck(player, 'rr_coat_lapis')
  if (id.indexOf('rose_feed') >= 0 && id.indexOf('opened') >= 0) {
    let fed = rrJson(player, 'rr_rose_fed', [])
    let uuid = String(horse.uuid)
    if (fed.indexOf(uuid) < 0) { fed.push(uuid); player.persistentData.putString('rr_rose_fed', JSON.stringify(fed)) }
    if (fed.length >= 2) rrCheck(player, 'rr_rose_feed')
  }
})

// ---------- a meal far from home ----------
ItemEvents.foodEaten(event => {
  let player = event.player
  if (!player || rrFromSpawn(player) < RR_FAR) return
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
