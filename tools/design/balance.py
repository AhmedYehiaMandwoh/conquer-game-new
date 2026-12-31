"""Compares the five classes over one fight: dps on one target and on three.

Reads server/config/game.json and content.json, so the table follows the config.
Run: python tools/design/balance.py [LEVEL] [SECONDS] [--gear2] [--haste=0.2]
  --gear2   the second set from docs/items_plan.json instead of the shop gear (items not built yet)
  --haste   the Fury Gourd's haste, modelled: attack_ms divided by 1 + haste, skill cooldowns by
         1 + haste * HASTE_ON_COOLDOWNS, the same rule the server applies
Method: every skill is used whenever its cooldown is ready and mana allows, and
an ordinary swing fills the rest. A skill takes the place of a swing, as the
server's burst() does by setting swingAt. Damage uses the server's formula,
power * attack^2 / (attack + defense), without crits or the +-15% spread.
"""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
FLAGS = [a for a in sys.argv[1:] if a.startswith("--")]
GEAR2 = "--gear2" in FLAGS
HASTE = next((float(a.split("=", 1)[1]) for a in FLAGS if a.startswith("--haste")), 0.0)
HASTE_ON_COOLDOWNS = 0.5  # world.cooldownHaste: a blow takes all of a haste, a cooldown half
PLAN = json.loads((root / "docs/items_plan.json").read_text())
game = json.loads((root / "server/config/game.json").read_text())
content = json.loads((root / "server/config/content.json").read_text())
combat = game["combat"]
LEVEL = int(ARGS[0]) if len(ARGS) > 0 else 12
SECONDS = int(ARGS[1]) if len(ARGS) > 1 else 60

# the gear a well-equipped character has at this level (as tools/e2e/seed.sh)
GEAR = ["helmet_plumed", "armor_scale", "boots_wind", "ring_ember", "necklace_jade"]


def gear_of(cls):
    """The best weapon of the class and the rest of the gear, when the level allows."""
    if GEAR2:  # the second set from the plan: its own three pieces, the storm ring and the dragon heart
        out = []
        for name, it in PLAN["items"].items():
            if it["slot"] not in ("helmet", "armor", "boots") or it["level"] > LEVEL:
                continue
            if cls not in it.get("classes", []):
                continue
            if name.endswith("_2"):
                out.append(it)
        for name in ("ring_storm", "necklace_dragon"):
            if PLAN["items"][name]["level"] <= LEVEL:
                out.append(PLAN["items"][name])
        best, atk = None, -1
        for name, it in content["items"].items():
            if it["slot"] != "weapon" or it["level"] > LEVEL:
                continue
            if it.get("classes") and cls not in it["classes"]:
                continue
            if it.get("attack", 0) > atk:
                best, atk = name, it.get("attack", 0)
        if best:
            out.append(content["items"][best])
        return out
    best, atk = None, -1
    for name, it in content["items"].items():
        if it["slot"] != "weapon" or it["level"] > LEVEL:
            continue
        if it.get("classes") and cls not in it["classes"]:
            continue
        if it.get("attack", 0) > atk:
            best, atk = name, it.get("attack", 0)
    out = [content["items"][n] for n in GEAR if content["items"][n]["level"] <= LEVEL]
    if best:
        out.append(content["items"][best])
    return out


def sheet(name, k):
    a = dict(k["attributes"])
    a[k["power"]] += combat["points_per_level"] * (LEVEL - 1)
    up = LEVEL - 1
    gear = gear_of(name)
    atk = k["attack"] + a[k["power"]] * combat["attack_per_power"] + up * combat["level_attack"]
    dfn = k["defense"] + a["vitality"] * combat["defense_per_vitality"] + a["agility"] * combat["defense_per_agility"]
    hp = k["hp"] + int(a["vitality"] * combat["hp_per_vitality"] + up * k["level_hp"])
    mp = k["mp"] + int(a["spirit"] * combat["mp_per_spirit"] + up * k["level_mp"])
    reach = k["range"]
    for it in gear:
        atk += it.get("attack", 0)
        dfn += it.get("defense", 0)
        hp += it.get("hp", 0)
        mp += it.get("mp", 0)
        reach += it.get("reach", 0)
    return atk, dfn, hp, mp, reach


def hit(atk, dfn, power):
    return power * atk * atk / (atk + dfn)


def worth(s, targets):
    """What one cast of a skill is worth: its power on every target it reaches."""
    if s["kind"] in ("sweep", "cleave") or s.get("radius", 0) > 0:
        return s.get("power", 0) * targets
    return s.get("power", 0)


def fight(name, k, targets):
    """Damage one player deals in SECONDS against `targets` dummies of defense 4."""
    atk, dfn, hp, mp, reach = sheet(name, k)
    interval = k["attack_ms"] / 1000.0 / (1 + HASTE)
    skills = {n: s for n, s in content["skills"].items() if s["class"] == name}
    ready = {n: 0.0 for n in skills}
    clone_until, clone_share, clone_count = 0.0, 0.0, 0
    total, t, swing = 0.0, 0.0, 0.0
    mana0 = mp
    while t < SECONDS:
        best = None
        for n, s in skills.items():
            if ready[n] > t or s.get("mp", 0) > mp or s["level"] > LEVEL:
                continue
            if s["kind"] == "cleave" and targets == 1:
                continue  # a player would not sweep a single target
            if s["kind"] in ("buff", "heal") and s.get("count"):
                continue  # cast below, before the swing
            if s["kind"] in ("buff", "heal"):
                continue  # not damage: a buff that only raises attack is ignored
            if best is None or worth(s, targets) > worth(skills[best], targets):
                best = n
        if t >= swing:
            for n, s in skills.items():   # clones are worth casting as soon as they are ready
                if s.get("count") and s["kind"] == "buff" and s["level"] <= LEVEL and ready[n] <= t and s["mp"] <= mp:
                    mp -= s["mp"]
                    ready[n] = t + s["cooldown_s"] / (1 + HASTE * HASTE_ON_COOLDOWNS)
                    clone_until, clone_count, clone_share = t + s["duration_s"], s["count"], s["share"]
            if best:
                s = skills[best]
                mp -= s["mp"]
                ready[best] = t + s["cooldown_s"] / (1 + HASTE * HASTE_ON_COOLDOWNS)
                hits = targets if s.get("radius", 0) > 0 else 1
                if s["kind"] in ("sweep", "cleave"):
                    hits = targets
                share = 1 + (clone_share * clone_count if t < clone_until else 0)
                total += hit(atk, 4, s["power"]) * hits * share
                swing = t + interval
                if s.get("count"):  # a summon: clones strike with him
                    clone_until, clone_count, clone_share = t + s["duration_s"], s["count"], s["share"]
            else:
                share = 1 + (clone_share * clone_count if t < clone_until else 0)
                total += hit(atk, 4, 1) * share
                swing = t + interval
        t += 0.05
    return total, atk, dfn, hp, mana0, reach


def main():
    print(f"level {LEVEL}, {SECONDS}s, target defense 4" + (", second gear set" if GEAR2 else "") +
          (f", haste {HASTE:.0%} modelled" if HASTE else ""))
    print(f"{'class':12s} {'atk':>6s} {'def':>5s} {'hp':>5s} {'mp':>4s} {'reach':>5s} {'1 target':>9s} {'3 targets':>9s}")
    rows = {}
    for name, k in game["classes"].items():
        one = fight(name, k, 1)
        three = fight(name, k, 3)
        rows[name] = one[0]
        print(f"{name:12s} {one[1]:6.0f} {one[2]:5.0f} {one[3]:5d} {one[4]:4d} {one[5]:5.1f} {one[0]:9.0f} {three[0]:9.0f}")
    if "warrior" in rows:
        print("\nrelative to warrior (one target):")
        for name, dmg in rows.items():
            print(f"  {name:12s} {dmg / rows['warrior'] * 100:5.0f}%")


if __name__ == "__main__":
    main()
