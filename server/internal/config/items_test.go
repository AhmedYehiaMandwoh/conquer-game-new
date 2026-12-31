package config

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// Every item needs the picture the client draws for it: the file is named after the id.
// The client falls back to a placeholder when one is missing, but nothing should ship without.
func TestEveryItemHasAnIcon(t *testing.T) {
	t.Parallel()
	g, err := Load("../../config/game.json")
	if err != nil {
		t.Fatal(err)
	}
	for name := range g.Content.Items {
		path := filepath.Join("../../../client/assets/ui/items", name+".png")
		if _, err := os.Stat(path); err != nil {
			t.Errorf("%s has no icon at %s", name, path)
		}
	}
}

// The new fields the food and the gourds are written with reach the server as numbers.
func TestFoodAndGourdsKeepTheirNumbers(t *testing.T) {
	t.Parallel()
	g, err := Load("../../config/game.json")
	if err != nil {
		t.Fatal(err)
	}
	soup, ok := g.Content.Items["food_soup"]
	if !ok {
		t.Fatal("the hot pot soup is not in the content")
	}
	if soup.Slot != "food" || !soup.Eaten() || soup.RegenHP != 7 || soup.RegenMP != 5 || soup.Lasts != 60 {
		t.Errorf("soup: %+v", soup)
	}
	fury, ok := g.Content.Items["gourd_fury"]
	if !ok {
		t.Fatal("the fury gourd is not in the content")
	}
	if fury.Slot != "gourd" || fury.Haste != 0.2 || fury.Lasts != 120 {
		t.Errorf("fury gourd: %+v", fury)
	}
	plate, ok := g.Content.Items["armor_warrior_2"]
	if !ok || plate.Defense != 34 || plate.HP != 208 || len(plate.Classes) != 1 || plate.Classes[0] != "warrior" {
		t.Errorf("the sunforged plate: %+v", plate)
	}
	if ring := g.Content.Items["ring_storm"]; len(ring.Classes) != 0 || ring.Attack != 17 {
		t.Errorf("the storm ring fits everyone: %+v", ring)
	}
}

// A food or a gourd that never ends is a mistake in the content, not a permanent buff, and a slot
// the server does not know is refused before it reaches a player's bag.
func TestContentRefusesBadItems(t *testing.T) {
	t.Parallel()
	write := func(t *testing.T, edit func(items map[string]any)) string {
		t.Helper()
		dir := t.TempDir()
		game, err := os.ReadFile("../../config/game.json")
		if err != nil {
			t.Fatal(err)
		}
		raw, err := os.ReadFile("../../config/content.json")
		if err != nil {
			t.Fatal(err)
		}
		var c map[string]any
		if err := json.Unmarshal(raw, &c); err != nil {
			t.Fatal(err)
		}
		edit(c["items"].(map[string]any))
		broken, err := json.Marshal(c)
		if err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(filepath.Join(dir, "game.json"), game, 0o600); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(filepath.Join(dir, "content.json"), broken, 0o600); err != nil {
			t.Fatal(err)
		}
		return filepath.Join(dir, "game.json")
	}
	for _, c := range []struct {
		name string
		edit func(items map[string]any)
		bad  string
	}{
		{"a food that never ends", func(items map[string]any) {
			delete(items["food_rice"].(map[string]any), "duration_s")
		}, `item "food_rice" is invalid`},
		{"a slot the server does not know", func(items map[string]any) {
			items["mystery_brew"] = map[string]any{"name": "Mystery Brew", "slot": "flask", "price": 5, "level": 1}
		}, `item "mystery_brew" is invalid`},
	} {
		t.Run(c.name, func(t *testing.T) {
			_, err := Load(write(t, c.edit))
			if err == nil {
				t.Fatalf("%s was accepted", c.name)
			}
			if !strings.Contains(err.Error(), c.bad) {
				t.Errorf("%s: %v", c.name, err)
			}
		})
	}
}
