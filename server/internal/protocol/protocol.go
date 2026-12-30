// Package protocol defines the JSON messages shared with the game client.
// The human-readable contract lives in shared/protocol/PROTOCOL.md.
package protocol

import "encoding/json"

// Version changes whenever client and server stop being compatible.
const Version = 1

// Envelope wraps every message: "t" names the type, "d" holds its payload.
type Envelope struct {
	Type string          `json:"t"`
	Data json.RawMessage `json:"d,omitempty"`
}

// Encode builds one wire frame.
func Encode(kind string, payload any) ([]byte, error) {
	return json.Marshal(struct {
		Type string `json:"t"`
		Data any    `json:"d,omitempty"`
	}{kind, payload})
}

// Client -> server.
type (
	Hello struct {
		Version int `json:"version"`
	}
	Credentials struct {
		Username string `json:"username"`
		Password string `json:"password"`
	}
	Resume struct {
		Token string `json:"token"`
	}
	CreateCharacter struct {
		Name       string `json:"name"`
		Class      string `json:"class"`
		Appearance int    `json:"appearance"`
	}
	Enter struct {
		CharacterID int64 `json:"character_id"`
	}
	MoveRequest struct {
		X float64 `json:"x"`
		Y float64 `json:"y"`
	}
)

// Server -> client.
type (
	Error struct {
		Code    string `json:"code"`
		Message string `json:"message"`
	}
	Character struct {
		ID         int64  `json:"id"`
		Name       string `json:"name"`
		Class      string `json:"class"`
		Appearance int    `json:"appearance"`
		Level      int    `json:"level"`
	}
	AuthOK struct {
		Token      string      `json:"token"`
		Characters []Character `json:"characters"`
	}
	Point  [2]float64
	Entity struct {
		Character
		X     float64 `json:"x"`
		Y     float64 `json:"y"`
		Speed float64 `json:"speed"`
		// Path holds the remaining waypoints when the entity is walking.
		Path []Point `json:"path,omitempty"`
	}
	Move struct {
		ID    int64   `json:"id"`
		Speed float64 `json:"speed"`
		// Path starts at the authoritative current position.
		Path []Point `json:"path"`
	}
	Despawn struct {
		ID int64 `json:"id"`
	}
	WorldEnter struct {
		SelfID   int64    `json:"self_id"`
		HP       int      `json:"hp"`
		MP       int      `json:"mp"`
		Map      any      `json:"map"`
		Entities []Entity `json:"entities"`
	}
)
