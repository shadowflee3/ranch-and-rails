// Ranch & Rails: /deathback - go back to where you last died, once per death. Everyone can use it.
// FTB Essentials' /back also covers /home, /tpa and other teleports, so it stays blocked for members
// (ranks.snbt "command.back": false); this command only ever goes to the last death spot.
// The spot comes from vanilla's own last-death record. Gives 15 s of fire resistance in case it was lava.
ServerEvents.commandRegistry(event => {
  let { commands: Commands } = event
  event.register(Commands.literal('deathback')
    .executes(ctx => {
      let player = ctx.source.getPlayerOrException()
      try {
      let last = player.getLastDeathLocation()
      if (!last.isPresent()) {
        player.tell(Text.red('You have not died yet, so there is nowhere to go back to.'))
        return 0
      }
      let gp = last.get()
      let pos = gp.pos()
      let dimKey = gp.dimension()
      let key = `${dimKey.location()}|${pos.x},${pos.y},${pos.z}`
      if (player.persistentData.getString('rrDeathbackUsed') === key) {
        player.tell(Text.red('You already went back to your last death spot.'))
        return 0
      }
      // server.getLevel(key) is ambiguous to Rhino (two Java overloads), so name the exact one
      let dimName = String(dimKey.location())
      let level = player.server['getLevel(net.minecraft.resources.ResourceKey)'](dimKey)
      if (!level) {
        player.tell(Text.red('That world is not available.'))
        return 0
      }
      if (pos.y < level.getMinBuildHeight()) {
        player.tell(Text.red('You died in the void, so there is no spot to go back to.'))
        return 0
      }
      player.persistentData.putString('rrDeathbackUsed', key)
      player.server.runCommandSilent(`effect give ${player.username} minecraft:fire_resistance 15 0 true`)
      player.server.runCommandSilent(`execute in ${dimName} run tp ${player.username} ${pos.x + 0.5} ${pos.y} ${pos.z + 0.5}`)
      player.tell(Text.green('Back to where you died. You have 15 seconds of fire resistance.'))
      return 1
      } catch (e) {
        console.error('[deathback] ' + player.username + ': ' + e)
        player.tell(Text.red('Sorry, /deathback hit an error. An admin can find it in the server log.'))
        return 0
      }
    }))
})
