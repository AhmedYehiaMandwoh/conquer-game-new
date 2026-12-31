# Co-Solo Trial

An instanced challenge of 3 to 5 minutes for one to three players, entered at Warden Idris beside the portal.

## States

`lobby -> wave1 -> wave2 -> miniboss -> rewards -> return`; any fight can end in `failed -> return`.
A player may leave at any moment. An instance closes when nobody is left in it.

## Data

- `server/config/trial.json`: foes, marks, stages, scaling, time limit, rewards, mentor bonus.
- `Hall` (`hall.go`): waiting groups and running instances by id. `Run` (`run.go`): one instance and its state machine.
- Numbers and health of the foes follow the party's size and average level. The server decides every hit, reward and exit.
- Rewards are saved the moment they are given. What does not fit in the bag is kept and handed over later.
- Losing costs nothing. A lost connection returns the character to the city.

## Where it touches the rest

| Side | Module | Hooks |
|---|---|---|
| Server | `server/internal/trial/` | NPC role `trial`; `network/travel.go`; `world/arena.go`, the only door into a zone |
| Client | `client/scripts/trial/` | `main.gd` forwards `trial*` messages, each new world and the keeper's `dialog` |
| Map | `tools/maps/trial_court.py` | `instance: true` keeps it out of the open world |

## Tempering

Star Iron strengthens the weapon at Smith Garo: nine steps, +4 % attack each (`forge` in `content.json`).

## Tests

`server/internal/trial/trial_test.go` plays whole trials in artificial time; `server/internal/network/trial_test.go`
runs one with two sockets. In the client: `--tour=trial:solo`, `trial:fail`, `trial:lead` with `trial:join`.
