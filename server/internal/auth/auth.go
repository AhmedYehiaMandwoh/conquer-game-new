// Package auth holds credential rules, password hashing and session tokens.
package auth

import (
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/base64"
	"errors"
	"fmt"
	"regexp"
	"strings"

	"golang.org/x/crypto/argon2"
)

const (
	memoryKiB = 19 * 1024 // OWASP minimum profile for Argon2id
	passes    = 2
	threads   = 1
	keyLen    = 32
	saltLen   = 16
)

var (
	usernameRe  = regexp.MustCompile(`^[A-Za-z0-9_]{3,20}$`)
	charNameRe  = regexp.MustCompile(`^[A-Za-z][A-Za-z0-9]{2,15}$`)
	ErrUsername = errors.New("Username must be 3-20 letters, digits or underscores.")
	ErrPassword = errors.New("Password must be 8-72 characters.")
	ErrCharName = errors.New("Character name must be 3-16 letters or digits and start with a letter.")

	// hashing is memory-hard, so bound how many run at once
	slots = make(chan struct{}, 4)
	// compared against when the account does not exist, to keep timing equal
	dummy = HashPassword("not-a-real-password")
)

func ValidateCredentials(username, password string) error {
	if !usernameRe.MatchString(username) {
		return ErrUsername
	}
	if len(password) < 8 || len(password) > 72 {
		return ErrPassword
	}
	return nil
}

func ValidateCharacterName(name string) error {
	if !charNameRe.MatchString(name) {
		return ErrCharName
	}
	return nil
}

func derive(password string, salt []byte, m, t uint32, p uint8) []byte {
	slots <- struct{}{}
	defer func() { <-slots }()
	return argon2.IDKey([]byte(password), salt, t, m, p, keyLen)
}

func HashPassword(password string) string {
	salt := make([]byte, saltLen)
	rand.Read(salt) // never fails: crypto/rand aborts the program instead
	key := derive(password, salt, memoryKiB, passes, threads)
	b := base64.RawStdEncoding
	return fmt.Sprintf("$argon2id$v=%d$m=%d,t=%d,p=%d$%s$%s", argon2.Version, memoryKiB, passes, threads,
		b.EncodeToString(salt), b.EncodeToString(key))
}

// VerifyPassword checks a password. Pass an empty hash for an unknown account:
// it always fails but takes as long as a real check.
func VerifyPassword(password, hash string) bool {
	known := hash != ""
	if !known {
		hash = dummy
	}
	parts := strings.Split(hash, "$")
	if len(parts) != 6 || parts[1] != "argon2id" {
		return false
	}
	var m, t uint32
	var p uint8
	if _, err := fmt.Sscanf(parts[3], "m=%d,t=%d,p=%d", &m, &t, &p); err != nil {
		return false
	}
	salt, err1 := base64.RawStdEncoding.DecodeString(parts[4])
	want, err2 := base64.RawStdEncoding.DecodeString(parts[5])
	if err1 != nil || err2 != nil {
		return false
	}
	return subtle.ConstantTimeCompare(derive(password, salt, m, t, p), want) == 1 && known
}

// NewToken returns a random session token. Only HashToken's output is stored.
func NewToken() string {
	b := make([]byte, 32)
	rand.Read(b)
	return base64.RawURLEncoding.EncodeToString(b)
}

func HashToken(token string) []byte {
	h := sha256.Sum256([]byte(token))
	return h[:]
}
