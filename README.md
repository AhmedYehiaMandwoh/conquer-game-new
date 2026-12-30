# Twin Realms

An original online isometric MMORPG for Windows. Working title.

**Status: Milestone 1.** Accounts, character creation (4 classes), Twin City, click-to-move and real-time multiplayer work. There is no combat, monsters, items, quests or chat yet. See `docs/ROADMAP.md`.

## Play

1. Start the server (needs only Docker): `docker compose -f deployment/docker-compose.yml up -d --build`
2. Run `builds/windows/TwinRealms.exe`, register, create a character, click to walk.

First time only: copy `deployment/.env.example` to `deployment/.env` and set `DB_PASSWORD`.

**Second PC on the same network:** set `BIND_ADDR=0.0.0.0` in `deployment/.env`, run step 1 again, allow TCP port 7777 through the firewall, and copy `builds/windows` to the other PC with the server's address in `server.cfg`. Use trusted networks only: traffic is not encrypted.

## Develop

Everything runs in containers; Go and Godot are not installed on the PC.

```sh
docker build -t mmorpg-godot:4.8 deployment/godot
docker run --rm -v "$PWD:/work" mmorpg-godot:4.8 sh /work/tools/build_windows.sh release
docker run --rm --network mmorpg_default -v "$PWD:/work" mmorpg-godot:4.8 sh /work/tools/e2e/two_clients.sh ws://server:7777/ws /work/builds/e2e
python tools/art/build_assets.py   # regenerate art (Pillow, NumPy)
```

Server tests need PostgreSQL in `TEST_DATABASE_URL`; `.github/workflows/build.yml` shows the full sequence.
