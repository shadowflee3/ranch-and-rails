// Ranch & Rails shipping bin.
// Right-click the bin with a stack to sell it. Value is added to your pending total and paid out
// in Numismatics coins at the next sunrise (or on your next login if you were offline).
// Each item has a daily cap so big Create farms can't flood the economy.

const RR_COINS = [ // [item, value in spurs], biggest first
  ['numismatics:sun', 4096], ['numismatics:crown', 512], ['numismatics:cog', 64],
  ['numismatics:sprocket', 16], ['numismatics:bevel', 8], ['numismatics:spur', 1]
]

// Fixed prices in spurs for things that aren't food or need a special price.
const RR_FIXED = {
  'minecraft:egg': 0.5, 'minecraft:white_wool': 0.5, 'minecraft:honey_bottle': 2, 'minecraft:honeycomb': 1.5,
  'minecraft:leather': 1, 'minecraft:feather': 0.25, 'minecraft:milk_bucket': 2,
  'minecraft:pumpkin': 0.75, 'minecraft:melon': 1, 'minecraft:sugar_cane': 0.15, 'minecraft:cactus': 0.15,
  'minecraft:amethyst_shard': 1, 'minecraft:emerald': 4, 'minecraft:diamond': 16
}

// Drinks and artisan goods from these mods are worth more than their food value alone.
const RR_ARTISAN = { 'vinery': 2.0, 'brewery': 1.75, 'herbalbrews': 1.5, 'bakery': 1.25, 'farmersdelight': 1.2, 'farm_and_charm': 1.1 }

// Drinks don't carry normal food values, so they get fixed prices by name.
const RR_PATTERNS = [
  [/^vinery:.*(_wine|mead|cider|eiswein|creepers_crush)$/, 12], [/^brewery:whiskey_/, 20], [/^brewery:beer_/, 8],
  [/^herbalbrews:(?!dried_).*(tea|coffee)$/, 5],
  [/^minecraft:.*_wool$/, 0.5]
]

const RR_CAP_CROPS = 512   // per item per day for raw crops
const RR_CAP_OTHER = 128   // per item per day for everything else

function rrPrice(stack) {
  const id = stack.id
  if (RR_FIXED[id] !== undefined) return RR_FIXED[id]
  for (const [re, p] of RR_PATTERNS) { if (re.test(id)) return p }
  if (stack.hasTag('c:crops') || stack.hasTag('c:seeds')) return 0.25
  let food = null
  try { food = stack.getFoodProperties(null) } catch (e) { food = null }
  if (!food) return 0
  const nutrition = food.nutrition()
  const saturation = food.saturation()
  let price = nutrition * 0.3 + saturation * 0.3
  const ns = id.split(':')[0]
  if (RR_ARTISAN[ns]) price *= RR_ARTISAN[ns]
  if (stack.hasTag('c:foods/raw_fish')) price = Math.max(price, 1.5)
  return Math.max(0.25, Math.round(price * 4) / 4)
}

function rrCap(stack) {
  return (stack.hasTag('c:crops') || stack.hasTag('c:seeds')) ? RR_CAP_CROPS : RR_CAP_OTHER
}

function rrDay(server) {
  return Math.floor(Number(server.overworld().getDayTime()) / 24000)
}

function rrLoad(player) {
  const raw = player.persistentData.getString('rr_ship')
  let data = { pending: 0, day: -1, sold: {} }
  if (raw && raw.length > 0) { try { data = JSON.parse(raw) } catch (e) { } }
  return data
}

function rrSave(player, data) {
  player.persistentData.putString('rr_ship', JSON.stringify(data))
}

function rrPay(player, today) {
  const data = rrLoad(player)
  if (data.day === today) return
  let spurs = Math.floor(data.pending)
  const leftover = data.pending - spurs
  if (spurs > 0) {
    const paid = spurs
    for (const [coin, value] of RR_COINS) {
      const n = Math.floor(spurs / value)
      if (n > 0) { player.give(Item.of(coin, n)); spurs -= n * value }
    }
    player.tell(Text.of(`Shipping paid out: ${paid} spurs. Good work, rancher!`).green())
    if (paid >= 500) rrCheck(player, 'rr_paid_500')
    let earned = player.persistentData.getInt('rr_earned_total') + paid
    player.persistentData.putInt('rr_earned_total', earned)
    if (earned >= 64) rrCheck(player, 'rr_earned_64')
    if (earned >= 512) rrCheck(player, 'rr_earned_512')
    if (earned >= 4096) rrCheck(player, 'rr_earned_4096')
    try { rrBoardAdd(player, paid) } catch (e) { }   // /top leaderboard (server_features.js)
  }
  data.pending = leftover
  data.day = today
  data.sold = {}
  data.made = 0
  rrSave(player, data)
}

BlockEvents.rightClicked('kubejs:shipping_bin', event => {
  const player = event.player
  if (!player || String(event.hand) !== 'MAIN_HAND') return
  const stack = player.mainHandItem
  const data = rrLoad(player)
  const today = rrDay(event.server)
  if (data.day !== today) { rrPay(player, today); Object.assign(data, rrLoad(player)) }
  if (stack.empty) {
    player.tell(Text.of(`Waiting to ship: ${Math.floor(data.pending)} spurs. Paid at sunrise.`).gold())
    event.cancel()
    return
  }
  const price = rrPrice(stack)
  if (price <= 0) {
    player.tell(Text.of(`The buyer doesn't want ${stack.hoverName.string}.`).red())
    event.cancel()
    return
  }
  const sold = data.sold[stack.id] || 0
  const room = rrCap(stack) - sold
  if (room <= 0) {
    player.tell(Text.of(`The market is full of ${stack.hoverName.string} today. Try again tomorrow.`).yellow())
    event.cancel()
    return
  }
  const count = Math.min(stack.count, room)
  const value = count * price
  data.sold[stack.id] = sold + count
  data.pending += value
  rrSave(player, data)
  const soldId = stack.id
  // Quest checks (quest_checks.js)
  rrCheck(player, 'rr_sold_any')
  if (Object.keys(data.sold).length >= 3) rrCheck(player, 'rr_sold_3_kinds_day')
  if (rrIsMadeFood(stack)) {
    rrCheck(player, 'rr_sold_cooked')
    data.made = (data.made || 0) + count
    if (data.made >= 16) rrCheck(player, 'rr_sold_16_day')
    let total = player.persistentData.getInt('rr_made_total') + count
    player.persistentData.putInt('rr_made_total', total)
    if (total >= 16) rrCheck(player, 'rr_sold_16_cooked')
    rrSave(player, data)
  }
  stack.shrink(count)
  if (soldId === 'minecraft:milk_bucket') player.give(Item.of('minecraft:bucket', count))
  player.tell(Text.of(`Shipped ${count} for ${value} spurs (paid at sunrise).`).green())
  event.cancel()
})

// Pay everyone online when a new day starts. Checked once every 10 seconds.
ServerEvents.tick(event => {
  const server = event.server
  if (server.tickCount % 200 !== 0) return
  const today = rrDay(server)
  if (server.persistentData.getInt('rr_ship_day') === today && server.persistentData.contains('rr_ship_day')) return
  server.persistentData.putInt('rr_ship_day', today)
  server.players.forEach(p => rrPay(p, today))
})

PlayerEvents.loggedIn(event => rrPay(event.player, rrDay(event.server)))

// Admin helper: /rrship price <item>  prints the sell price (used to test prices from the console).
const $StringArgumentType = Java.loadClass('com.mojang.brigadier.arguments.StringArgumentType')
ServerEvents.commandRegistry(event => {
  const Commands = event.commands
  event.register(Commands.literal('rrship')
    .requires(src => src.hasPermission(2))
    .then(Commands.literal('price')
      .then(Commands.argument('item', $StringArgumentType.greedyString())
        .executes(ctx => {
          const id = $StringArgumentType.getString(ctx, 'item')
          const stack = Item.of(id)
          const msg = `rrship price ${id} = ${rrPrice(stack)} spurs, cap ${rrCap(stack)}/day`
          ctx.source.sendSystemMessage(Text.of(msg))
          console.info(msg)
          return 1
        }))))
})
