# The Monkey King: the art

`docs/MONKEY_KING.md` is the design; this file says how the class was drawn and what the client can rely on.
Everything is built by code in `tools/characters` and `tools/ui`; the look is our own.

## The figure

Built by `monkey_king()` in `tools/characters/human.py`, on a MakeHuman body.

- **Face:** one sculpted surface (brow ridge, sockets, cheekbones, muzzle), bare skin blending into fur, amber eyes,
  thousands of fur strands combed back over the skull and out at the cheeks. The man is russet, the woman silver.
- **Crown:** gold fillet with a red stone, a small crown and two long red plumes.
- **Armour:** lamellar plates over the chest and shoulders, bracers, greaves, tiger skirt, knotted yellow sash, red scarf and cape, a tail.
- **Staff:** black iron with carved gold ends. Two veins of fire wind around it and shine in the picture itself.
  `edges` carries its root and tip, so the client can hang fire on it exactly as on the warrior's glaive.

## The four atlases

| atlas | staff | used when |
|---|---|---|
| `monkey_king_m`, `monkey_king_f` | about 2.2 m | reach below 4.5 |
| `monkey_king_m_long`, `monkey_king_f_long` | about 2.8 m | reach 4.5 and up |

Eight directions, row 0 faces the camera, clockwise.

| animation | frames | note |
|---|---|---|
| `idle` | 14 | low stance, staff across the shoulder |
| `walk`, `brisk`, `run` | 16 each | staff on the shoulder |
| `attack`, `attack2`, `attack3` | 14, 16, 18 | long strike, full spin, leaping blow; `hit` in each |
| `look` | 12, once in 2.2 s | a hand over the brow, looking left and right |
| `sweep` | 14, 0.6 s, `hit` 0.5 | one level swing from far right to far left, over everyone in front |
| `slam_windup` | 12 | climbs the planted staff and stands on its tip; stretched over the warning |
| `slam` | 9, 0.45 s, `hit` 0.75 | drops and strikes; starts 0.3375 s before the damage |
| `jump` | 12 | crouch, push, tucked flight, landing; the client spreads it over the time in the air |
| `hit`, `death` | 4, 10 | |

In `slam_windup` the staff stands on the ground, so there `edges` follows the planted staff; everywhere else it
follows the one in the hand.

## Making it again

```
ANIMS="" JOBS=3 tools/characters/render_all.sh monkey_king_m      # also ANIMS=combo and ANIMS=step
python tools/characters/pack.py monkey_king_m
python tools/characters/check.py monkey_king_m                    # names, cells, edges, seconds and hit
```

The leaps are reined in with `roots.json` (`render.py -- NAME OUT DIRS roots`). Skill icons come from
`tools/ui/skills.py` and `skin.py`, staffs and the party icon from `tools/ui/icons.py`, portraits and the
selection figures from `tools/environment/title.py` and `tools/ui/login.py`.
