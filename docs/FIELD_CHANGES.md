# No more boars, blood on the ground, and zoom

Ahmed asked for these after playing on 31 December 2026. The art is on `main`; the rest is server and client work.

## 1. The boar leaves the game completely

"No pig anywhere." Two new creatures take its places. Both have `idle`, `walk`, `attack` and `death` in eight directions.

| new | look | stands in for |
|---|---|---|
| `moon_fox`, Moon Fox | silver white, three tails with blue tips, blue eyes | `thorn_boar` in the fields |
| `shadow_panther`, Shadow Panther | ink black, ember eyes | the trial's `boar` in wave 1 |

The numbers stay as they are, so the balance and the trial's timing do not move. What has to change:

| where | now | becomes |
|---|---|---|
| `server/config/game.json` | `thorn_boar`, "Thorn Boar" | `moon_fox`, "Moon Fox" |
| `shared/maps/twin_city.json`, `tools/maps/twin_city.py` | `thorn_boar`, two spawns | `moon_fox` |
| `server/config/content.json`, quest | `boar_trouble`, monster `thorn_boar` | `fox_trouble`, monster `moon_fox` |
| its text | "Boars are digging up the fields..." | "Moon foxes slip in at night and strip the fields beyond the south gate. Drive off six of them." |
| the guard's line | "Boars and wolves roam south of the gate." | "Moon foxes and wolves roam south of the gate." |
| `server/config/trial.json` | foe `boar`, "Court Boar", look `thorn_boar` | foe `panther`, "Court Panther", look `shadow_panther` |
| `client/scripts/world.gd`, `_growl` | `"thorn_boar": "boar"` | `"moon_fox": "fox", "shadow_panther": "panther"` |
| the server's tests | `thorn_boar`, `boar` | the new names |

- Quest progress is saved with characters, and Ahmed's may be in the middle of `boar_trouble`. Carry the old id over to the new one
  when a character is loaded; nobody should lose progress or be able to take the reward twice.
- Delete last, when nothing names them: `thorn_boar.json`, `thorn_boar.webp`, `boar_1..3.ogg` and their `.import` files. Then
  run `tools/pack_lists.py`.
- A test should fail if "boar" or "thorn_boar" appears in any config, map or client text again.

## 2. Blood where something falls

`client/assets/world/blood_1.png` to `blood_4.png`, 480 x 240, already in the camera's perspective: do not squash them.

- Only for creatures that bleed: not for `training_dummy`.
- It appears under the body when the `death` animation is about 60% through, growing from 55% to full size in 0.5 s.
- Pick one of the four at random and mirror it at random. Scale it with the creature: `half / 80` from its manifest.
- It lies on the ground, below every actor, drop and shadow (`add_below`, as the slam's mark).
- It stays 12 s after the body is gone, then fades over 3 s. Keep 30 at most; the oldest goes first.
- It is drawn by the client alone; the server sends nothing new.

## 3. Zoom

- The mouse wheel zooms: up is closer. `+` and `-` do the same, and `Home` goes back to normal.
- From 0.7 to 1.6, ten percent a step, gliding for about 0.15 s. It keeps the character in the middle.
- The wheel over a window or the chat scrolls that window and does not zoom.
- Remember the choice in `user://settings.cfg`.
- `_stream()` counts the ground it needs from the size of the view: divide `get_viewport_rect().size` by the zoom, or black
  edges appear when he zooms out. Holding a button to walk, and the pointer over foes, must be right at every zoom.
- The interface keeps its size.

## 4. Still open: one click must jump

Sent before and not on `main` yet at `541d68f`:

- `Jump()` drops a request made in the air or before `jumpAt`. Keep the newest one and carry it out as soon as it is allowed.
  Death, a change of map, or a new order to walk or fight forgets it.
- `jump_cooldown_s` from 0.3 to 0.1.
- `request_jump` draws the same marker as `request_move`, at once. It moves to the real landing point when the server
  answers and stays until he lands. Red when nobody can land there.
- Ctrl + click always jumps, also over a foe: test for Ctrl before testing for a foe.
