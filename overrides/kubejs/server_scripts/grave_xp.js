// Ranch & Rails: get 80% of your experience back from your grave.
// The GraveStone mod (henkelmax) keeps items but not experience; vanilla only drops 7 x level
// (max 100 points) as orbs. Owner request 2026-12-02: 80% back (players lose 20%).
// - On death: 80% of the player's total experience points is saved in their persistent data with the
//   death spot, and their level is zeroed first so the vanilla orbs drop nothing (no double XP).
// - Breaking a gravestone within 16 blocks (sideways, same dimension) of one of your saved death spots
//   gives that experience back. Only the player who died gets it.
// - A death with no grave (e.g. empty inventory) keeps its saved XP until the next grave you break near it.

const RR_GRAVE_XP_SHARE = 0.8
const RR_GRAVE_XP_RANGE = 16

// Total experience points for a level plus progress (vanilla formulas).
function rrXpPoints(player) {
  let l = player.experienceLevel
  let base = l <= 16 ? l * l + 6 * l : (l <= 31 ? 2.5 * l * l - 40.5 * l + 360 : 4.5 * l * l - 162.5 * l + 2220)
  return Math.floor(base + player.experienceProgress * player.getXpNeededForNextLevel())
}

function rrGraveList(player) {
  let raw = player.persistentData.getString('rr_grave_xp')
  if (!raw) return []
  try { return JSON.parse(raw) } catch (e) { return [] }
}

EntityEvents.death(event => {
  let p = event.entity
  if (!p.isPlayer()) return
  if (p.server.persistentData.getCompound('rr_keepinv').contains(String(p.uuid))) return  // keep_inventory.js: these players keep all their XP
  try {
    let pts = Math.floor(rrXpPoints(p) * RR_GRAVE_XP_SHARE)
    if (pts <= 0) return
    let list = rrGraveList(p)
    list.push({ pts: pts, x: Math.floor(p.x), z: Math.floor(p.z), dim: String(p.level.dimension), t: Date.now() })
    p.persistentData.putString('rr_grave_xp', JSON.stringify(list))
    p.setExperienceLevels(0)
    p.setExperiencePoints(0)
    console.info(`[rr grave xp] ${p.username} died: saved ${pts} xp points at ${Math.floor(p.x)},${Math.floor(p.z)} ${p.level.dimension}`)
  } catch (e) { console.warn('[rr grave xp] death: ' + e) }
})

PlayerEvents.respawned(event => {
  let list = rrGraveList(event.player)
  if (list.length > 0) event.player.tell(Text.gray('Your experience (80%) is waiting at your grave. Break it to get it back.'))
})

BlockEvents.broken('gravestone:gravestone', event => {
  let p = event.player
  if (!p) return
  try {
    let list = rrGraveList(p)
    if (list.length === 0) return
    let bx = event.block.x, bz = event.block.z, dim = String(event.level.dimension)
    let best = -1, bestD = 1e9
    for (let i = 0; i < list.length; i++) {
      let g = list[i]
      if (g.dim !== dim) continue
      let d = Math.max(Math.abs(g.x - bx), Math.abs(g.z - bz))
      if (d <= RR_GRAVE_XP_RANGE && d < bestD) { best = i; bestD = d }
    }
    if (best < 0) return
    let g = list.splice(best, 1)[0]
    p.persistentData.putString('rr_grave_xp', JSON.stringify(list))
    p.giveExperiencePoints(g.pts)
    p.tell(Text.green(`You got back ${g.pts} experience points from your grave.`))
    console.info(`[rr grave xp] ${p.username} broke their grave: gave back ${g.pts} xp points`)
  } catch (e) { console.warn('[rr grave xp] break: ' + e) }
})
