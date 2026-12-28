// Ranch & Rails: keep inventory on death for chosen players only (owner request 2026-12-28).
// Admin command (operators, level 2):  /keepinv add <player>   /keepinv remove <player>   /keepinv list
// The list is stored by UUID in the server's KubeJS persistent data, so it survives restarts and name changes.
// How it works: when a listed player dies, the vanilla keepInventory game rule is switched on for that one death
// only, while the game decides what to drop, and switched straight back off. So vanilla drops nothing, GraveStone
// makes no grave and no XP orbs drop. Vanilla copies kept items to the respawned player only while the rule is on,
// so on respawn this script does that copy itself (inventory, armor, offhand, XP), exactly as vanilla would.
// grave_xp.js skips listed players, so they keep all their XP (as with vanilla keepInventory).
// Everyone else is unchanged: normal grave, 80% XP at the grave, /deathback.
const RRKI_GameRules = Java.loadClass('net.minecraft.world.level.GameRules')
const RRKI_Prio = Java.loadClass('net.neoforged.bus.api.EventPriority')
const RRKI_Death = Java.loadClass('net.neoforged.neoforge.event.entity.living.LivingDeathEvent')
const RRKI_Drops = Java.loadClass('net.neoforged.neoforge.event.entity.living.LivingDropsEvent')
const RRKI_Clone = Java.loadClass('net.neoforged.neoforge.event.entity.player.PlayerEvent$Clone')
let rrKiFlipped = false   // true only between a listed player's death and the end of its drops

function rrKiList(server) { return server.persistentData.getCompound('rr_keepinv') }
function rrKiHas(player) { return rrKiList(player.server).contains(String(player.uuid)) }
function rrKiRule(server) { return server.gameRules.getRule(RRKI_GameRules.RULE_KEEPINVENTORY) }
function rrKiReset(server, why) {
  if (!rrKiFlipped) return
  rrKiRule(server).set(false, server); rrKiFlipped = false
  server.persistentData.remove('rr_keepinv_flipped')
  if (why) console.info('[rr keepinv] rule switched back off (' + why + ')')
}

NativeEvents.onEvent(RRKI_Prio.HIGHEST, RRKI_Death, e => {
  let p = e.entity
  if (!p.isPlayer() || e.isCanceled()) return
  let server = p.server
  try {
    if (!rrKiHas(p)) { rrKiReset(server, 'another player died first'); return }
    if (rrKiRule(server).get()) return   // rule already on for everyone: nothing to do
    rrKiRule(server).set(true, server); rrKiFlipped = true
    server.persistentData.putBoolean('rr_keepinv_flipped', true)
    p.persistentData.putBoolean('rr_keepinv_kept', true)
    server.scheduleInTicks(1, () => rrKiReset(server, 'next tick'))
    console.info(`[rr keepinv] ${p.username} died: keeping inventory and ${p.experienceLevel} levels`)
  } catch (err) { console.warn('[rr keepinv] death: ' + err); rrKiReset(server, 'error') }
})

NativeEvents.onEvent(RRKI_Prio.LOWEST, RRKI_Drops, e => {
  if (e.entity.isPlayer()) rrKiReset(e.entity.server, null)
})

NativeEvents.onEvent(RRKI_Prio.NORMAL, RRKI_Clone, e => {
  if (!e.isWasDeath()) return
  let o = e.original, p = e.entity
  try {
    if (!o.persistentData.getBoolean('rr_keepinv_kept')) return
    p.inventory.replaceWith(o.inventory)
    p.experienceLevel = o.experienceLevel
    p.totalExperience = o.totalExperience
    p.experienceProgress = o.experienceProgress
    p.setScore(o.getScore())
    o.inventory.clearContent()   // so nothing else (e.g. GraveStone's obituary hand-over) copies a stack twice
    p.persistentData.remove('rr_keepinv_kept')
    o.persistentData.remove('rr_keepinv_kept')
    console.info(`[rr keepinv] ${p.username} respawned with their items and ${p.experienceLevel} levels`)
  } catch (err) { console.warn('[rr keepinv] respawn: ' + err) }
})

PlayerEvents.respawned(event => {
  if (rrKiHas(event.player)) event.player.tell(Text.gray('You kept your items and experience.'))
})

// Safety: if the server ever stopped in the middle of such a death, switch the rule back off at start.
ServerEvents.loaded(event => {
  let server = event.server
  if (server.persistentData.getBoolean('rr_keepinv_flipped')) {
    rrKiRule(server).set(false, server); server.persistentData.remove('rr_keepinv_flipped')
    console.warn('[rr keepinv] keepInventory was left on by an interrupted death; switched it off')
  }
})

ServerEvents.commandRegistry(event => {
  let { commands: Commands, arguments: Arguments } = event
  let say = (ctx, msg) => { ctx.source.sendSuccess(Text.of(msg), false); return 1 }
  event.register(Commands.literal('keepinv').requires(s => s.hasPermission(2))
    .then(Commands.literal('list').executes(ctx => {
      let l = rrKiList(ctx.source.server), names = []
      l.getAllKeys().forEach(k => names.push(l.getString(k)))
      return say(ctx, names.length ? 'Keep inventory is on for: ' + names.join(', ') : 'Keep inventory is on for nobody.')
    }))
    .then(Commands.literal('add').then(Commands.argument('player', Arguments.GAME_PROFILE.create(event)).executes(ctx => {
      let server = ctx.source.server, l = rrKiList(server), out = []
      Arguments.GAME_PROFILE.getResult(ctx, 'player').forEach(gp => { l.putString(String(gp.id), String(gp.name)); out.push(String(gp.name)); console.info('[rr keepinv] add ' + gp.name + ' ' + gp.id) })
      server.persistentData.put('rr_keepinv', l)
      console.info('[rr keepinv] added ' + out.join(', '))
      return say(ctx, 'Keep inventory is now on for ' + out.join(', ') + '.')
    })))
    .then(Commands.literal('remove').then(Commands.argument('player', Arguments.GAME_PROFILE.create(event)).executes(ctx => {
      let server = ctx.source.server, l = rrKiList(server), out = []
      Arguments.GAME_PROFILE.getResult(ctx, 'player').forEach(gp => { l.remove(String(gp.id)); out.push(String(gp.name)); console.info('[rr keepinv] remove ' + gp.name + ' ' + gp.id) })
      server.persistentData.put('rr_keepinv', l)
      console.info('[rr keepinv] removed ' + out.join(', '))
      return say(ctx, 'Keep inventory is now off for ' + out.join(', ') + '.')
    }))))
})
