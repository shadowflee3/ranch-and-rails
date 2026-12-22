// Ranch & Rails 1.17.2: short, plain help lines under AE2 and ExtendedAE bus names.
// Client only (nothing runs on the server). The wording matches the "AE2 Basics" guide in the quest book.
// Added after players said in chat that AE2 exports were hard to work out (2026-12-22).

ItemEvents.modifyTooltips(event => {
  const help = (item, lines) => event.add(item, lines.map(line => Text.gray(line)))

  help('ae2:export_bus', [
    'Sends items from storage into the block it faces.',
    'Right-click it and put the item to send in a slot.',
    'An empty Export Bus sends nothing.'
  ])
  help('ae2:import_bus', [
    'Pulls items from the block it faces into storage.',
    'Empty slots: it pulls everything.'
  ])
  help('ae2:storage_bus', [
    'Makes the chest it faces part of your storage.'
  ])
  help(['ae2:interface', 'ae2:cable_interface'], [
    'Keeps the items set in its top row ready',
    'for pipes, hoppers and belts.'
  ])
  help(['ae2:pattern_provider', 'ae2:cable_pattern_provider'], [
    'Autocrafting: pushes ingredients into the machine it touches.'
  ])
  help('ae2:capacity_card', [
    'Put it in a bus: 9 more filter slots.'
  ])
  help('ae2:speed_card', [
    'Put it in a bus: moves more items each time.'
  ])
  help('ae2:crafting_card', [
    'Put it in an Export Bus: missing items get autocrafted.'
  ])
  help('extendedae:mod_export_bus', [
    'Type a mod id, like farmersdelight.',
    'It sends every item from that mod.'
  ])
  help('extendedae:tag_export_bus', [
    'Type a tag, like c:ingots/*.',
    'It sends every item with that tag.'
  ])
  help('extendedae:precise_export_bus', [
    'Sends an exact amount each time.'
  ])
})
