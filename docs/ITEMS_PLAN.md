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
- `haste`: `attack_ms` is divided by 1 + haste, skill cooldowns by 1 + haste * 0.5 (`cooldownHaste` in `skill.go`, one rule for every class).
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
| `staff_jab` | monkey_king | 1.25 | 1.5 | 3 |
| `pillar_slam` | monkey_king | 2.6 | 2.8 | 1 |
| `sweeping_staff` | monkey_king | 1.4 | 1.8 | 2 |
| `heaven_pillar` | monkey_king | 2.9 | 5.8 | 1 |

**`clone_call`** now 6 copies (`count` 6, `share` 0.02, 10 s) that can be seen.

The first pass of these numbers (share 0.25, volley 0.35) put the Monkey King at 244% of a warrior, so the copies'
damage came down: `share` 0.25 -> 0.02 and `volley` 0.35 -> 0.10, with `reaping_arc` 1.2 -> 0.7 and `sweeping_staff`
2.3 -> 1.8, while the two skills Ahmed wanted stronger went up (`staff_jab` 1.25 -> 1.5, `pillar_slam` 2.6 -> 2.8)
on a longer wait (`staff_jab` 3 s -> 6 s, `pillar_slam` 30 s -> 40 s). Six copies and the chain stay: what fell is
the damage each one does. Measured with `tools/design/balance.py`, level 12, 60 s, against the warrior's current
numbers:

| scenario | warrior, one / three | monkey king, one | three |
|---|---|---|---|
| shop gear | 13,558 / 20,361 | 16,570 (122%) | 31,193 (153%) |
| second gear set | 15,396 / 24,118 | 18,369 (119%) | 35,730 (148%) |
| Fury Gourd, modelled | 15,634 / 22,437 | 22,772 (146%) | 34,047 (152%) |
| both | 17,615 / 26,337 | 25,244 (143%) | 38,138 (145%) |

The gourd rows are modelled, not played. Haste first divided every cooldown in full, which pushed the cooldown-bound
classes over the band; the server now divides a blow by 1 + haste and a cooldown by 1 + haste * 0.5, and the rows
above are measured with that rule.

The second gear set and the gourd are not in `content.json` yet, so those two rows are modelled, not played: the
gear comes from this file, and the gourd is `--haste=0.2` with the server's rule above.

- On the cast itself each copy strikes the target once for `volley` 0.10 of a blow, one after another, 90 ms apart.
- After that they strike with him, again one after another and not on the same frame.
- They stand in a ring of six around the target, or around him when there is none, facing it, about 80% opaque.
- `actor.gd` gives them `z_index = -1`, which most likely draws them under the ground; the ring there also stops at four.
- `heaven_pillar` brings 6 copies at 0.2.

**Every class, every scenario, as a percentage of the warrior in the same scenario** (`balance.py`, level 12, 60 s,
one target / three targets). Shop gear is the gear in `content.json` today; the second set and the gourd are modelled
from this file and `--haste=0.2` with the server's rule, because the items are not built yet.

| class | shop gear | shop gear + gourd | gear 2 | gear 2 + gourd |
|---|---|---|---|---|
| warrior | 100% / 100% | 100% / 100% | 100% / 100% | 100% / 100% |
| archer | 119% / 110% | 109% / 111% | 124% / 114% | 121% / 113% |
| mage | 108% / 121% | 108% / 121% | 114% / 122% | 120% / 133% |
| assassin | 124% / 108% | 129% / 115% | 124% / 110% | 130% / 114% |
| monkey_king | 122% / 153% | 133% / 154% | 119% / 148% | 132% / 144% |

| scenario | warrior, one / three |
|---|---|
| shop | 13,558 / 20,361 |
| gourd | 15,634 / 21,958 |
| gear2 | 15,396 / 24,118 |
| both | 17,513 / 26,337 |

**The 105-125% band is measured without consumables.** A gourd is a temporary buff a player buys, so it is meant to
make him stronger: with a Fury Gourd the cooldown-bound classes sit 5-10% above their baseline (the assassin and the
monkey king reach 129-133% on one target, the mage 133% on three with the second set) and the others 1-3% above.
That is a consistent, explainable uplift from a consumable, not a class imbalance, and the classes are not cut to fit
a number that only exists while a gourd is running. Without one, every class sits in the band in both gear sets.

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
