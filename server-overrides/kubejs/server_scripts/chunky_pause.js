// Ranch & Rails: run Chunky (world pre-generation) only overnight AND only when nobody is online.
// - Runs only between RR_CHUNKY_FROM and RR_CHUNKY_TO (Pacific time) with 0 players online.
// - Someone joins       -> "chunky pause" right away
// - Otherwise checked every 10 s; the wanted state is re-sent every 2.5 minutes.
// Why the time window: the world sits on spinning disks. Chunky makes land faster than they can save it,
// and a player who joins right after a pause waits behind that save backlog (3.5 min freeze, 2026-12-02).
// Keeping Chunky to the night gives the disks hours to catch up before anyone plays.
// "continue" picks up paused tasks and tasks saved by an earlier run; with no task it does nothing.
// Server-only file (server-overrides/), because Chunky is a server-only mod.

const RR_CHUNKY_FROM = 1   // 01:00 Pacific
const RR_CHUNKY_TO = 9     // until 09:00 Pacific

let rrChunkyState = null   // last command we sent: 'pause' | 'continue' | null (just booted)

function rrChunkyHour() {
  let ZDT = Java.loadClass('java.time.ZonedDateTime')
  let ZID = Java.loadClass('java.time.ZoneId')
  return ZDT.now(ZID.of('America/Los_Angeles')).getHour()
}

function rrChunky(server, what, why) {
  try {
    server.runCommandSilent('chunky ' + what)
    if (rrChunkyState !== what) console.info('[rr chunky] ' + what + ' (' + why + ')')
    rrChunkyState = what
  } catch (e) {
    console.warn('[rr chunky] ' + what + ' failed: ' + e)
  }
}

PlayerEvents.loggedIn(event => rrChunky(event.server, 'pause', 'player joined'))

ServerEvents.tick(event => {
  let server = event.server
  let t = server.tickCount
  if (t % 200 !== 0) return
  let online = server.players.size()
  let hour = rrChunkyHour()
  let night = hour >= RR_CHUNKY_FROM && hour < RR_CHUNKY_TO
  let want = (online === 0 && night) ? 'continue' : 'pause'
  let why = 'players online: ' + online + ', Pacific hour: ' + hour
  if (want !== rrChunkyState || t % 3000 === 0) rrChunky(server, want, why)
})
