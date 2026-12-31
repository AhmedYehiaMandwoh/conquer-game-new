package config

import "testing"

// The curve the game levels a player with and the one a match result levels an account
// with are the same function. These are its edges.
func TestAdvanceFollowsTheCurve(t *testing.T) {
	curve := Combat{XPBase: 70, XPPower: 1, MaxLevel: 3, PointsPerLevel: 4} // 70 to leave 1, 140 to leave 2, 3 is the top
	cases := []struct {
		name                        string
		level, xp, gained           int
		wantLevel, wantXP, wantPoin int
	}{
		{"short of the threshold", 1, 0, 69, 1, 69, 0},
		{"exactly the threshold", 1, 0, 70, 2, 0, 4},
		{"what was already there counts", 1, 10, 60, 2, 0, 4},
		{"two levels at once", 1, 0, 70 + 140 + 5, 3, 0, 8},
		{"the top keeps what it has", 3, 50, 500, 3, 50, 0},
	}
	for _, c := range cases {
		level, xp, points := curve.Advance(c.level, c.xp, c.gained)
		if level != c.wantLevel || xp != c.wantXP || points != c.wantPoin {
			t.Errorf("%s: Advance(%d, %d, %d) = %d, %d, %d; want %d, %d, %d", c.name,
				c.level, c.xp, c.gained, level, xp, points, c.wantLevel, c.wantXP, c.wantPoin)
		}
	}
	// a level with no points to give
	free := Combat{XPBase: 70, XPPower: 1, MaxLevel: 3}
	if level, _, points := free.Advance(1, 0, 70); level != 2 || points != 0 {
		t.Errorf("a level paid %d points with points_per_level 0", points)
	}
}
