// SANDBOX ONLY: write every registry's ids to kubejs/rr_regdump.json once the server has loaded
ServerEvents.loaded(e => {
  const out = {}
  let total = 0
  e.server.registryAccess().registries().forEach(entry => {
    const name = String(entry.key().location())
    const ids = []
    const it = entry.value().keySet().iterator()
    while (it.hasNext()) ids.push(String(it.next()))
    ids.sort()
    out[name] = ids
    total += ids.length
  })
  JsonIO.write('kubejs/rr_regdump.json', {registries: out})
  console.info('[rr regdump] ' + Object.keys(out).length + ' registries, ' + total + ' ids')
})
