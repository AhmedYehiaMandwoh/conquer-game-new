# Wire protocol, version 1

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
| `leave_world` | | `auth_ok` |
| `logout` | | `kicked` with code `logout`, token revoked |
| `ping` | anything | `pong` with the same payload |

| Server sends | Payload |
|---|---|
| `auth_ok` | `token`, `characters[]` |
| `world_enter` | `self_id`, `hp`, `mp`, `map` (whole map file), `entities[]` |
| `spawn` | entity: character fields, `x`, `y`, `speed`, optional `path` |
| `move` | `id`, `speed`, `path`; `path[0]` is the authoritative current position |
| `despawn` | `id` |
| `kicked` | `code`, `message`; the server closes next |
| `error` | `code`, `message` (safe to show to players) |

Bump `Version` in `protocol.go` and `VERSION` in `client/scripts/net.gd` together for incompatible changes.
