// Ranch & Rails server features: welcome + starter kit, /rules, tips, AFK, daily reward, /top,
// staff chat (/sc) and a horse race tool (/race). Settings are the RR_ constants at the top.
// Rhino note: use let (not const) inside functions; top-level names are shared with other scripts.

const RR_RULES = [
  '1. Be kind. No bullying, no hate.',
  '2. No griefing or stealing. Ask before you touch other people\'s builds.',
  '3. Claim your land (map, M) so your base is protected.',
  '4. No cheats, x-ray or exploits.',
  '5. Keep big redstone and farms tidy so the server stays smooth.',
  '6. Have fun and help new players.'
]
const RR_TIPS = [
  'Press K to see every key on a picture of your keyboard.',
  'Sell crops, meals and drinks in a Shipping Bin. You get paid at sunrise.',
  '/sethome then /home to get back to your base. /spawn takes you to spawn.',
  '/tpa <name> asks to teleport to a friend.',
  'Claim your land on the map (M) so nobody can break your stuff.',
  'Log in every day for a coin reward. 7 days in a row gives a bonus.',
  '/top shows who has earned the most from the Shipping Bin.',
  'Your quest book shows what to do next. Every quest needs real work now!'
]
const RR_TIP_EVERY = 20 * 60 * 20   // ticks between tips (20 minutes)
const RR_AFK_AFTER = 5 * 60 * 20    // ticks idle before someone is AFK (5 minutes)
const RR_STARTER = [['minecraft:bread', 16], ['minecraft:torch', 16], ['minecraft:white_bed', 1]]
// Guide books given on first join (owner request 2026-12-09). Not listed: alexsmobs:animal_dictionary (Alex's Mobs gives it
// itself, amc.json giveBookOnStartup), numismatics:banking_guide (a crafting tool, not a book), mekanism:dictionary (a tool).
const RR_STARTER_BOOKS = [['ftbquests:book', 1], ['bookofdragons:book_of_dragons', 1], ['immersiveengineering:manual', 1], ['ae2:guide', 1]]
const RR_DAILY = [['numismatics:sprocket', 1]]          // every day (16 Spurs)
const RR_DAILY_STREAK = [['numismatics:cog', 1]]        // extra on every 7th day in a row (64 Spurs)
const RR_RACE_PRIZES = [[['numismatics:cog', 1]], [['numismatics:sprocket', 2]], [['numismatics:sprocket', 1]]]

function rrGive(player, list) {
  for (let [id, n] of list) player.give(Item.of(id, n))
}

function rrTodayPacific() {
  let ZDT = Java.loadClass('java.time.ZonedDateTime'), Zone = Java.loadClass('java.time.ZoneId')
  return ZDT.now(Zone.of('America/Los_Angeles')).toLocalDate()
}

// ---------- join: welcome, starter kit, daily reward ----------
PlayerEvents.loggedIn(event => {
  let p = event.player
  let first = !p.persistentData.getBoolean('rr_joined')
  if (first) {
    p.persistentData.putBoolean('rr_joined', true)
    rrGive(p, RR_STARTER)
    rrGive(p, RR_STARTER_BOOKS)
    p.server.tell(Text.gold(`Welcome to Ranch & Rails, ${p.username}!`))
    p.tell(Text.green('Here is a starter kit: bread, torches, a bed, your Quest Book and guide books (Book of Dragons, Engineer\'s Manual, AE2 Guide).'))
  } else {
    p.tell(Text.gold(`Welcome back, ${p.username}!`))
  }
  p.tell(Text.gray('Type /rules for the server rules. Press K to see your keys.'))

  // Daily reward (Pacific days)
  try {
    let today = rrTodayPacific()
    let last = p.persistentData.getString('rr_daily_last')
    if (last !== String(today)) {
      let streak = (last === String(today.minusDays(1))) ? p.persistentData.getInt('rr_daily_streak') + 1 : 1
      p.persistentData.putString('rr_daily_last', String(today))
      p.persistentData.putInt('rr_daily_streak', streak)
      rrGive(p, RR_DAILY)
      if (streak % 7 === 0) {
        rrGive(p, RR_DAILY_STREAK)
        p.tell(Text.gold(`Daily reward: a Sprocket, plus a Cog for ${streak} days in a row!`))
      } else {
        p.tell(Text.green(`Daily reward: a Sprocket. Login streak: ${streak} day${streak === 1 ? '' : 's'} (a bonus every 7).`))
      }
    }
  } catch (e) { console.warn('[rr server] daily: ' + e) }
})

// ---------- tips, AFK ----------
let rrTipIndex = 0
let rrAfk = {}   // uuid -> { pos: 'x,y,z,yaw,pitch', idle: ticks, afk: bool, manual: bool }

function rrSetAfk(p, on, manual) {
  let s = rrAfk[String(p.uuid)] || { pos: '', idle: 0, afk: false, manual: false }
  if (s.afk === on) return
  s.afk = on; s.manual = on && manual; s.idle = 0
  rrAfk[String(p.uuid)] = s
  p.server.tell(Text.gray(on ? `${p.username} is now AFK.` : `${p.username} is back.`))
}

ServerEvents.tick(event => {
  let s = event.server
  if (s.tickCount % RR_TIP_EVERY === 0 && s.players.size() > 0) {
    s.tell(Text.aqua('Tip: ').append(Text.white(RR_TIPS[rrTipIndex % RR_TIPS.length])))
    rrTipIndex++
  }
  if (s.tickCount % 20 !== 0) return
  s.players.forEach(p => {
    let key = String(p.uuid)
    let st = rrAfk[key] || { pos: '', idle: 0, afk: false, manual: false }
    let pos = `${Math.round(p.x * 2)},${Math.round(p.y * 2)},${Math.round(p.z * 2)},${Math.round(p.yaw)},${Math.round(p.pitch)}`
    if (pos === st.pos) {
      st.idle += 20
      if (!st.afk && st.idle >= RR_AFK_AFTER) { rrAfk[key] = st; rrSetAfk(p, true, false); return }
    } else {
      st.idle = 0
      if (st.afk && st.pos !== '') { st.pos = pos; rrAfk[key] = st; rrSetAfk(p, false, false); return }
    }
    st.pos = pos
    rrAfk[key] = st
  })
  rrRaceTick(s)
})

PlayerEvents.loggedOut(event => { delete rrAfk[String(event.player.uuid)] })

// ---------- money leaderboard (Shipping Bin earnings) ----------
function rrBoardAdd(player, amount) {
  let data = player.server.persistentData
  let board = {}
  try { board = JSON.parse(data.getString('rr_board') || '{}') } catch (e) { board = {} }
  board[player.username] = player.persistentData.getInt('rr_earned_total')
  data.putString('rr_board', JSON.stringify(board))
}

// ---------- horse race ----------
// /race start  - set the start line where you stand     /race finish - set the finish line
// /race go     - countdown; everyone within 30 blocks of the start races; first 3 across the finish win coins
// /race stop   - end the race early
let rrRace = null  // { startTick, racers: [uuid], done: [[name, seconds]] }

function rrRacePos(server, key) {
  let raw = server.persistentData.getString(key)
  return raw ? JSON.parse(raw) : null
}

function rrRaceTick(server) {
  if (!rrRace || server.tickCount < rrRace.startTick) return
  let fin = rrRacePos(server, 'rr_race_finish')
  server.players.forEach(p => {
    let id = String(p.uuid)
    if (rrRace.racers.indexOf(id) < 0 || rrRace.done.some(d => d[2] === id)) return
    let dx = p.x - fin.x, dz = p.z - fin.z
    if (Math.sqrt(dx * dx + dz * dz) <= 4 && Math.abs(p.y - fin.y) <= 6) {
      let secs = ((server.tickCount - rrRace.startTick) / 20).toFixed(1)
      rrRace.done.push([p.username, secs, id])
      let place = rrRace.done.length
      server.tell(Text.gold(`#${place}: ${p.username} in ${secs} s!`))
      if (place <= RR_RACE_PRIZES.length) rrGive(p, RR_RACE_PRIZES[place - 1])
      if (rrRace.done.length >= rrRace.racers.length) { server.tell(Text.gold('Race over! Well ridden, everyone.')); rrRace = null }
    }
  })
}

ServerEvents.commandRegistry(event => {
  let { commands: Commands, arguments: Arguments } = event

  event.register(Commands.literal('rules').executes(ctx => {
    let src = ctx.source
    src.sendSystemMessage(Text.gold('Ranch & Rails rules'))
    for (let r of RR_RULES) src.sendSystemMessage(Text.white(r))
    return 1
  }))

  event.register(Commands.literal('afk').executes(ctx => {
    let p = ctx.source.getPlayerOrException()
    let st = rrAfk[String(p.uuid)]
    rrSetAfk(p, !(st && st.afk), true)
    return 1
  }))

  event.register(Commands.literal('top').executes(ctx => {
    let src = ctx.source
    let board = {}
    try { board = JSON.parse(src.server.persistentData.getString('rr_board') || '{}') } catch (e) { board = {} }
    let rows = Object.keys(board).map(n => [n, board[n]]).sort((a, b) => b[1] - a[1]).slice(0, 10)
    src.sendSystemMessage(Text.gold('Most earned from the Shipping Bin'))
    if (rows.length === 0) src.sendSystemMessage(Text.gray('Nobody yet. Sell something!'))
    rows.forEach((r, i) => src.sendSystemMessage(Text.white(`${i + 1}. ${r[0]} - ${r[1]} Spurs`)))
    return 1
  }))

  event.register(Commands.literal('sc')
    .requires(src => src.hasPermission(2))
    .then(Commands.argument('message', Arguments.GREEDY_STRING.create(event)).executes(ctx => {
      let msg = Arguments.GREEDY_STRING.getResult(ctx, 'message')
      let from = ctx.source.getTextName()
      ctx.source.server.players.forEach(p => {
        if (p.hasPermissions(2)) p.tell(Text.lightPurple(`[Staff] ${from}: `).append(Text.white(msg)))
      })
      console.info(`[Staff] ${from}: ${msg}`)
      return 1
    })))

  let setLine = (key, label) => ctx => {
    let p = ctx.source.getPlayerOrException()
    p.server.persistentData.putString(key, JSON.stringify({ x: p.x, y: p.y, z: p.z }))
    p.tell(Text.green(`${label} set here.`))
    return 1
  }
  event.register(Commands.literal('race')
    .requires(src => src.hasPermission(2))
    .then(Commands.literal('start').executes(setLine('rr_race_start', 'Start line')))
    .then(Commands.literal('finish').executes(setLine('rr_race_finish', 'Finish line')))
    .then(Commands.literal('stop').executes(ctx => { rrRace = null; ctx.source.server.tell(Text.gray('The race was stopped.')); return 1 }))
    .then(Commands.literal('go').executes(ctx => {
      let server = ctx.source.server
      let start = rrRacePos(server, 'rr_race_start'), fin = rrRacePos(server, 'rr_race_finish')
      if (!start || !fin) { ctx.source.sendFailure(Text.red('Set /race start and /race finish first.')); return 0 }
      let racers = []
      server.players.forEach(p => {
        let dx = p.x - start.x, dz = p.z - start.z
        if (Math.sqrt(dx * dx + dz * dz) <= 30) racers.push(String(p.uuid))
      })
      if (racers.length === 0) { ctx.source.sendFailure(Text.red('Nobody is within 30 blocks of the start line.')); return 0 }
      rrRace = { startTick: server.tickCount + 60, racers: racers, done: [] }
      server.tell(Text.gold(`Race! ${racers.length} rider${racers.length === 1 ? '' : 's'}. 3...`))
      server.scheduleInTicks(20, () => server.tell(Text.gold('2...')))
      server.scheduleInTicks(40, () => server.tell(Text.gold('1...')))
      server.scheduleInTicks(60, () => server.tell(Text.green('GO!')))
      return 1
    })))
})
