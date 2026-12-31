# Architecture

One Go process (authentication + world), one PostgreSQL, one Godot client. No microservices.

| Part | Where |
|---|---|
| Client | `client/` (Godot 4.8, GDScript) |
| Authentication | `server/internal/auth` rules and hashing, `network/session.go` flow |
| World | `server/internal/world` |
| Networking | `server/internal/network` |
| Database + migrations | `server/internal/database` |
| Shared data and protocol | `shared/` |
| Characters: models, motion, rendering | `tools/characters` |
| City: models, ground, textures | `tools/environment` |
| Build and deployment | `deployment/`, `tools/build_windows.sh`, `.github/workflows` |

## Decisions

- **Movement**: the client sends only a destination. The server finds the route, sets the speed, and broadcasts the path. Clients replay it, so a modified client cannot speed up or teleport.
- **Zones**: each map is one goroutine that owns its players, so there are no locks in game logic. Broadcasts currently reach the whole map; interest areas are needed before large crowds.
- **Maps are data**: the server sends the map file on entry. A map that reuses existing tiles and objects needs no client rebuild. Object footprints for collision live in `shared/data/objects.json`.
- **Parties are live only**: a party is a group of players who are online together, so it lives in memory
  and in no table. It is held by character, which is why it crosses maps and the trial untouched, and it
  drops a member when their session ends.
- **One session per account**: a new sign-in waits for the old session to save and leave.
- **Passwords**: Argon2id. Session tokens are random and stored only as hashes.
- **Art**: real 3D models (MakeHuman bodies, coded armour and buildings) are rendered in Blender to 8-direction sprites and painted ground, like classic isometric MMORPGs. The game stays 2D and light, while light, shadow and proportions are real. Renders land in `builds/`, packed atlases in `client/assets/`.
- **Depth**: wide objects are cut into 64 px strips, each sorted by its own ground line, so people pass correctly around long or large buildings.
- **Combat**: the client only names a target. The server walks, checks reach, times swings, rolls damage and awards experience by share of damage dealt. Clients show a blow when the swing animation lands.
- **Fallen players** are stored as revived, so disconnecting never leaves a dead character behind.
- **Tunable values**: `server/config/game.json`.

## Known limits

- `ws://` is unencrypted. Before opening the server to the internet, put a TLS proxy in front and use a `wss://` address in `server.cfg`. The auth limiter will then need the proxy's forwarded client address.
- The Windows executable is not code-signed, so SmartScreen may warn on other PCs.
