# The Monkey King

The fifth class: a staff fighter whose reach grows with his weapon, who plants the staff and stands on it
to bring it down on a crowd, and whose struck enemies are set upon by copies of himself.

Design only. The class is in the config and the server loads it; the client cannot create one and nothing is
rendered yet. `docs/MONKEY_KING_ASSETS.md` holds the art plan, and "State of this branch" below says exactly
what works today.

## Where it stands

| | warrior | archer | mage | assassin | **monkey king** |
|---|---|---|---|---|---|
| Range | 1.9 | 7.0 | 6.5 | 1.7 | **2.2, 3.0 to 6.0 with a staff** |
| Health at 12 | 536 | 427 | 379 | 438 | **459** |
| Defence at 12 | 53 | 67 | 44 | 67 | **49** |
| Mana at 12 | 131 | 160 | 510 | 173 | **402** |
| Damage: one target | 100% | 94% | 100% | 140% | **120%** |
| Damage: three targets | 100% | 94% | 132% | 124% | **153%** |

The four classes each own a distance: the assassin and the warrior fight inside two tiles, the mage and the
archer from six and a half and seven. Nobody fights at three to six tiles. The Monkey King is the class that
does, and the only one whose reach is a number he changes during a fight.

He is the melee class with the least defence, and the only class with no defensive skill at all: at level 12
his 49 is the second lowest number in the game, and the mage's 44 belongs to someone who stands 6.5 tiles away.
What keeps him alive is that the thing hitting him cannot reach him yet. That works until it does: a beast that closes, a boss with 2.6 reach,
or a hall with no room to step back all take him apart faster than any other class.

## The three mechanics

### 1. The staff sets the reach

The weapon carries the length. `Item.reach` (new field, in tiles) is added to the class range in
`Player.derive`, so the same code serves any future class with a long weapon.

| Staff | Level | Attack | `reach` | Total reach |
|---|---|---|---|---|
| none | | | | 2.2 |
| `pole_1` Bamboo Pole | 1 | 4 | 0.8 | 3.0 |
| `pole_2` Ironwood Pole | 4 | 13 | 1.6 | 3.8 |
| `pole_3` Cloud-Pillar Staff | 9 | 27 | 2.4 | 4.6 |
| `pole_3` + Grow the Staff | | | +1.4 | 6.0 |

Reach is what an ordinary attack, `staff_jab` and the walk-into-range of every skill use, because `fight`
already takes `max(u.reach, skill.range)`. The cost is paid in swing time: 1050 ms against the warrior's 900
and the assassin's 650. A longer staff does not hit harder, it hits from further away, and every hit lands
later. Reach does not touch damage at all, which is what keeps the class tunable.

`staff_grow` adds reach for 12 seconds on an 18 second cooldown: the one moment a melee class reaches almost
as far as a mage (6.0 against 6.5), and the moment his swings are at their slowest. It costs 10 mana and a
skill slot, so the reach is bought with the same resource that pays for clones.

### 2. The pillar slam

`pillar_slam` (level 3) and `heaven_pillar` (level 6) are blasts with `warmup_s` (new field): the staff is
planted, he stands on it, and the blow lands 1.2 s (1.6 s for the ultimate) after the cast, on everything
within 4.5 (6.0) tiles of the point he aimed at.

During the wind-up:

- he cannot move, attack or cast; any of those cancels the slam
- taking any damage cancels the slam
- a cancel refunds half the mana and keeps the full cooldown
- the ground shows the circle before it lands, the same way the trial's boss blows are marked

That is the trade: the biggest number the class owns is also the only thing in the game that punishes him for
being hit. The trial already solves the hard part (`trial/run.go` keeps pending blows, `protocol.TrialMark`
carries the telegraph), so the slam reuses that shape rather than inventing one.

### 3. The clones

`clone_call` (level 3): pull hairs, blow, and six copies of the King stand around him for 10 seconds, striking
once each as they appear. The ultimate brings six more.

- They strike whenever **he** strikes something inside the staff's reach, so the trigger is his hit, not a
  separate attack loop of their own. There is no clone AI, no pathing and no second combat model.
- Each copy adds `share` of his hit (0.065, or 0.08 for the ultimate's six) and they strike **one after
  another**, `stagger_s` apart, each as its own `copy` frame with its own number on the target. Six copies at
  90 ms is a chain of half a second, which reads as a flurry rather than one heavy blow.
- Every queued blow is bound to the target he himself struck. If that target falls, the copies still waiting
  do nothing: a copy never picks a target of its own, and never reaches something he did not touch.
- They cannot be targeted, damaged or killed, and they do not pull beasts. They are damage and theatre, not
  pets. That is what keeps them cheap to build and impossible to break.
- They end when the buff ends, when he dies, or when he leaves the map.
- Mana is the clock: 14 for two, 40 for the ultimate, out of a pool that does not regenerate while he is
  fighting (the server only regenerates 5 seconds after the last blow).

### 4. The cleave

`reaping_arc` (level 4) answers the one thing the class could not do: hit a pack that is spread out. The
staff sweeps through everything **in front of him, as far as the staff reaches**, which is the same reach the
stance and Grow the Staff already set, so a longer staff covers a wider pack.

- The arc is `angle` degrees, 120, centred on the direction he is facing the fight: the monster he is
  attacking, or the nearest one he can reach if he has no target.
- Range is his reach at that moment, 3.0 to 6.0 tiles, plus the same quarter tile of swing lead every blow
  gets. Nothing outside the arc or beyond the reach takes anything.
- The server resolves it like every other skill: it rolls each hit, spends the mana, starts the cooldown.
- The copies follow it, one staggered blow per enemy he hit.

It sits next to Sweeping Staff rather than replacing it. Sweeping Staff is 360 degrees at 3.2 tiles and hits
harder (1.4); Reaping Arc is a 120 degree cone that reaches the full staff. Close in, spin. Spread out,
sweep the arc.

## The numbers

Class entry, `server/config/game.json`, `classes.monkey_king`:

```json
{"hp": 105, "mp": 60, "move_speed": 5.3, "attack": 14, "defense": 7, "range": 2.2, "attack_ms": 1050,
 "power": "spirit", "attributes": {"strength": 8, "agility": 9, "vitality": 9, "spirit": 10},
 "level_hp": 10, "level_mp": 6}
```

Spirit is the power attribute: it feeds both the staff and the mana that pays for clones, so every point
spent on damage is also spent on uptime, and the class never gets both for free.

Skills, `server/config/content.json`, all six under `skills`:

| id | name | L | kind | mp | cd | power | radius | other |
|---|---|---|---|---|---|---|---|---|
| `staff_jab` | Staff Jab | 1 | strike | 5 | 3 | 1.25 | | range 0, so it uses the staff |
| `staff_grow` | Grow the Staff | 2 | buff | 10 | 18 | | | `duration_s` 12, `reach` 1.4 |
| `pillar_slam` | Pillar Slam | 3 | blast | 20 | 14 | 2.6 | 4.5 | `warmup_s` 1.2 |
| `clone_call` | Hair Clones | 3 | buff | 14 | 18 | | | `duration_s` 10, `count` 6, `share` 0.02, `volley` 0.1, `stagger_s` 0.09 |
| `reaping_arc` | Reaping Arc | 4 | cleave | 14 | 5 | 0.8 | | `angle` 120, range is the staff's reach |
| `sweeping_staff` | Sweeping Staff | 3 | sweep | 13 | 7 | 1.4 | 3.2 | |
| `heaven_pillar` | Heaven-Raising Pillar | 6 | blast | 40 | 30 | 2.9 | 6.0 | `warmup_s` 1.6, `duration_s` 9, `count` 6, `share` 0.08, `stagger_s` 0.09 |

Same shape as the other four classes: one level 1 strike, one level 2, three at level 3, one ultimate at 6.

`tools/design/balance.py` replays a 60 second fight for all five classes from the same config files. Level 12
with the gear `tools/e2e/seed.sh` gives a character, against the training dummy's defence of 4:

| class | attack | defence | health | reach | one dummy | three dummies |
|---|---|---|---|---|---|---|
| warrior | 164 | 53 | 536 | 1.9 | 11,794 | 16,153 |
| archer | 165 | 67 | 427 | 7.0 | 11,134 | 15,092 |
| mage | 171 | 44 | 379 | 6.5 | 11,805 | 21,346 |
| assassin | 165 | 67 | 438 | 1.7 | 16,516 | 20,072 |
| **monkey king** | 160 | 49 | 459 | 4.6 | **14,151** | **24,640** |

Over the levels: 80% of a warrior's single-target damage at 1, 95% at 3, 120% at 12, 116% at 30. Against three
targets he is the best class in the game from level 6 onwards.

Reaping Arc, at level 12 with `pole_3` against the dummy: a normal swing is 156, so the arc takes **125 from
every enemy in the cone** against **195 from Staff Jab on one**. In a minute of fighting three enemies in
front of him, twelve casts of the arc total about 4,500 across the pack, against about 3,900 for a minute of
Jab on a single enemy. Per enemy it is a third softer; across a pack it is a sixth more, and it is spread, so
three enemies die together instead of one at a time. `tools/design/balance.py` cannot show that comparison,
because it has no geometry: in its world every enemy is always in range, so the wider Sweeping Staff always
looks better.

What the table cannot show, and why it is not alarming: it assumes every class is in range for the whole
minute. The warrior spends part of every fight walking to the next beast; the King starts hitting from 4.6
tiles while it walks to him. He also runs dry. At level 12, 402 mana buys about 57 seconds of the full
rotation at 7 mana a second, and then he is an ordinary auto-attacker at 83% of a warrior's rate until he
can leave combat for five seconds and regenerate for another twenty-five. The class is a burst window with a
clock on it, not a sustained damage dealer.

What he gives up, in order of how much it costs him:

1. **Any defence at all.** No shield, no heal, no escape, no stealth. The lowest defence of the three melee
   classes, and lower health than the warrior.
2. **Being hit once during the wind-up.** His signature blow is cancelled by a single point of damage.
3. **Mana.** Two clones and a slam cost 34 of a 402 pool, and the pool does not refill while he fights.
4. **The first two levels.** At level 1 he is the weakest class in the game, by 20%.
5. **Melee speed.** 1050 ms a swing, slower than the warrior and much slower than the assassin.

If playtesting says he is too strong, the two knobs are `clone_call.share` and `staff_jab.power`. Neither
needs code.

## Protocol

What the existing system already carries, with no change at all:

- `cast` with `skill` and `target` covers all six skills. No new client frame is needed for the class.
- `staff_jab`, `sweeping_staff`: `skill` with `hits[]`, `at`, `ms`. Nothing new.
- `staff_grow`, `clone_call`: `buff` and `buffs` already announce a timed effect and expire it.
- cooldowns, mana, level gates and "no enemy nearby" already work for any class in the config.

What is new. Four frames, all server to client. A client that does not know them ignores them,
so `protocol.Version` does not move for this class alone (`fix/0.4.0-verify` already takes 5 for other
reasons; if that lands first, the Monkey King needs no further bump).

| frame | payload | when | why it cannot be avoided |
|---|---|---|---|
| `stance` | `id`, `reach` (tiles) | reach changes: gear, buff start and end, entering a map | other players must see the staff grow, and the client needs the number to pick the long atlas |
| `clones` | `id`, `n`, `ms` | clones appear, change count, end | nothing else on the wire says how many copies stand around him |
| `mark` | `id`, `by`, `kind` (`circle`), `at`, `radius`, `ms` | the slam's cast, 1.2 s before it lands | the wind-up has to be visible to everyone, not only to him |
| `copy` | `id` (the player), `by` (the copy), `target`, `damage`, `hp` | one per copy, a stagger apart | each copy's blow needs its own moment and its own number |

The slam's landing itself is the ordinary `skill` frame with its `hits[]`, so nothing new is needed for the
blow, and `TestEverySkillWorks` keeps working unchanged because it waits for exactly that frame.

`mark` deliberately copies the shape the trial already uses (`TrialMark`: `id`, `by`, `kind`, `at`, `dir`,
`radius`, `width`, `angle`, `ms`). The zone gets the same small pending-blow list that `trial/run.go` keeps,
rather than a second telegraph system.

## Where the numbers live

Everything above is in the two config files, and none of it is in Go or GDScript:

| value | file | key |
|---|---|---|
| health, mana, speed, attack, defence, base reach, swing time, power attribute, starting attributes, per-level health and mana | `server/config/game.json` | `classes.monkey_king` |
| reach of each staff | `server/config/content.json` | `items.pole_1/2/3.reach` |
| the six skills: level, mana, cooldown, power, radius, duration | `server/config/content.json` | `skills.<id>` |
| reach a buff adds | `server/config/content.json` | `skills.staff_grow.reach` |
| wind-up before a slam lands | `server/config/content.json` | `skills.pillar_slam.warmup_s`, `skills.heaven_pillar.warmup_s` |
| clone count, share of his hit, lifetime | `server/config/content.json` | `skills.clone_call.count/share/duration_s`, `skills.heaven_pillar.*` |
| starting staff | `server/config/content.json` | `start.gear.monkey_king` |

Five optional fields are new to the two Go structs: `Item.Reach`, `Skill.Reach`, `Skill.Warmup`,
`Skill.Count`, `Skill.Share`. All five are ignored by today's code and read by the phase 3 changes below, so
the config does not move again when the mechanics land.

## Acceptance criteria

Every one of these runs against the training dummy (400 health, defence 4, passive, respawns in 6 seconds),
which is why it is the right target: no movement, no damage back, and a fixed defence.

Server, `server/internal/world/monkey_king_test.go`:

1. **Reach ladder.** With `pole_1`, `pole_2`, `pole_3` equipped, `p.reach` is 3.0, 3.8, 4.6; with no weapon
   it is 2.2; with `staff_grow` live it is 1.4 more; when the buff ends it goes back.
2. **Reach is real.** Standing 3.9 tiles from a dummy with `pole_3`, an ordinary attack lands. At 4.9 tiles
   it does not, and the player walks instead (the server allows 0.25 tiles of swing lead, so 4.85 is the true
   edge). A warrior at the same 3.9 tiles cannot reach.
3. **The wind-up.** Casting `pillar_slam` at 5 tiles sends `mark` immediately with radius 4.5 and ms 1200 and
   **no** damage; 1.2 s later a `skill` frame arrives whose `hits[]` holds every dummy inside 4.5 and none
   outside; the caster's position does not change between the two frames.
4. **Interruption.** A blow landing on the King during the wind-up produces no `skill` frame, returns half
   the mana and leaves the cooldown spent. Same for a move, a jump and a second cast.
5. **Clones.** With `clone_call` live, six copies strike the moment they appear, one after another 90 ms apart,
   each with its own `copy` frame and damage number, and then echo his blows for 10 seconds. The `clones` frame
   says `n` 6 and about 10000 ms, and every blow the copies land is counted on his side of the kill.
6. **Mana and cooldown.** A second cast inside the cooldown sends nothing and spends nothing. A cast with the
   mana below the cost sends the "Not enough mana" notice and no `skill` frame.
7. **The balance guard.** Sixty seconds of the full rotation on one dummy stays between 1.05 and 1.25 times a
   warrior's sixty seconds, and against three dummies it is the highest of the five classes. This one is
   `tools/design/balance.py`, not a Go test: it reads the same config and prints the table above, so any
   change to the numbers shows up there before it reaches a player.

Client, `--tour=skills` with a `monkey_king` character (the existing tour already casts every learned skill
and checks the mana drop and the cooldown). Written, not run:

8. All six cast, and the dummy's health falls on every one that has power.
9. A new `--tour=monkey` walks to the dummies, attacks one from 4 tiles without stepping closer, sees the
   `mark` circle before the slam lands, and sees the dummy's health fall about 1.3 times faster with the
   clones up than without.

## State of this branch

Branched from `main`, merged back, and continued there: the design, the config, the server mechanics and the
tests are in. The client and the art are not.

Working, and covered by tests in `server/internal/world/monkey_king_test.go`:

- the staff sets the reach: 2.2 with no weapon, 3.0, 3.8 and 4.6 with the three staves, 6.0 with Grow the
  Staff live, and back down when it ends. Everyone in the zone is told with `stance`, and a new arrival
  carries it on its `spawn`.
- reach is real: a blow lands from 3.9 tiles with `pole_3` and does not from 4.9, where the player walks in
  first.
- the wind-up: `mark` goes out with the circle and the time, the blow lands when that time comes, and the
  caster does not move in between.
- the interruption: a hit during the wind-up sends `mark` with `ms` 0, refunds half the mana, keeps the
  cooldown spent, and no blow lands. So do a move, a jump, an attack, a cast, a talk and a pickup.
- the copies: `clone_call` sends `clones` with `n` 5, and one jab is followed by five `copy` frames, one
  every 90 ms, each with its own number, all of them attributed to him and counted in his share of the kill.
  A copy whose target has fallen does nothing.
- the cleave: three enemies in the arc all take damage, one behind him and one beyond the staff take none,
  mana and cooldown hold, and each target takes less than a Staff Jab.
- mana and cooldowns still refuse what they always refused.

Written, and not run: there is no Godot and no Docker here, so the client has been read and edited but never
opened. In `client/`: the class is in `Sprites.CLASSES` and on the character screen, the atlas switches to the
long staff from 4.5 reach up, `stance` moves it, `clones` puts the copies on screen, `mark` draws the warning
circle and plays the wind-up, and a copy's share of a blow shows as its own number. No new `Fx` kind was
needed: the slam's impact is the existing `whirl` ring, and the warning draws itself.

Still to come: the art (`docs/MONKEY_KING_ASSETS.md`), the `--tour=monkey` tour that walks to the dummies and
watches a slam land, and a playtest with a real client.

## Where this came from

Read in the code, not assumed:

- The shape, mana, cooldowns and powers of the other four classes' skills: `server/config/content.json`.
- The damage formula `power * attack^2 / (attack + defence)`, the ±15% spread and the 1.7 crit multiplier:
  `world/unit.go:118`, `game.json` `combat`.
- How attack, defence, health, mana, reach and swing time are derived from a class and its gear:
  `world/unit.go:139` (`derive`), where `p.reach, p.interval = k.Range, AttackMS` is the line the staff
  length has to join.
- That a skill takes the place of a swing: `world/skill.go:burst` sets `p.swingAt = now + p.interval`.
- That range is `max(reach, skill.range)` and that a skill walks the player into it: `world/combat.go:fight`.
- That skill kinds are a closed set (`strike`, `blast`, `sweep`, `leap`, `buff`, `heal`) enforced at load:
  `config/content.go:loadContent`.
- That a buff is a timed entry re-derived into the stats: `world/skill.go:Cast` and `unit.go:derive`.
- That mana does not regenerate in combat: `world/combat.go:regenerate` against `foughtAt`.
- That the trial already has telegraphed delayed blows: `trial/run.go:48-90` and `protocol.TrialMark`.
- That the client ignores unknown frames (`main.gd:_on_message` is a `match` with no default) and unknown
  JSON fields, which is why the four new frames need no version bump.
- That the client's class list is hardcoded: `client/scripts/sprites.gd:4`, `ui/character_screen.gd:9`.
- The dummy: 400 health, defence 4, passive, 6 second respawn, in `game.json` `monsters.training_dummy`.
- The weapon ladder every class shares (60 gold and +4 at level 1, 420 and +13 at 4, 1900 and +27 at 9):
  `content.json` `items`.

Decided here, not found in the code:

- Spirit as the power attribute, and the whole stat line (105 health, 60 mana, 5.3 speed, 14 attack, 7
  defence, 2.2 base reach, 1050 ms, 10 health and 6 mana a level).
- Reach carried by the weapon rather than by a stance toggle: three staffs, 0.8/1.6/2.4 tiles.
- 1.4 tiles and 12 seconds for `staff_grow`, on an 18 second cooldown.
- That the slam is a `blast` with a `warmup_s` rather than a new skill kind, and that it is cancelled by any
  damage with half the mana back.
- 6 clones at 0.02 share, 10 seconds, 18 second cooldown, and 6 more from `heaven_pillar` at 0.2.
- That clones are damage echoes with no AI and no hitbox.
- Every cooldown, power, radius and mana cost in the skill table, tuned against
  `tools/design/balance.py` until the class sat where the table says.
- The acceptance thresholds (1.05 to 1.25 times a warrior, best against three).

## After the first playtest: runs of blows, the new numbers, the jump

The art side shipped its numbers in `docs/items_plan.json` (`docs/ITEMS_PLAN.md` is the reasoning). They
are suggestions, not tested values, so they are taken as given and only touched where a test or the design
says something is broken.

### A skill can land as a run of blows

`strikes` on a skill splits its power over that many blows, 90 ms apart (`strikeGap` in
`server/internal/world/skill.go`). The first blow rides the skill frame; the rest go out as `strike`
frames, each with its own hits, its own damage numbers and its own health. The total is the same as one
blow of the whole power: `power/strikes` per round, `strikes` rounds.

- The server decides every round up front: `queueStrikes` puts the rounds on the zone clock, `landStrikes`
  applies each one when its time comes. A round whose target has died or walked out of the area hits
  whoever is still there, so a run never re-aims at something the player never chose.
- Every blow is attributed to the player, so the kill is his whatever round landed it.
- The client's `strike` handler draws each round's numbers a step above the last, in the skill's colour.

`strikes` is 1 (one blow, the old behaviour) for every skill the plan does not name.

### The numbers

`docs/items_plan.json` `skills` is applied verbatim to `server/config/content.json`. Totals at level 12
against the dummy, from `tools/design/balance.py` after the change: see the table in that file. The one
skill the plan does not name is `reaping_arc`: its power moved from 0.8 to 1.2 so that the cleave stays
under a whole `staff_jab` (2.2 over three blows) on one target while still beating it on three.

`clone_call` is 6 copies at 0.25 share, 10 seconds, and a `volley` of 0.35: the copies strike the moment
they appear, 90 ms apart, then keep echoing his blows. `heaven_pillar` brings 6 copies at 0.2 share for 10
seconds.

### The jump

`game.json` `combat`: `jump_range` 14 tiles, `jump_base_s` 0.62, `jump_per_tile_s` 0.04, `height_base_px`
130, `height_per_tile_px` 12. A leap of *d* tiles is in the air `0.62 + 0.04d` seconds and tops out at
`130 + 12d` pixels. The server sends both the airtime (`jump.ms`) and the height (`jump.height`), and the
client picks the frame from the share of the airtime spent, `min(11, int(u*12))`, so a long leap is not a
fast-forward of a short one. `jump_speed` is only the fallback when the two new fields are absent.
