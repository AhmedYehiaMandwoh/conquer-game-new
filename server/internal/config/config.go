// Package config loads tunable gameplay values from JSON and secrets from the environment.
package config

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
)

type Class struct {
	HP        int     `json:"hp"`
	MP        int     `json:"mp"`
	MoveSpeed float64 `json:"move_speed"`
}

type Limits struct {
	MessagesPerSecond float64 `json:"messages_per_second"`
	MessageBurst      float64 `json:"message_burst"`
	AuthPerMinute     float64 `json:"auth_per_minute"`
	AuthBurst         float64 `json:"auth_burst"`
	MaxConnections    int     `json:"max_connections"`
}

type Game struct {
	TickMS          int              `json:"tick_ms"`
	AutosaveSeconds int              `json:"autosave_seconds"`
	SessionHours    int              `json:"session_hours"`
	MaxCharacters   int              `json:"max_characters"`
	StartMap        string           `json:"start_map"`
	Appearances     int              `json:"appearances"`
	Limits          Limits           `json:"limits"`
	Classes         map[string]Class `json:"classes"`
}

func Load(path string) (*Game, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var g Game
	if err := json.Unmarshal(raw, &g); err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	return &g, g.validate()
}

func (g *Game) validate() error {
	l := g.Limits
	if g.TickMS <= 0 || g.AutosaveSeconds <= 0 || g.SessionHours <= 0 || g.MaxCharacters <= 0 ||
		g.Appearances <= 0 || g.StartMap == "" || len(g.Classes) == 0 {
		return errors.New("game config: missing or non-positive value")
	}
	if l.MessagesPerSecond <= 0 || l.MessageBurst < 1 || l.AuthPerMinute <= 0 || l.AuthBurst < 1 || l.MaxConnections <= 0 {
		return errors.New("game config: invalid limits")
	}
	for name, c := range g.Classes {
		if c.HP <= 0 || c.MP < 0 || c.MoveSpeed <= 0 {
			return fmt.Errorf("game config: class %q is invalid", name)
		}
	}
	return nil
}

// Env returns an environment variable or a default.
func Env(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}
