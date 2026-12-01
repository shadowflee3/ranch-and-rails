// Ranch & Rails extra commands.
// /setspawn (admins): set the world spawn to where you stand, so /spawn and new players land there.
// Who may use it can be changed per rank with FTB Ranks: "command.setspawn".
ServerEvents.commandRegistry(event => {
  let { commands: Commands } = event
  event.register(Commands.literal('setspawn')
    .requires(src => src.hasPermission(2))
    .executes(ctx => {
      let player = ctx.source.getPlayerOrException()
      let x = Math.floor(player.x), y = Math.floor(player.y), z = Math.floor(player.z)
      if (String(player.level.dimension) !== 'minecraft:overworld') {
        player.tell(Text.red('Spawn can only be set in the Overworld.'))
        return 0
      }
      player.server.runCommandSilent(`setworldspawn ${x} ${y} ${z}`)
      player.server.runCommandSilent('gamerule spawnRadius 0')
      player.tell(Text.green(`Spawn set to ${x} ${y} ${z}.`))
      return 1
    }))
})
