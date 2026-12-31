# Launcher and patches: plan

Agreed with Ahmed on 31 December 2026. **Work starts after the next build**, and it must be finished before the game
goes to anyone else. Nothing here is built yet. Instinct owns the code; Claude draws the launcher's screen and icon.

## What the player gets

1. He opens the launcher. It asks whether there is something new and shows the news of the version.
2. It downloads only what changed, with a progress bar, checks it, and the Play button lights up.
3. While he plays, a notice tells him when the server will close for an update.
4. After the update the server asks for the new version, and the launcher brings it.

## Where we are

- One `TwinRealms.exe` of about 600 MB holds everything, so any change is a full download.
- The engine alone is 105 MB. Almost all the rest is character art, 21 to 70 MB a figure once imported.
- `protocol.Version` already refuses a client that cannot talk to the server. It says nothing about a client that can
  talk but has old art or an old screen.
- Numbers (prices, items, skills, monsters) live in `server/config` and need no download.

## Step 0: prove the packs first

Everything below rests on this, so try it in a small export before building on it.

- Turn `embed_pck` off: Godot loads the `TwinRealms.pck` that lies beside the executable by itself.
- Keep code, scenes and settings in that pack, and move the art into packs of its own.
- The first autoload, `Packs`, mounts the art packs with `ProjectSettings.load_resource_pack()` before `Net`, `Sound` or
  any scene loads. What is loaded before a pack is mounted keeps its old version, so nothing may `preload` art earlier.
- Do not rely on `--main-pack` in a release build without testing it.
- Godot 4.8 also has `--export-patch`. It is not needed when whole small packs are replaced; keep it as a second choice.

If step 0 fails, stop and write down why before choosing another way.

### Step 0 result, 31 December

Proven. `TwinRealms.exe` now holds only the engine, `TwinRealms.pck` holds code, scenes and shaders (230 KB), and the art is
exported to `data/char_<class>.pck`, `beasts.pck`, `world.pck`, `ui.pck` and `audio.pck`. The first autoload, `Packs`, mounts them before
`Sound` lists the sounds and before any scene asks for a picture. The `packs` workflow builds all of it in the Godot image and
then starts the game from the packs, failing on any picture it cannot find.

What was shown: the game starts from the split packs, and replacing `data/ui.pck` on its own changes the sign-in screen.
What was not: the Windows executable has not been launched on a Windows PC.

**One pack per class, by name prefix, with no file moved.** `tools/pack_lists.py` reads
`client/assets/characters`, gives every sprite to `char_warrior`, `char_archer`, `char_mage`, `char_assassin` or
`char_monkey_king` by its prefix, and puts the monsters and townsfolk in `beasts.pck`. It writes those file lists into
`export_presets.cfg`, so the presets cannot drift from the art. If a file under `assets/characters` belongs to no pack,
or is named like a class sprite for a class that does not exist, or has no manifest beside it, the build fails and names
it: a sprite that ships in no pack is a missing picture nobody notices until a player sees it.

## Files on the player's disk

| file | holds | changes |
|---|---|---|
| `Launcher.exe` | the launcher | rarely |
| `TwinRealms.exe` | the engine | only with a new Godot |
| `TwinRealms.pck` | code, scenes, settings | nearly every update |
| `data/char_<class>.pck` | one class, all its figures | when that class is redrawn |
| `data/beasts.pck`, `town.pck`, `world.pck`, `ui.pck`, `audio.pck` | the rest of the art | now and then |
| `server.cfg` | the server's address | never overwritten |
| `installed.json` | version and hash of every file | by the launcher |

A change to one class then costs that class, and a change to code costs a few megabytes.

## The manifest

One `manifest.json` for each channel (`live`, `test`), beside the packs, over HTTPS:

```json
{
 "build": 51,
 "version": "0.5.1",
 "protocol": 7,
 "notes": ["The jump is higher"],
 "files": [{"path": "data/char_monkey_king.pck", "size": 48211034, "sha256": "...", "url": "51/char_monkey_king.pck.zst"}]
}
```

- `build` only ever grows. The launcher refuses a manifest older than what is installed, unless it is a signed rollback.
- Files live under their build number and are never changed after publishing.
- `manifest.json.sig` is an Ed25519 signature. The public key is inside the launcher. **The private key is never in the
  repository**, which is public: it is a secret of the release workflow.

## The launcher

- Compare `installed.json` with the manifest, and download only files whose hash differs.
- Download to `staging/`, resume after a break, check size and SHA-256, and only then move into place.
- Moving is all or nothing: keep the old files until the new ones are in, and put them back if anything fails.
- Refuse any path that is absolute or contains `..`, and any file the manifest does not list.
- Refuse to patch while the game is running; offer to close it.
- **Repair** checks every file again and fetches the broken ones.
- No connection: say so, and still allow playing if the server accepts the installed build.
- It updates itself first: download the new one, start it, let it replace the old.
- It never asks for administrator rights, so the game installs into the player's own folder. It never sees a password.

## The launcher's art

In `launcher/art`, drawn by `python tools/ui/launcher.py`. Every picture exists at 1x and `@2x`; use `@2x` when Windows
scales the screen by more than 100%.

- The window is 1120 x 680, without a system frame. `layout.json` has the place of every part as `[x, y, width, height]`,
  the colours and the font sizes. `drag` is the strip that moves the window.
- `window` already contains the figure, the name of the game, the news panel and the lower bar. All other words are live
  text; Segoe UI is what the previews use, Palatino bold for the Play button.
- Buttons `play`, `small`, `close`, `minimise` come as normal, `_hover`, `_down` and `_off`.
- Progress: draw `bar`, then `fill` cut (not squeezed) to the share reached, then `tip` centred on its end. `fill_bad` is for
  a failure.
- `launcher.ico` holds nine sizes from 16 to 256; the small ones are drawn with fewer details. `icon.png` is 512 px.
- The news panel shows a heading and one line for each item, four at most, so `notes` in the manifest is better as
  `[{"title": "...", "text": "..."}]`.

| state | status, colour | bar | button |
|---|---|---|---|
| looking for news | Checking for updates, `text` | empty | `_off`, CHECKING |
| new files | Downloading the Monkey King, 62%, `text` | share, `tip` | `_off`, UPDATING |
| checking files | Checking files, `text` | share, `tip` | `_off`, CHECKING |
| ready | Everything is up to date, `good` | full | PLAY |
| no connection | No connection to the update server, `bad` | empty | PLAY, if a build is installed |
| damaged download | what failed and what to do, `bad` | `fill_bad` | small button says Repair |
| game open | Close the game to update, `text` | empty | `_off`, UPDATING |

`play` texts of six letters or more use the size `play_long`.

## The server

- `hello` also carries `build`. `game.json` gets `min_build`; an older client gets a clear "open the launcher" message,
  which the client shows with a button. This stands beside `protocol.Version` and does not replace it.
- An admin command starts a countdown: notices at 10, 5 and 1 minutes and at 10 seconds on the system channel, no new
  trials in the last 5 minutes, then the present clean shutdown that saves everyone. It can be cancelled.
- After the restart the client reconnects by itself, as it does today.

## Releasing

Order matters: **publish the files, publish the manifest, count down, restart the server.** Otherwise players meet a
server they cannot get a client for.

- A manually started workflow builds the packs, hashes, compresses, signs and uploads. Two builds of the same commit
  should give the same hashes, or every update becomes a full download; check this early.
- Back up the database before the restart. A database change must also work with the previous server, for the way back.
- `test` gets every build first. `live` gets the same files, not a new build.

## Order of work

| # | piece | who | done when |
|---|---|---|---|
| 0 | Packs beside the executable | Instinct | the exported game runs from split packs and one replaced pack shows |
| 1 | `build` and `min_build`, the message in the client | Instinct | an old build is refused with the right words |
| 2 | Countdown and notices | Instinct | a player in the world sees every notice and comes back after the restart |
| 3 | Release workflow and signed manifest | Instinct | a build is published to `test` |
| 4 | Launcher: check, download, verify, swap, repair | Instinct | the tests below pass |
| 5 | Launcher screen and icon | Claude | the art is on `main` |
| 6 | First install (small installer or zip) | Instinct | works on a Windows PC that never had the game |

## Tests that must pass

1. From build N to N+1 with one class changed: only that pack and the code pack are downloaded.
2. The connection is cut half way: the next start resumes, and the old game still runs.
3. One byte of a download is altered: it is refused and the old game still runs.
4. The manifest is altered, or its signature is wrong: nothing is installed.
5. An older manifest is offered: it is refused.
6. The disk is full, or the game is open: a clear message, nothing broken.
7. Three builds are skipped at once: one download, right result.
8. A deleted pack comes back through Repair.

## Ahmed decides, before step 3

- **Where the files live.** GitHub Releases costs nothing and fits what we have, but the repository is public, so anyone
  could download the game. A storage service of his own is private and costs a little. Recommended: GitHub Releases while
  testing with friends, storage of his own before a public opening.
- **Code signing.** Without a certificate Windows warns about an unknown publisher. It costs money every year and is not
  needed for a test among friends.
