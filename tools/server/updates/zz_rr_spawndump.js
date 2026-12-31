// SANDBOX ONLY: /rrspawndump writes every biome's spawn list and every structure spawn override to kubejs/rr_spawndump.json
function rrSpawnDump(server) {
  var Registries = Java.loadClass('net.minecraft.core.registries.Registries')
  var BIR = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries')
  var MobCategory = Java.loadClass('net.minecraft.world.entity.MobCategory')
  var reg = server.registryAccess().registryOrThrow(Registries.BIOME)
  var out = {}
  var n = 0
  var cats = MobCategory.values()
  var it = reg.entrySet().iterator()
  while (it.hasNext()) {
    var en = it.next()
    var id = String(en.getKey().location())
    var ms = en.getValue().getMobSettings()
    var rows = []
    for (var c = 0; c < cats.length; c++) {
      var l = ms.getMobs(cats[c]).unwrap().iterator()
      while (l.hasNext()) {
        var d = l.next()
        rows.push(String(cats[c]) + ' ' + String(BIR.ENTITY_TYPE.getKey(d.type)) + ' ' + d.getWeight().asInt() + ' ' + d.minCount + '-' + d.maxCount)
        n++
      }
    }
    rows.sort()
    out[id] = rows
  }
  var sreg = server.registryAccess().registryOrThrow(Registries.STRUCTURE)
  var sout = {}
  var sit = sreg.entrySet().iterator()
  while (sit.hasNext()) {
    var se = sit.next()
    var srows = []
    var ov = se.getValue().spawnOverrides()
    var oit = ov.entrySet().iterator()
    while (oit.hasNext()) {
      var oe = oit.next()
      var sl = oe.getValue().spawns().unwrap().iterator()
      while (sl.hasNext()) {
        var sd = sl.next()
        srows.push(String(oe.getKey()) + ' ' + String(oe.getValue().boundingBox()) + ' ' + String(BIR.ENTITY_TYPE.getKey(sd.type)) + ' ' + sd.getWeight().asInt())
        n++
      }
    }
    if (srows.length) { srows.sort(); sout[String(se.getKey().location())] = srows }
  }
  JsonIO.write('kubejs/rr_spawndump.json', {biomes: out, structures: sout})
  return Object.keys(out).length + ' biomes, ' + n + ' spawn entries'
}
// Note: a first version using const inside the loops dumped only 1 biome under KubeJS Rhino, so this file uses var.
ServerEvents.commandRegistry(event => {
  event.register(event.commands.literal('rrspawndump').requires(s => s.hasPermission(2)).executes(ctx => {
    var msg = rrSpawnDump(ctx.source.server)
    console.info('[rr spawndump] ' + msg)
    return 1
  }))
})
