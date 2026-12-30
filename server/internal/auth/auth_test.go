package auth

import (
	"strings"
	"testing"
)

func TestPasswordHashing(t *testing.T) {
	a, b := HashPassword("correct horse"), HashPassword("correct horse")
	if a == b || strings.Contains(a, "correct") {
		t.Fatal("hash must be salted and must not contain the password")
	}
	if !VerifyPassword("correct horse", a) || VerifyPassword("wrong horse", a) {
		t.Fatal("verification is wrong")
	}
	if VerifyPassword("not-a-real-password", "") {
		t.Fatal("an unknown account must never verify")
	}
}

func TestValidation(t *testing.T) {
	for _, n := range []string{"ab", "9abc", "has space", "semi;colon", "aaaaaaaaaaaaaaaaa", "عربي"} {
		if ValidateCharacterName(n) == nil {
			t.Errorf("name %q should be rejected", n)
		}
	}
	if ValidateCharacterName("Valtronic") != nil || ValidateCredentials("user_1", "12345678") != nil {
		t.Error("valid input rejected")
	}
	if ValidateCredentials("user_1", "short") == nil {
		t.Error("short password accepted")
	}
}
