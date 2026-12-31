package config

import (
	"encoding/json"
	"math"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// manifest is one class's client/assets/characters/<name>.json, as the client reads it.
type manifest struct {
	Size   int     `json:"size"`
	Anchor []int   `json:"anchor"`
	Scale  float64 `json:"scale"`
	Anims  map[string]struct {
		Frames  int       `json:"frames"`
		Loop    bool      `json:"loop"`
		Seconds float64   `json:"seconds"`
		Hit     float64   `json:"hit"`
		Metres  float64   `json:"metres"`
		Cells   [][][]int `json:"cells"`
	} `json:"anims"`
	// edges: anim_dir -> frame -> each blade as [root x, y, tip x, y] (two hands, two blades)
	Edges map[string][][][]float64 `json:"edges"`
}

func manifests(t *testing.T) map[string]manifest {
	t.Helper()
	files, err := filepath.Glob("../../../client/assets/characters/*.json")
	if err != nil || len(files) == 0 {
		t.Fatalf("no manifests: %v", err)
	}
	out := map[string]manifest{}
	for _, f := range files {
		raw, err := os.ReadFile(f)
		if err != nil {
			t.Fatal(err)
		}
		var m manifest
		if err := json.Unmarshal(raw, &m); err != nil {
			t.Fatalf("%s: %v", f, err)
		}
		out[strings.TrimSuffix(filepath.Base(f), ".json")] = m
	}
	return out
}

// Every manifest has to be what the client already assumes: a square frame, an anchor,
// eight directions per animation, and as many cells as the manifest claims, so no
// animation can silently change its length or draw the wrong row.
func TestManifestsMatchWhatTheClientReads(t *testing.T) {
	all := manifests(t)
	if len(all) < 10 {
		t.Fatalf("only %d manifests", len(all))
	}
	for name, m := range all {
		if m.Size <= 0 || len(m.Anchor) != 2 || m.Scale <= 0 {
			t.Errorf("%s: size %d, anchor %v, scale %v", name, m.Size, m.Anchor, m.Scale)
		}
		for anim, a := range m.Anims {
			if len(a.Cells) != 8 {
				t.Errorf("%s %s: %d directions", name, anim, len(a.Cells))
			}
			if a.Seconds <= 0 {
				t.Errorf("%s %s: %v seconds", name, anim, a.Seconds)
			}
			for dir, cells := range a.Cells {
				if len(cells) != a.Frames {
					t.Errorf("%s %s dir %d: %d cells, %d frames in the manifest", name, anim, dir, len(cells), a.Frames)
				}
			}
		}
		for key, list := range m.Edges {
			cut := strings.LastIndex(key, "_") // animation names carry underscores too
			if cut < 0 {
				t.Errorf("%s: edge %q is not anim_dir", name, key)
				continue
			}
			anim, dir := key[:cut], key[cut+1:]
			if n, err := parseInt(dir); err != nil || n < 0 || n > 7 {
				t.Errorf("%s: edge %q has no direction", name, key)
			}
			if a, ok := m.Anims[anim]; ok && len(list) != a.Frames {
				t.Errorf("%s: edges %q has %d frames, the animation has %d", name, key, len(list), a.Frames)
			}
		}
	}
}

// The Monkey King is the newest class and the first one whose blows are announced on the
// ground: the client needs look, slam_windup and slam, and slam has to put its hit frame
// exactly where the server's damage lands.
func TestMonkeyKingManifest(t *testing.T) {
	m, ok := manifests(t)["monkey_king_m"]
	if !ok {
		t.Fatal("no monkey_king_m manifest")
	}
	if len(m.Anims) != 14 {
		t.Errorf("%d animations", len(m.Anims))
	}
	for _, anim := range []string{"idle", "walk", "run", "brisk", "jump", "attack", "attack2", "attack3", "hit", "death", "look", "slam_windup", "slam", "sweep"} {
		a, ok := m.Anims[anim]
		if !ok {
			t.Errorf("no %s", anim)
			continue
		}
		if len(a.Cells) != 8 || a.Frames == 0 || a.Seconds <= 0 {
			t.Errorf("%s: %d directions, %d frames, %v s", anim, len(a.Cells), a.Frames, a.Seconds)
		}
		for dir := range a.Cells {
			if _, ok := m.Edges[anim+"_"+string(rune('0'+dir))]; !ok {
				t.Errorf("%s has no edges for direction %d, so its fire would not follow the staff", anim, dir)
			}
		}
	}
	look := m.Anims["look"]
	if look.Frames != 12 || math.Abs(look.Seconds-2.2) > 0.001 || look.Loop {
		t.Errorf("look: %d frames, %v s, loop %v", look.Frames, look.Seconds, look.Loop)
	}
	windup, slam := m.Anims["slam_windup"], m.Anims["slam"]
	if math.Abs(windup.Seconds-1.2) > 0.001 {
		t.Errorf("slam_windup is %v s", windup.Seconds)
	}
	// the drop starts hit*seconds before the damage: the wind-up must cover the rest
	if early := slam.Hit * slam.Seconds; math.Abs(early-0.3375) > 0.01 {
		t.Errorf("slam lands %v s after it starts, the warning expects 0.3375", early)
	}
	if slam.Hit <= 0 || slam.Hit >= 1 {
		t.Errorf("slam hit %v", slam.Hit)
	}
}

// The flame is data: a class burns only where game.json gives it a colour, and the
// monkey king's staff has to have one, or his weapon stays dark.
func TestMonkeyKingBurnsOrangeGold(t *testing.T) {
	g, err := Load("../../config/game.json")
	if err != nil {
		t.Fatal(err)
	}
	if got := g.Classes["monkey_king"].Flame; got != "ffab3d" {
		t.Errorf("monkey king flame %q", got)
	}
	if got := g.Classes["warrior"].Flame; got != "ff801f" {
		t.Errorf("warrior flame %q", got)
	}
	if g.Classes["archer"].Flame != "" {
		t.Error("the archer should not burn")
	}
}

func parseInt(s string) (int, error) {
	n := 0
	for _, r := range s {
		if r < '0' || r > '9' {
			return 0, os.ErrInvalid
		}
		n = n*10 + int(r-'0')
	}
	return n, nil
}
