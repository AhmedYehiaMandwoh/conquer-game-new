# Wire protocol, version 2

WebSocket text frames at `/ws`, each `{"t": type, "d": payload}`. Go types: `server/internal/protocol`.
Positions are in tiles (floats). Client frames are limited to 4 KB and 20 per second.

| Client sends | Payload | Reply |
|---|---|---|
| `hello` (must be first) | `version` | `welcome` or error `version` |
| `register`, `login` | `username`, `password` | `auth_ok` |
| `resume` | `token` | `auth_ok` or error `session_expired` |
| `char_create` | `name`, `class`, `appearance` | `auth_ok` with the new list |
| `enter` | `character_id` | `world_enter` |
| `move` | `x`, `y` (destination only) | `move` broadcast |
| `attack` | `id` of a monster | the server walks into range and keeps swinging until `move`, death or a new target |
| `spend` | `attribute`: `strength`, `agility`, `vitality` or `spirit` | `stats` |
| `revive` | | after the delay in `game.json`: `spawn` at the city, `stats` |
| `leave_world` | | `auth_ok` |
| `logout` | | `kicked` with code `logout`, token revoked |
| `ping` | anything | `pong` with the same payload |

| Server sends | Payload |
|---|---|
| `auth_ok` | `token`, `characters[]` |
| `world_enter` | `self_id`, `stats`, `map` (whole map file), `entities[]` |
| `spawn` | entity: character fields, `hp`, `max_hp`, `x`, `y`, `speed`, optional `path`; monsters add `monster` and have negative ids. Replaces any entity with the same id |
| `attack` | one swing and its outcome: `id`, `target`, `damage`, `crit`, `hp` left, `ms` until the next swing |
| `die` | `id` |
| `health` | `id`, `hp`, `max_hp`, `level` |
| `level_up` | same as `health` |
| `stats` | the owner's sheet: level, experience, health, mana, attack, defense, crit, points, attributes |
| `xp` | `amount` just earned |
| `move` | `id`, `speed`, `path`; `path[0]` is the authoritative current position |
| `despawn` | `id` |
| `kicked` | `code`, `message`; the server closes next |
| `error` | `code`, `message` (safe to show to players) |

Bump `Version` in `protocol.go` and `VERSION` in `client/scripts/net.gd` together for incompatible changes.
