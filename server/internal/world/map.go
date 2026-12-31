// Package world simulates maps. Each Zone owns its state in one goroutine.
package world

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"path/filepath"
)

type Terrain struct {
	Tile    string `json:"tile"`
	Blocked bool   `json:"blocked,omitempty"`
}

type Object struct {
	Type string  `json:"type"`
	X    float64 `json:"x"` // centre of the footprint, in tiles
	Y    float64 `json:"y"`
}

type Vec struct {
	X float64 `json:"x"`
	Y float64 `json:"y"`
}

func (a Vec) dist(b Vec) float64 { return math.Hypot(a.X-b.X, a.Y-b.Y) }

// Map is loaded from data and sent to clients as is.
type Map struct {
	ID      string             `json:"id"`
	Name    string             `json:"name"`
	Music   string             `json:"music"`
	Width   int                `json:"width"`
	Height  int                `json:"height"`
	Legend  map[string]Terrain `json:"legend"`
	Spawn   Vec                `json:"spawn"`
	Tiles   []string           `json:"tiles"`
	Objects []Object           `json:"objects"`
	// Spawns stay on the server; build moves them out of the client's copy.
	Spawns []Spawn `json:"spawns,omitempty"`
	// Instance maps are copied for each party instead of being part of the open world.
	Instance bool `json:"instance,omitempty"`

	spawns []Spawn

	blocked []bool
	tall    []bool // nobody jumps over these
	reach   []bool // open tiles connected to the spawn point
}

// Spawn keeps Count monsters of one kind alive around a point.
type Spawn struct {
	Monster string  `json:"monster"`
	X       float64 `json:"x"`
	Y       float64 `json:"y"`
	Radius  float64 `json:"radius"`
	Count   int     `json:"count"`
}

type objectDef struct {
	Footprint [2]float64 `json:"footprint"`
	Tall      bool       `json:"tall"`
}

// LoadMaps reads every map in dir/maps using footprints from dir/data/objects.json.
func LoadMaps(dir string) (map[string]*Map, error) {
	raw, err := os.ReadFile(filepath.Join(dir, "data", "objects.json"))
	if err != nil {
		return nil, err
	}
	var defs map[string]objectDef
	if err := json.Unmarshal(raw, &defs); err != nil {
		return nil, fmt.Errorf("objects.json: %w", err)
	}
	files, err := filepath.Glob(filepath.Join(dir, "maps", "*.json"))
	if err != nil {
		return nil, err
	}
	maps := map[string]*Map{}
	for _, f := range files {
		raw, err := os.ReadFile(f)
		if err != nil {
			return nil, err
		}
		m := &Map{}
		if err := json.Unmarshal(raw, m); err != nil {
			return nil, fmt.Errorf("%s: %w", f, err)
		}
		if err := m.build(defs); err != nil {
			return nil, fmt.Errorf("%s: %w", f, err)
		}
		maps[m.ID] = m
	}
	return maps, nil
}

func (m *Map) build(defs map[string]objectDef) error {
	if m.ID == "" || m.Width <= 0 || m.Height <= 0 || len(m.Tiles) != m.Height {
		return fmt.Errorf("bad header or row count")
	}
	m.spawns, m.Spawns = m.Spawns, nil
	m.blocked, m.tall = make([]bool, m.Width*m.Height), make([]bool, m.Width*m.Height)
	for y, row := range m.Tiles {
		if len(row) != m.Width {
			return fmt.Errorf("row %d has %d tiles, want %d", y, len(row), m.Width)
		}
		for x := range m.Width {
			t, ok := m.Legend[row[x:x+1]]
			if !ok {
				return fmt.Errorf("unknown terrain %q at %d,%d", row[x], x, y)
			}
			m.blocked[y*m.Width+x] = t.Blocked
		}
	}
	for _, o := range m.Objects {
		d, ok := defs[o.Type]
		if !ok {
			return fmt.Errorf("unknown object %q", o.Type)
		}
		w, h := d.Footprint[0]/2, d.Footprint[1]/2
		for y := math.Floor(o.Y - h); y < o.Y+h; y++ {
			for x := math.Floor(o.X - w); x < o.X+w; x++ {
				if m.inside(int(x), int(y)) {
					i := int(y)*m.Width + int(x)
					m.blocked[i], m.tall[i] = true, m.tall[i] || d.Tall
				}
			}
		}
	}
	if !m.Walkable(m.Spawn.X, m.Spawn.Y) {
		return fmt.Errorf("spawn point is blocked")
	}
	m.flood()
	return nil
}

func (m *Map) flood() {
	m.reach = make([]bool, len(m.blocked))
	todo := [][2]int{{int(m.Spawn.X), int(m.Spawn.Y)}}
	m.reach[todo[0][1]*m.Width+todo[0][0]] = true
	for len(todo) > 0 {
		c := todo[len(todo)-1]
		todo = todo[:len(todo)-1]
		for _, s := range steps[:4] {
			x, y := c[0]+s[0], c[1]+s[1]
			if m.open(x, y) && !m.reach[y*m.Width+x] {
				m.reach[y*m.Width+x] = true
				todo = append(todo, [2]int{x, y})
			}
		}
	}
}

// Landable reports whether a jump may end at a point without trapping the jumper.
func (m *Map) Landable(p Vec) bool {
	x, y := int(math.Floor(p.X)), int(math.Floor(p.Y))
	return m.inside(x, y) && m.reach[y*m.Width+x]
}

func (m *Map) inside(x, y int) bool { return x >= 0 && y >= 0 && x < m.Width && y < m.Height }

func (m *Map) open(x, y int) bool { return m.inside(x, y) && !m.blocked[y*m.Width+x] }

// Walkable reports whether a point lies on an open tile.
func (m *Map) Walkable(x, y float64) bool {
	return m.open(int(math.Floor(x)), int(math.Floor(y)))
}
