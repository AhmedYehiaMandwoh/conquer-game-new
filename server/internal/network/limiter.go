package network

import (
	"sync"
	"time"
)

type bucket struct {
	tokens float64
	last   time.Time
}

func (b *bucket) allow(now time.Time, rate, burst float64) bool {
	b.tokens = min(burst, b.tokens+now.Sub(b.last).Seconds()*rate)
	b.last = now
	if b.tokens < 1 {
		return false
	}
	b.tokens--
	return true
}

// ipLimiter throttles login and registration attempts per address.
type ipLimiter struct {
	mu          sync.Mutex
	rate, burst float64
	seen        map[string]*bucket
}

func newIPLimiter(perMinute, burst float64) *ipLimiter {
	return &ipLimiter{rate: perMinute / 60, burst: burst, seen: map[string]*bucket{}}
}

func (l *ipLimiter) allow(ip string) bool {
	now := time.Now()
	l.mu.Lock()
	defer l.mu.Unlock()
	if len(l.seen) > 10000 { // forget addresses whose bucket has refilled
		for k, b := range l.seen {
			if now.Sub(b.last).Seconds()*l.rate > l.burst {
				delete(l.seen, k)
			}
		}
	}
	b := l.seen[ip]
	if b == nil {
		b = &bucket{l.burst, now}
		l.seen[ip] = b
	}
	return b.allow(now, l.rate, l.burst)
}
