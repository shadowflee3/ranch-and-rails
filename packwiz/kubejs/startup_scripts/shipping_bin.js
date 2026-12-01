// Ranch & Rails: registers the Shipping Bin block. Selling logic lives in server_scripts/shipping_bin.js.
// KubeJS 7 (2101) builder API: texture(all) / texture([faces], tex), woodSoundType().
StartupEvents.registry('block', event => {
  event.create('shipping_bin')
    .displayName('Shipping Bin')
    .woodSoundType()
    .hardness(2.0)
    .resistance(3.0)
    .tagBlock('minecraft:mineable/axe')
    .texture('kubejs:block/shipping_bin_side')
    .texture(['up'], 'kubejs:block/shipping_bin_top')
})
