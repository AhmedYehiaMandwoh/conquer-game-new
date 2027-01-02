# Project rules (short on purpose: this is read at the start of every session)

An original battle royale with martial heroes for Windows. Godot 4.8 in 3D (`prototype3d/`), Go server (`server/`), PostgreSQL. Work branch: `last-banner-3d`.

- Answer Ahmed in short, simple Egyptian Arabic. The game's interface is English.
- Nothing is installed on his computer: everything runs in Docker. Never ask him to open an editor.
- He sees pictures before anything is built. The HUD and the places of things in the city are approved: do not move them.
- Everything is our own or CC0. Write the source of any new asset in `docs/RIGHTS.md` first. Take no names, maps or art from other games. No paid tools.
- Everyone starts a match equal; shops sell looks only; strength comes from loot and upgrades inside the match. The server decides.
- Say a thing works only after running its check.
- Never commit `deployment/.env`, `builds/` or `prototype3d/ref/`. Never delete from `main` without asking him.
- Do not touch the containers `mmorpg-server-1` and `mmorpg-db-1`. New builds go to `builds/city3d_new/`.
- One heavy render at a time. Before one, look at `docker ps` and `tasklist | grep -i twin` (his game may be open).

Read only what the task needs:
| Task | File |
|---|---|
| What the game is | `docs/BATTLE_ROYALE.md`, section 0 |
| Who builds what | `docs/LAST_BANNER_3D.md` |
| The hero | `prototype3d/HERO.md`, `prototype3d/tools/hero3/`, pictures `tools/hero3_look.py`, `tools/hero_shots.sh` |
| Fighting | `prototype3d/dodge.gd`, numbers in `prototype3d/data/dodge.json`. No blocking in this game, only getting out of the way |
| War map | `docs/WAR_MAP.md`, `prototype3d/tools/war_map2.py` |
| Rights | `docs/RIGHTS.md` |
| Run Blender | `prototype3d/tools/run_bl.sh NAME SCRIPT ARGS` |
| Check the game | `prototype3d/check.gd`: `--walk`, `--play`, `--hero`, `--dodge`, `--bench`; all of them with `tools/all.sh`. City to war map and back: `tools/trip.sh` |

To spend less: look at one joined sheet of pictures instead of many, print only the lines of a log that matter, and start a new session for a new big task.
