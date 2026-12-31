# New gear, food, strength, skills and the jump

Ahmed asked for this after playing on 31 December 2026. The numbers are a proposal that continues the present price and stat
curves; none of them has been played. `docs/items_plan.json` holds the same data, with fields named as in `content.json`,
so it can be merged as it is. Every icon exists: `client/assets/ui/items/<id>.png`.

## Items

| id | name | slot | class | level | price | stats |
|---|---|---|---|---|---|---|
| `helmet_warrior_1` | Red Guard Helm | helmet | warrior | 5 | 420 | defense 10, hp 52 |
| `armor_warrior_1` | Red Guard Plate | armor | warrior | 6 | 520 | defense 16, hp 72 |
| `boots_warrior_1` | Red Guard Greaves | boots | warrior | 5 | 320 | defense 5, speed 0.05 |
| `helmet_warrior_2` | Sunforged Helm | helmet | warrior | 10 | 2200 | defense 21, hp 143 |
| `armor_warrior_2` | Sunforged Plate | armor | warrior | 11 | 2800 | defense 34, hp 208 |
| `boots_warrior_2` | Sunforged Greaves | boots | warrior | 10 | 1800 | defense 11, speed 0.1 |
| `helmet_mage_1` | Scholar's Hat | helmet | mage | 5 | 420 | defense 6, hp 32, mp 25 |
| `armor_mage_1` | Scholar's Robe | armor | mage | 6 | 520 | defense 10, hp 44, mp 40, attack 3 |
| `boots_mage_1` | Scholar's Shoes | boots | mage | 5 | 320 | defense 3, speed 0.05, mp 15 |
| `helmet_mage_2` | Frostlight Circlet | helmet | mage | 10 | 2200 | defense 13, hp 88, mp 70 |
| `armor_mage_2` | Frostlight Robe | armor | mage | 11 | 2800 | defense 20, hp 128, mp 110, attack 8 |
| `boots_mage_2` | Frostlight Shoes | boots | mage | 10 | 1800 | defense 7, speed 0.1, mp 40 |
| `helmet_archer_1` | Hunter's Cap | helmet | archer | 5 | 420 | defense 7, hp 36, crit 0.02 |
| `armor_archer_1` | Hunter's Coat | armor | archer | 6 | 520 | defense 11, hp 50, attack 2 |
| `boots_archer_1` | Hunter's Boots | boots | archer | 5 | 320 | defense 3, speed 0.06 |
| `helmet_archer_2` | Jade Wing Circlet | helmet | archer | 10 | 2200 | defense 14, hp 99, crit 0.04 |
| `armor_archer_2` | Jade Wing Coat | armor | archer | 11 | 2800 | defense 23, hp 144, attack 6 |
| `boots_archer_2` | Jade Wing Boots | boots | archer | 10 | 1800 | defense 8, speed 0.12 |
| `helmet_assassin_1` | Dusk Hood | helmet | assassin | 5 | 420 | defense 7, hp 36, crit 0.02 |
| `armor_assassin_1` | Dusk Garb | armor | assassin | 6 | 520 | defense 11, hp 50, attack 2 |
| `boots_assassin_1` | Dusk Boots | boots | assassin | 5 | 320 | defense 3, speed 0.07 |
| `helmet_assassin_2` | Nightlord Hood | helmet | assassin | 10 | 2200 | defense 14, hp 99, crit 0.05 |
| `armor_assassin_2` | Nightlord Garb | armor | assassin | 11 | 2800 | defense 23, hp 144, attack 6 |
| `boots_assassin_2` | Nightlord Boots | boots | assassin | 10 | 1800 | defense 8, speed 0.13 |
| `helmet_monkey_1` | Mountain Fillet | helmet | monkey_king | 5 | 420 | defense 8, hp 40, attack 2 |
| `armor_monkey_1` | Mountain Mail | armor | monkey_king | 6 | 520 | defense 13, hp 55, crit 0.01 |
| `boots_monkey_1` | Mountain Boots | boots | monkey_king | 5 | 320 | defense 4, speed 0.06 |
| `helmet_monkey_2` | Heaven-Equal Crown | helmet | monkey_king | 10 | 2200 | defense 17, hp 110, attack 6 |
| `armor_monkey_2` | Heaven-Equal Mail | armor | monkey_king | 11 | 2800 | defense 27, hp 160, crit 0.03 |
| `boots_monkey_2` | Heaven-Equal Boots | boots | monkey_king | 10 | 1800 | defense 9, speed 0.12 |
| `ring_storm` | Storm Ring | ring | all | 12 | 3200 | attack 17, crit 0.05 |
| `necklace_dragon` | Dragon Heart | necklace | all | 11 | 2600 | hp 120, mp 90, attack 5 |
| `food_rice` | Rice Ball | food | all | 1 | 10 | regen_hp 5, duration_s 30 |
| `food_tea` | Green Spirit Tea | food | all | 1 | 12 | regen_mp 4, duration_s 30 |
| `food_meat` | Roast Leg | food | all | 3 | 28 | regen_hp 9, attack 0.05, duration_s 60 |
| `food_soup` | Hot Pot Soup | food | all | 4 | 32 | regen_hp 7, regen_mp 5, duration_s 60 |
| `food_buns` | Steamed Buns | food | all | 7 | 70 | regen_hp 14, regen_mp 7, defense 0.1, duration_s 90 |
| `food_peach` | Peach of Long Life | food | all | 10 | 180 | regen_hp 22, regen_mp 14, attack 0.08, defense 0.08, duration_s 120 |
| `gourd_tiger` | Tiger Gourd | gourd | all | 3 | 60 | attack 0.2, duration_s 180 |
| `gourd_stone` | Stone Gourd | gourd | all | 3 | 60 | defense 0.3, duration_s 180 |
| `gourd_wind` | Wind Gourd | gourd | all | 4 | 70 | speed 0.15, duration_s 180 |
| `gourd_hawk` | Hawk Gourd | gourd | all | 5 | 90 | crit 0.1, duration_s 180 |
| `gourd_fury` | Fury Gourd | gourd | all | 6 | 140 | haste 0.2, duration_s 120 |

Gear uses only fields the server already has. It changes numbers, not the figure on the ground: apart from the warrior's
helmet, worn armour is not drawn on the character yet.

**New for the server:** slots `food` and `gourd`. One of each at a time; a second one replaces the first. Both end with a fall.

- `regen_hp`, `regen_mp`: points a second, also in a fight.
- `attack`, `defense`: share added, as in a buff skill. `crit`, `speed`: added, as in a buff skill.
- `haste`: `attack_ms` and skill cooldowns are divided by 1 + haste.
- The time left shows beside the buffs, with the item's icon.

## Skills

Ahmed: a skill should land as a run of blows, one after another, and feel like full strength.

`strikes` is new: the power is split evenly over that many hits, 90 ms apart, each with its own number and sound.

| skill | class | power now | power | strikes |
|---|---|---|---|---|
| `ember_cut` | warrior | 1.6 | 2.3 | 2 |
| `fire_wave` | warrior | 1.35 | 1.9 | 2 |
| `dragon_leap` | warrior | 1.7 | 2.5 | 1 |
| `whirl` | warrior | 1.5 | 2.2 | 3 |
| `spirit_bolt` | mage | 1.7 | 2.4 | 1 |
| `flame_burst` | mage | 1.45 | 2.1 | 2 |
| `frost_ring` | mage | 1.6 | 2.3 | 2 |
| `star_fall` | mage | 2.6 | 4.2 | 5 |
| `piercing_shot` | archer | 1.7 | 2.4 | 1 |
| `arrow_rain` | archer | 1.35 | 2.0 | 5 |
| `fire_arrow` | archer | 1.6 | 2.3 | 1 |
| `storm_volley` | archer | 2.4 | 3.8 | 6 |
| `twin_fang` | assassin | 1.65 | 2.4 | 2 |
| `shadow_step` | assassin | 1.6 | 2.3 | 1 |
| `blade_storm` | assassin | 1.55 | 2.3 | 4 |
| `execution` | assassin | 3.2 | 5.0 | 1 |
| `staff_jab` | monkey_king | 1.25 | 2.2 | 3 |
| `pillar_slam` | monkey_king | 2.6 | 4.5 | 1 |
| `sweeping_staff` | monkey_king | 1.4 | 2.3 | 2 |
| `heaven_pillar` | monkey_king | 2.9 | 6.0 | 1 |

**`clone_call`** now 2 copies at 0.16. Wanted: 6 copies (`count` 6, `share` 0.25, 10 s) that can be seen.

- On the cast itself each copy strikes the target once for `volley` 0.35 of a blow, one after another, 90 ms apart.
- After that they strike with him, again one after another and not on the same frame.
- They stand in a ring of six around the target, or around him when there is none, facing it, about 80% opaque.
- `actor.gd` gives them `z_index = -1`, which most likely draws them under the ground; the ring there also stops at four.
- `heaven_pillar` brings 6 copies at 0.2.

## The jump

Ahmed: higher and farther, not slow, and believable.

The art is a real jump now: `jump` has 12 frames for every class (crouch, push, flight, landing). Before it was one still picture.

| | now | wanted |
|---|---|---|
| range | 11 tiles | 14 tiles |
| time in the air | distance / 17 | 0.62 s + 0.04 s a tile (0.74 s for 3 tiles, 1.18 s for 14) |
| height | 46 px + 13 a tile, sine | 130 px + 12 a tile, parabola `4h * u * (1 - u)` |

- `u` is the share of the air time that has passed. The frame must follow it: `frame = min(11, int(u * 12))`. `play()` would run the
  movement at its own speed and start it again at the end.
- The shadow follows the same frame. The camera should not climb with him.
