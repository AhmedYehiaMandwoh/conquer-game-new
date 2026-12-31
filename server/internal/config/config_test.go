package config

import "testing"

// The male assassin left the game: the class stays, played as the woman, and a character
// that was made with the man comes back as the woman instead of failing.
func TestAssassinIsPlayedAsTheWoman(t *testing.T) {
	g, err := Load("../../config/game.json")
	if err != nil {
		t.Fatal(err)
	}
	if _, ok := g.Classes["assassin"]; !ok {
		t.Fatal("the assassin class left the game")
	}
	if g.AllowsAppearance("assassin", 0) {
		t.Error("the male assassin can still be picked")
	}
	if !g.AllowsAppearance("assassin", 1) {
		t.Error("the female assassin cannot be picked")
	}
	if got := g.Appearance("assassin", 0); got != 1 {
		t.Errorf("a stored male assassin becomes appearance %d", got)
	}
	if got := g.Appearance("assassin", 1); got != 1 {
		t.Errorf("the female assassin changed into %d", got)
	}
	for _, name := range []string{"warrior", "archer", "mage", "monkey_king"} {
		if !g.AllowsAppearance(name, 0) || !g.AllowsAppearance(name, 1) {
			t.Errorf("%s lost an appearance", name)
		}
		if got := g.Appearance(name, 0); got != 0 {
			t.Errorf("%s changed appearance to %d", name, got)
		}
	}
	if looks := g.Looks("assassin"); len(looks) != 1 || looks[0] != 1 {
		t.Errorf("assassin looks %v", looks)
	}
	// the class keeps its balance: only the looks changed
	c := g.Classes["assassin"]
	if c.Attack <= 0 || c.AttackMS <= 0 || c.Range <= 0 || c.HP <= 0 {
		t.Errorf("the assassin lost its numbers: %+v", c)
	}
}
