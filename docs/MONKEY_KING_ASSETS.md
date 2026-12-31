# The Monkey King: art plan

Nothing here has been rendered. The renderer is busy on another track, so this is the plan and the scripts,
not the output. `docs/MONKEY_KING.md` is the design; this file is how the class gets a body.

## What the pipeline already gives us

Read from `tools/characters`:

- A character is a MakeHuman body (`Human`, `human.py:69`) plus coded armour and props built from `mesh`,
  `tube`, `turned` and `grid`, then rigid-parented to the game-engine rig's bones.
- Motion comes from Mixamo clips (`motion.Library`), posed per frame in `render.py`, and the pose can be
  overridden per character with a small function (`hold`, `draw_bow`).
- A character renders to 8 directions, row 0 facing the camera, going clockwise (`render.py:shoot`).
- Frames are packed to one atlas per character by `pack.py`: a `.webp` plus a `.json` holding `size`,
  `anchor`, per-animation frame counts, and `edges`, which are the weapon's root and tip in pixels for every
  frame and direction. The client uses `edges` to hang fire and trails, and it is exactly what a growing
  staff needs.
- Current atlases are 5 to 6 MB, 125 frames, 10 animations, frames of 740 to 780 px.
- A render pass is one Blender container per direction group (0-3 and 4-7), about 1.2 GB each, and there are
  three passes per character: the base set, the combo, and the step (walk/run). That is why a character costs
  six container runs.

## The two problems the class creates

**The staff changes length.** The sprite bakes the weapon, so reach cannot change at runtime in one atlas.
Two drawn lengths, not four:

| drawn staff | about | used when | frame | anchor |
|---|---|---|---|---|
| short | 1.9 m of staff, reach 3.0 to 3.8 | `pole_1`, `pole_2` | 900 | (450, 560) |
| long | 2.9 m of staff, reach 4.6 to 6.0 | `pole_3`, or `staff_grow` live | 1000 | (500, 640) |

The client picks the atlas from the `stance` frame: reach 4.5 and up uses the long one. That leaves the
top 1.4 tiles of reach (Grow the Staff) un-drawn, which the effect covers: a gold glow along the shaft and a
longer swing trail drawn from `edges`, so the extra reach reads as magic rather than as a missing metre.
Three lengths would mean three atlases per gender and another six container runs; not worth it before the
class has been played.

**Standing on the staff.** A prop parented to `hand_r` rises with the hand, so the body cannot climb it.
The slam therefore needs a second staff: `planted()` builds the same staff standing on the ground and hangs
it on the root object instead of a bone, hidden in every animation except `slam`, where the held staff is
hidden instead. In the slam frames the hands are posed on the planted staff's shaft.

## Mesh

Body and face: a MakeHuman male and female, same service and proportions as the warrior but lighter
(`muscle .8`, `weight .46`, `height .58`), hair in a topknot, no helmet.

Worn, from the same asset library the other classes use:

- `matcreator_mc-bodysuit-2021` in dark red as the under layer.
- `donitz_monk_robe` in saffron over it, cut short by a coded skirt.
- `culturalibre_hero-heroine_gloves_1` for the forearms.

Coded, in the style of `warrior_m` and `assassin`:

- **Golden fillet** (`crown()` and `helmet()` already know the head bone): a slim gold band across the brow
  with a raised centre, the one silhouette nobody else has. Gold, not steel.
- **Shoulder guards**: `pauldrons` at 0.7 size in gold-trimmed leather, so the arms stay free.
- **Sash and skirt**: `skirt` with four panels in saffron and a `belt` in red, plus two hanging sash ends
  built like `civilian`'s tail pieces.
- **Tiger-skin kilt**: a second `skirt` layer in a striped material (`material(..., kind="scales")` with a
  tiger palette), cut shorter than the saffron so both read.
- **Staff**, a new `pillar()` builder next to `staff()`: a lacquered shaft, gold bands at both ends, a
  cloud-shaped finial at the top and a plain ferrule at the bottom, built from `turned` and `curl` like the
  mage's staff. It takes a `length` argument so the same code makes both drawn lengths, and it sets
  `h.edges["r"]` to (root, tip) so the client gets fire and trails along the whole shaft.
- No tail. The rig is the stock game-engine rig with no tail bone, and a tail rigidly parented to the pelvis
  would swing with the hips instead of following the body. It is a rig change, not an art change, so it is
  not in this class's first pass.

## Rig and sockets

- Rig: MakeHuman `game_engine`, unchanged. No new bones, no new constraint.
- Sockets used: `hand_r` for the staff (as every other class does), `head` for the fillet, root for the
  planted staff.
- `h.edges["r"]` is the staff's root and tip, which the atlas carries per frame.

## Animation set

The ten animations every character has, plus one:

| animation | frames | source | note |
|---|---|---|---|
| `idle` | 16 | `Idle_Loop` | staff held upright, one hand |
| `walk` | 16 | `Walk_Loop` | from the step pass |
| `run` | 16 | `Jog_Fwd_Loop` | from the step pass |
| `brisk` | 16 | blended | from the step pass |
| `attack` | 14 | `Sword_Regular_A` | a long thrust with the staff |
| `attack2` | 16 | `Sword_Regular_B` | a full turn, staff horizontal |
| `attack3` | 18 | `Sword_Regular_C` | an overhead blow, staff over the head |
| `hit` | 4 | `Hit_Chest` | |
| `death` | 10 | `Death01` | |
| `jump` | 1 | `Jump_Loop` | as every class |
| **`slam`** | 18 | `Idle_Loop`, first fifth | new: plant, climb, stand, drive down |

`slam` is the only new clip and it needs a pose function, `plant()`, in `render.py`, in the same shape as
`hold()` and `draw_bow()`: frames 0 to 8 plant the staff and lift the body, 8 to 12 hold still at the top
(the client draws the telegraph here), 12 to 17 drive the staff down and land the body.

## Sprite sheets

- 8 directions, `PX` 112, one row per direction as `pack.py` expects.
- Two characters per gender length pair: `monkey_king_m`, `monkey_king_f` (short staff) and
  `monkey_king_m_long`, `monkey_king_f_long` (long staff).
- Frame 900 and 1000 px, anchors (450, 560) and (500, 640). The long staff is why the frame grows: the tip
  has to stay inside the frame at every direction or `pack.py` prints "clipped".
- Estimated atlas: about 11 animations, 140 frames, 7 to 9 MB each. Four atlases, so about 32 MB in
  `client/assets/characters`, against the 45 MB the eight existing player atlases already take.
- Also needed: four entries in `client/assets/ui/login/layout.json` (`heroes`, with `at` and `blades`) for the
  character screen, and optionally `face_monkey_king_m.png` for the portrait.

## Cost

| step | container runs |
|---|---|
| base set, short, m and f | 4 |
| combo, short, m and f | 4 |
| step, short, m and f | 4 |
| base, combo, step, long, m and f | 12 |
| **total** | **24**, at about 1.2 GB each and the same wall clock as the warrior's six per character |

Order of work, cheapest useful thing first:

1. Short staff, male only, base set. One playable character in the game, no long variant.
2. The `slam` clip and the planted staff, which the acceptance tours need.
3. Female, then the long variants once the reach switch is in the client.

## What the client needs after the art lands

- `client/scripts/sprites.gd:4`: add `monkey_king` to `CLASSES`, and teach `model()` to return
  `_long` when the instance's reach is 4.5 or more.
- `client/scripts/ui/character_screen.gd:9`: a line in `ABOUT` ("A staff that reaches as far as he grows it,
   and copies of himself to swing it.").
- `actor.gd`: hold the current reach, play `slam` on the `mark` frame, tint and place the clone ghosts.
- `fx.gd`: two new kinds, `pillar` (a ring and a falling column) and `clone` (a puff of hair).
- `world.gd`: draw the `mark` circle for the slam, the `stance` staff glow, and the clone ghosts on `clones`.

## The scripts written here

- `tools/characters/human.py`: `pillar()` (the staff, both lengths), `monkey_king()` (the body), and four
  entries in `CHARACTERS`.
- `tools/characters/render.py`: a `pillar` animation set, `plant()` for the slam, the slam clip, a combo for
  the staff, and four entries in `CAST`.
- `tools/characters/render_all.sh` needs no change: it takes character names.

None of it has been run. It uses only the helpers the other characters already use, but the first render will
still need a look at the staff's grip and at whether the planted staff reads at 8 directions.
