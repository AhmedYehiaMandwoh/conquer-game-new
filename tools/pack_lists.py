#!/usr/bin/env python3
"""Writes the character art-pack presets from the files in client/assets/characters.

The split is by name prefix, so no file moves. Every sprite must land in exactly one pack: one that
ships in none is a missing picture nobody notices until a player sees it, so this fails instead of
dropping it. The lists live in export_presets.cfg only because Godot reads them from there.

  python3 tools/pack_lists.py            rewrites the presets
  python3 tools/pack_lists.py --json     also prints what each pack holds, for the build log
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLIENT = ROOT / "client"
ART = CLIENT / "assets" / "characters"
CFG = CLIENT / "export_presets.cfg"
PACKS_GD = CLIENT / "scripts" / "packs.gd"
CLASSES = ["warrior", "archer", "mage", "assassin", "monkey_king"]
BEASTS = "beasts"


def fail(why, items=()):
    print("FAIL: " + why)
    for i in items:
        print("    " + i)
    sys.exit(1)


def classify():
    """Every sprite and manifest under assets/characters, and the pack it belongs to."""
    packs = {name: [] for name in CLASSES + [BEASTS]}
    stray = []
    for path in sorted(ART.iterdir()):
        if path.is_dir():
            stray.append("%s/ is a folder, and a pack holds files" % path.name)
            continue
        if path.suffix == ".import":
            continue
        if path.suffix not in (".webp", ".json"):
            stray.append("%s is neither a sprite nor a manifest" % path.name)
            continue
        twin = path.with_suffix(".json" if path.suffix == ".webp" else ".webp")
        if not twin.exists():
            stray.append("%s has no %s beside it" % (path.name, twin.name))
            continue
        stem = path.stem
        owner = next((c for c in CLASSES if stem == c or stem.startswith(c + "_")), None)
        if owner is None:
            # name_m, name_f, and their _helm and _long drawings, are how a class is named
            bare = re.sub(r"_(helm|long)$", "", stem)
            if re.search(r"_(m|f)$", bare):
                stray.append("%s is named like a class sprite, but %s is not one of %s"
                             % (path.name, bare.rsplit("_", 1)[0], ", ".join(CLASSES)))
                continue
            owner = BEASTS
        packs[owner].append(path)
    if stray:
        fail("these files under client/assets/characters would ship in no pack", stray)
    empty = [c for c in CLASSES if not packs[c]]
    if empty:
        fail("these classes have no sprites, so their pack would hold nothing",
             ["%s: render its art, or take it off the class list" % c for c in empty])
    return packs


def block(index, name, sprites):
    files = ", ".join('"res://assets/characters/%s"' % p.name for p in sprites if p.suffix == ".webp")
    manifests = ",".join("assets/characters/%s" % p.name for p in sprites if p.suffix == ".json")
    return """[preset.%d]

name="%s"
platform="Windows Desktop"
runnable=false
advanced_options=false
dedicated_server=false
custom_features=""
export_filter="resources"
include_filter="%s"
export_files=PackedStringArray(%s)
exclude_filter=""
export_path="data/%s.pck"
patches=PackedStringArray()
encryption_include_filters=""
encryption_exclude_filters=""
seed=0
encrypt_pck=false
encrypt_directory=false
script_export_mode=2

[preset.%d.options]

binary_format/embed_pck=false
binary_format/architecture="x86_64"
texture_format/s3tc_bptc=true
texture_format/etc2_astc=false
""" % (index, name, manifests, files, name, index)


def presets(text):
    """The cfg as a list of (name, text) blocks, in file order."""
    blocks = re.split(r"(?m)^(?=\[preset\.\d+\]\s*$)", text)
    out = []
    for b in blocks:
        if not b.strip():
            continue
        name = re.search(r'(?m)^name="([^"]+)"', b)
        out.append((name.group(1) if name else "", b))
    return out


def main():
    packs = classify()
    order = CLASSES + [BEASTS]
    wanted = ["char_" + c for c in CLASSES] + [BEASTS]

    text = CFG.read_text()
    blocks = presets(text)
    if not blocks:
        fail("no presets in %s" % CFG)
    # the packs this file generates are rebuilt; everything else is kept as it is
    kept = [b for name, b in blocks if name not in wanted]
    if not kept:
        fail("no static presets left in %s" % CFG)

    built = {}
    for i, (cls, name) in enumerate(zip(CLASSES, wanted)):
        built[name] = block(i, name, packs[cls])
    built[BEASTS] = block(len(CLASSES), BEASTS, packs[BEASTS])

    # the generated packs come after the executable and before the hand-written ones
    head = [b for name, b in blocks if name == "Windows"]
    if not head:
        fail("the Windows preset is missing from %s" % CFG)
    static = [b for name, b in blocks if name not in wanted and name != "Windows"]
    out = []
    for i, b in enumerate(head + [built[n] for n in wanted] + static):
        b = re.sub(r"(?m)^\[preset\.\d+\]", "[preset.%d]" % i, b)
        b = re.sub(r"(?m)^\[preset\.\d+\.options\]", "[preset.%d.options]" % i, b)
        out.append(b.strip("\n"))
    CFG.write_text("\n\n".join(out) + "\n")

    # packs.gd mounts what this file builds, and nothing else
    mounted = re.search(r"const PACKS: Array\[String\] = \[([^\]]*)\]", PACKS_GD.read_text())
    if not mounted:
        fail("no PACKS list in %s" % PACKS_GD)
    listed = re.findall(r'"([^"]+)"', mounted.group(1))
    if listed != wanted + [n for n, _ in blocks if n not in wanted and n != "Windows"]:
        fail("packs.gd mounts a different set of packs than the build writes",
             ["packs.gd: " + ", ".join(listed), "build:    " + ", ".join(wanted)])

    summary = []
    for name, key in zip(wanted, CLASSES + [BEASTS]):
        sprites = [p for p in packs[key] if p.suffix == ".webp"]
        size = sum(p.stat().st_size for p in packs[key])
        summary.append({"name": name, "sprites": len(sprites), "source_bytes": size})
        print("%-22s %2d sprites, %10d bytes of art" % (name + ".pck", len(sprites), size), file=sys.stderr)
    if "--json" in sys.argv:
        print(json.dumps({"packs": summary}))
    print("ok %d packs written to %s" % (len(wanted), CFG.relative_to(ROOT)), file=sys.stderr)


main()
