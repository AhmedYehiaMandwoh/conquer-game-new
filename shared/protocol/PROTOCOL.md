# Wire protocol, version 6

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
| `run` | `on`: the running key is held | `move` broadcast with the new speed when on the way |
| `attack` | `id` of a monster | the server walks into range and keeps swinging until `move`, death or a new target |
| `jump` | `x`, `y` | `jump` broadcast; the server shortens the leap to `jump_range`, stops it short of walls, stalls and halls, and lands it only where a body fits |
| `cast` | `skill`, `target` (0: none) | walks into range, then `skill` broadcast and `cooldown` |
| `talk` | `id` of a townsperson | walks there, then `dialog` |
| `pickup` | `id` of a drop | walks there, then `got` |
| `use` | `slot` in the bag | drinks a potion, eats a food, drinks a gourd or wears gear |
| `unequip` | `gear`: `weapon`, `helmet`, `armor`, `necklace`, `ring` or `boots` | `bag`, `stats` |
| `swap` | `from`, `to` | `bag` |
| `discard` | `slot` | the item falls to the ground |
| `buy`, `sell` | `npc`, `item` or `slot`, `n` | `traded`, `bag` |
| `quest_accept`, `quest_finish` | `id`, next to the quest giver | `quests` |
| `chat` | `channel`: `world`, `guild` or `party`, `text` | `chat` |
| `guild` | `action`: `info`, `create`, `invite`, `accept`, `decline`, `leave` or `kick`, and `name` | `guild_info` |
| `party` | `action`: `info`, `create`, `invite`, `accept`, `decline`, `leave`, `kick` or `promote`, and `name` of the player invited, kicked or promoted | `party`, or `party_invite` on the player invited |
| `trial` | `action`: `board`, `solo`, `create`, `join` (with the group `id`), `leave`, `start`, `retry` or `home` | `trial_board`, or `world_enter` of the arena or the city |
| `temper` | `npc`: a smith | `tempered`, `bag`, `stats` |
| `spend` | `attribute`: `strength`, `agility`, `vitality` or `spirit` | `stats` |
| `revive` | | after the delay in `game.json`: `spawn` at the city, `stats` |
| `leave_world` | | `auth_ok` |
| `logout` | | `kicked` with code `logout`, token revoked |
| `ping` | anything | `pong` with the same payload |

| Server sends | Payload |
|---|---|
| `auth_ok` | `token`, `characters[]` |
| `world_enter` | `self_id`, `stats`, `map` (without spawn data), `entities[]`, `drops[]`, `bag`, `quests`, `catalog` (`items`, `skills`, `quests`, `rules`) |
| `spawn` | entity: character fields, `hp`, `max_hp`, `x`, `y`, `speed`, optional `path`; players add `gait` (`walk`, `run`, `jump`), `air_ms` and `height` while leaping, `helm`, `guild` and `reach` (tiles their weapon reaches), monsters `monster` and `boss`, townspeople `npc`; only players have positive ids. Replaces any entity with the same id |
| `attack` | one swing and its outcome: `id`, `target`, `damage`, `crit`, `hp` left, `ms` until the next swing |
| `jump` | `id`, `from`, `to`, `ms` in the air, `height` in pixels at the top of the arc |
| `skill` | `id`, `skill`, `target`, `at`, optional `leap`, `hits[]` (`id`, `damage`, `crit`, `hp`), `ms` |
| `stamina` | the owner's breath: `value`, `max`, `spent` (walks until it recovers). Not sent while disabled in `game.json` |
| `cooldown` | `skill` (`potion` for potions), `ms` |
| `buffs` | the owner's running effects: `[{skill, ms}]`, or `[{item, ms}]` for a food or a gourd |
| `stance` | how far that player's weapon reaches now: `id`, `reach` in tiles. Sent when it changes |
| `clones` | the copies striking with that player: `id`, `n`, `ms` left. Sent when the number changes |
| `copy` | one copy's blow, a stagger after the player's own: `id` (the player), `by` (the copy), `target`, `damage`, `hp` left. The copies feed his share of the kill |
| `strike` | the rest of a run of blows from one cast: `id` (the player), `skill`, `round` and `of`, `hits` (each `id`, `damage`, optional `crit`, `hp` left). The first round rides the `skill` frame; every round after it is one of these, `strikeGap` apart, and the whole run's damage is the skill's power once |
| `mark` | a blow that has not landed yet: `id`, `by`, `kind` (`circle`), `at`, `radius`, `ms` until it lands. `ms` 0 takes the warning away, which is how a cancelled wind-up is told |
| `drop`, `drop_gone`, `got` | something on the ground: `id`, `item` or `gold`, `n`, `x`, `y`, `owner` |
| `bag` | `gold`, `slots[]`, `gear` |
| `traded` | `item`, `n` (negative when sold), `gold` |
| `look` | `id`, `helm`, `guild` when someone's appearance changes |
| `dialog` | `id`, `lines[]`, `shop[]`, `forge` when the merchant tempers weapons |
| `tempered` | `level` of the weapon |
| `trial_board` | `minutes`, `party`, `level`, expected `gold`, `xp`, `items`, `groups[]`, `mine` |
| `trial` | the running trial: `run`, `state`, `title`, `hint`, `left`, `total`, `limit_ms`, `wait_ms`, `party[]`, `boss`, `phase`. Sent when something changes |
| `trial_mark` | a coming blow: `id`, `by`, `kind` (`circle`, `cone`, `rush`), `at`, `dir`, `radius`, `ms` until it lands |
| `trial_blow`, `trial_calm`, `trial_roar` | the mark landed (`id`, `by`, `hits[]`); it was cancelled; the boss entered its second phase |
| `trial_over` | the result: `won`, `solo`, `text`, `seconds`, `falls`, `flawless`, `gold`, `xp`, `items`, `mentor` |
| `quests`, `quest_done` | `active` (kills per quest), `done[]` |
| `chat` | `channel` (`world`, `guild`, `party`, `system`), `from`, `text` |
| `guild_info`, `guild_invite` | the member list; `guild`, `from` |
| `party` | `id`, `max` (players a party takes), `leader` (the receiver leads it), `members[]` (`id`, `name`, `level`, `leader`); no members when the player is in no party |
| `party_invite` | `party` id, `from` |
| `die` | `id` |
| `health` | `id`, `hp`, `max_hp`, `level` |
| `level_up` | same as `health` |
| `stats` | the owner's sheet: level, experience, health, mana, attack, defense, crit, points, attributes |
| `xp` | `amount` just earned |
| `move` | `id`, `speed`, `gait` (players), `path`; `path[0]` is the authoritative current position |
| `despawn` | `id` |
| `kicked` | `code`, `message`; the server closes next |
| `error` | `code`, `message` (safe to show to players) |

Bump `Version` in `protocol.go` and `VERSION` in `client/scripts/net.gd` together for incompatible changes.

## Parties

A party is a live group of up to `party.max` players (`server/config/game.json`), one of them its leader.
Only the leader invites, kicks, promotes and starts the trial for the whole party.
A party is kept in memory, not in PostgreSQL: it starts when a player creates one and ends when the
last member leaves, so no part of it outlives the sessions in it. Leaving the world leaves the party,
which is how a member who disconnects drops out of it, and a party crosses maps and the trial's
entrance and exit untouched because it is held by character, not by zone.
