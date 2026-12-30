package world

import (
	"container/heap"
	"math"
)

type node struct {
	idx  int
	f, g float64
}
type queue []node

func (q queue) Len() int           { return len(q) }
func (q queue) Less(i, j int) bool { return q[i].f < q[j].f }
func (q queue) Swap(i, j int)      { q[i], q[j] = q[j], q[i] }
func (q *queue) Push(v any)        { *q = append(*q, v.(node)) }
func (q *queue) Pop() any {
	o := *q
	v := o[len(o)-1]
	*q = o[:len(o)-1]
	return v
}

var steps = [8][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1}}

const bodyRadius = 0.2

// FindPath returns waypoints after "from". When the goal is blocked or cut off
// it leads to the closest reachable tile. It returns nil if there is nowhere to go.
func (m *Map) FindPath(from, to Vec) []Vec {
	sx, sy := int(math.Floor(from.X)), int(math.Floor(from.Y))
	if !m.open(sx, sy) {
		return nil
	}
	gx, gy := int(math.Floor(to.X)), int(math.Floor(to.Y))
	est := func(x, y int) float64 {
		dx, dy := math.Abs(float64(x-gx)), math.Abs(float64(y-gy))
		return math.Max(dx, dy) + (math.Sqrt2-1)*math.Min(dx, dy)
	}
	n := m.Width * m.Height
	cost := make([]float64, n)
	prev := make([]int, n)
	done := make([]bool, n)
	for i := range cost {
		cost[i], prev[i] = math.Inf(1), -1
	}
	start, goal := sy*m.Width+sx, -1
	if m.inside(gx, gy) {
		goal = gy*m.Width + gx
	}
	cost[start] = 0
	best, bestH := start, est(sx, sy)
	q := &queue{{start, bestH, 0}}
	for q.Len() > 0 {
		c := heap.Pop(q).(node)
		if done[c.idx] {
			continue
		}
		done[c.idx] = true
		x, y := c.idx%m.Width, c.idx/m.Width
		if h := est(x, y); h < bestH {
			best, bestH = c.idx, h
		}
		if c.idx == goal {
			break
		}
		for _, s := range steps {
			nx, ny := x+s[0], y+s[1]
			if !m.open(nx, ny) || !m.open(nx, y) || !m.open(x, ny) { // no corner cutting
				continue
			}
			g := c.g + math.Hypot(float64(s[0]), float64(s[1]))
			if i := ny*m.Width + nx; g < cost[i] {
				cost[i], prev[i] = g, c.idx
				heap.Push(q, node{i, g + est(nx, ny), g})
			}
		}
	}
	var pts []Vec
	for i := best; i != start && i >= 0; i = prev[i] {
		pts = append(pts, Vec{float64(i%m.Width) + .5, float64(i/m.Width) + .5})
	}
	for i, j := 0, len(pts)-1; i < j; i, j = i+1, j-1 {
		pts[i], pts[j] = pts[j], pts[i]
	}
	if best == goal { // finish on the exact clicked point
		if len(pts) == 0 {
			pts = []Vec{to}
		} else {
			pts[len(pts)-1] = to
		}
	}
	// drop waypoints that a straight walk can skip
	out, at := []Vec{}, from
	for i := 0; i < len(pts); {
		j := len(pts) - 1
		for j > i && !m.clear(at, pts[j]) {
			j--
		}
		out, at, i = append(out, pts[j]), pts[j], j+1
	}
	if len(out) == 0 || (len(out) == 1 && out[0].dist(from) < .01) {
		return nil
	}
	return out
}

// clear reports whether a body can walk straight from a to b.
func (m *Map) clear(a, b Vec) bool {
	d := a.dist(b)
	for i, n := 0, int(d*8)+1; i <= n; i++ {
		t := float64(i) / float64(n)
		x, y := a.X+(b.X-a.X)*t, a.Y+(b.Y-a.Y)*t
		for _, o := range [4][2]float64{{-1, -1}, {1, -1}, {-1, 1}, {1, 1}} {
			if !m.Walkable(x+o[0]*bodyRadius, y+o[1]*bodyRadius) {
				return false
			}
		}
	}
	return true
}
