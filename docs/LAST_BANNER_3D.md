# Last Banner in 3D: who builds what

Branch: `last-banner-3d`. Ahmed's vision is section 0 of `docs/BATTLE_ROYALE.md`; where the older text disagrees, section 0 wins.

## Where things stand

- `prototype3d/` is a Godot 4.8 project: Twin City in 3D, third person. It has no network. `ui/net.gd` answers in the server's place (buy, sell, temper, use, equip, cast, hit) with numbers copied into `data/game.json`. It exists for the trial only and must not reach players.
- The HUD and windows in `prototype3d/ui/` come from `client/` and keep its message names where they could.
- `feat/last-banner-account-separation` already separates the account from the match on the server.
- `client/` (2D) is no longer developed. Nothing is deleted from `main` until Ahmed says so.

## Instinct

1. Merge `feat/last-banner-account-separation` into `last-banner-3d`.
2. Real connection for the 3D client: login, character, and `prototype3d/ui/net.gd` replaced by the real protocol. The server decides; the client only asks.
3. Movement in 3D on the server: height, jump, walk, run, crouch, prone, with speed checks. Today's speeds are in `main.gd`: walk 2.4, run 6.2, sneak 1.7, crawl 0.9 tiles a second.
4. Players see each other in the city: position, height, facing, stance, current move.
5. The waiting count, sent by the server: 1 to 100 on everybody's screen, then everyone moves to the match. The client plays the sound of the last 10.
6. The match: players hit players, kill count, last one standing, the circle, drops, loot tables with helmet and armour levels 1 to 3, weapon upgrade places.
7. Tests and CI for all of it.

## Claude

Map, houses with doors and stairs, the flying ship, characters, moves, icons, pictures, `main.gd`, `hero.gd`, `feet.gd`, builds.

## Shared files

`prototype3d/ui/` and `prototype3d/main.gd` are touched by both. Say so in the relay before changing one of them, and keep each change small. The places of the HUD and of everything in the city are approved and stay as they are.

## Decided by Ahmed, 1 January 2027

Everybody starts a match from zero and equal. The city's shops sell looks only: nothing bought, worn, tempered or levelled in the city changes any number inside a match. Strength comes only from loot and the upgrade places on the map. The server enforces this when it makes the match's copy of the character.

The traders in `prototype3d` still sell items with attack and defence, and the smith still tempers: that is left from the old game and has to become looks.

## Waiting for Ahmed's word (do not build yet)

- What starts the count, and how many players a match holds: the written design starts at 20, he speaks of 100.
