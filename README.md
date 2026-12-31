# Twin Realms

An original online isometric MMORPG for Windows. Working title.

**Status: 0.4.0, milestone 4 under way.** Accounts, up to four characters each, all four classes (man or woman), Twin City and the fields around it, walking, running (Shift), Ctrl-click jumps, real-time multiplayer, beasts, three-blow combos, 24 skills, items, equipment, shops, quests, chat, guilds, a full map, the Co-Solo Trial, weapon tempering, music and sound work. Parties, friends, more maps and the installer are still to come. See `docs/ROADMAP.md`.

## Play

1. Start the server (needs only Docker): `docker compose -f deployment/docker-compose.yml up -d --build`
2. Run `builds/windows/TwinRealms.exe`, register, create a character, click the ground to walk and a monster to fight. `C` opens the character sheet.

First time only: copy `deployment/.env.example` to `deployment/.env` and set `DB_PASSWORD`.

**Second PC on the same network:** set `BIND_ADDR=0.0.0.0` in `deployment/.env`, run step 1 again, allow TCP port 7777 through the firewall, and copy `builds/windows` to the other PC with the server's address in `server.cfg`. Use trusted networks only: traffic is not encrypted.

## Develop

Everything runs in containers; Go and Godot are not installed on the PC.

```sh
docker build -t mmorpg-godot:4.8 deployment/godot
docker run --rm -v "$PWD:/work" mmorpg-godot:4.8 sh /work/tools/build_windows.sh release
bash tools/e2e/stack.sh up      # throwaway server and database
docker run --rm --network tr-e2e -v "$PWD:/work" mmorpg-godot:4.8 sh /work/tools/e2e/two_clients.sh ws://tr-e2e-server:7777/ws /work/builds/tests/NEW_FOLDER
# play one client with real clicks: play, move, skills, combo or hunt:MONSTER (seed.sh makes the levelled sk_CLASS accounts)
docker run --rm --network tr-e2e -v "$PWD:/work" mmorpg-godot:4.8 sh /work/tools/e2e/tour.sh ws://tr-e2e-server:7777/ws /work/builds/tests/NEW_FOLDER play warrior 0
bash tools/e2e/stack.sh down
```

Art is modelled and rendered in Blender, also in a container (NVIDIA GPU recommended):

```sh
docker build -t mmorpg-blender:5.3 deployment/blender
docker run --rm -v mmorpg-assets:/assets -v "$PWD:/work" mmorpg-godot:4.8 sh -c "sh /work/tools/characters/fetch_assets.sh; sh /work/tools/environment/fetch_textures.sh"
bash tools/characters/render_all.sh warrior_m && python tools/characters/pack.py warrior_m
ANIMS=combo bash tools/characters/render_all.sh warrior_m && bash tools/characters/finish_combo.sh warrior_m && python tools/characters/pack.py warrior_m   # the three attacks
bash tools/environment/build.sh objects && bash tools/environment/build.sh ground twin_city && python tools/environment/pack.py twin_city
```

Server tests need PostgreSQL in `TEST_DATABASE_URL`; `.github/workflows/build.yml` shows the full sequence.

Third-party material and licences: `docs/CREDITS.md`.
