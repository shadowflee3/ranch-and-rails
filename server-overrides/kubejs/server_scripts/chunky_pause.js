// Ranch & Rails: run Chunky (world pre-generation) only when nobody is online.
// - Someone joins       -> "chunky pause" right away
// - Nobody online       -> "chunky continue" (checked every 10 s, so it also resumes after a restart)
// - Every 2.5 minutes the wanted state is sent again, so a task started or paused by hand
//   (or while someone was on) still follows the rule.
// "continue" picks up paused tasks and tasks saved by an earlier run; with no task it does nothing.
// Server-only file (server-overrides/), because Chunky is a server-only mod.

let rrChunkyState = null   // last command we sent: 'pause' | 'continue' | null (just booted)

function rrChunky(server, what) {
  try {
    server.runCommandSilent('chunky ' + what)
    if (rrChunkyState !== what) console.info('[rr chunky] ' + what + ' (players online: ' + server.players.size() + ')')
    rrChunkyState = what
  } catch (e) {
    console.warn('[rr chunky] ' + what + ' failed: ' + e)
  }
}

PlayerEvents.loggedIn(event => rrChunky(event.server, 'pause'))

ServerEvents.tick(event => {
  let server = event.server
  let t = server.tickCount
  if (t % 200 !== 0) return
  let want = server.players.size() === 0 ? 'continue' : 'pause'
  if (want !== rrChunkyState || t % 3000 === 0) rrChunky(server, want)
})
