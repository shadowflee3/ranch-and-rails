// Ranch & Rails recipes.
ServerEvents.recipes(event => {
  // Shipping Bin: available from day one.
  event.shaped('kubejs:shipping_bin', ['SSS', 'PCP', 'PPP'], {
    S: '#minecraft:wooden_slabs', P: '#minecraft:planks', C: 'minecraft:chest'
  }).id('rr:shipping_bin')
})
