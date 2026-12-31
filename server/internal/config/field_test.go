package config

import (
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"testing"
)

// gone is what left the game on 31 December 2026: the Thorn Boar in the fields and the trial's
// Court Boar were replaced by the Moon Fox and the Shadow Panther. Nothing may name them again —
// in a config, a map or the client's text — or the old creature creeps back into a spawn list, a
// quest or a sound, and the picture it names is one that no longer ships.
var gone = regexp.MustCompile(`(?i)thorn_boar|\bboars?\b`)

// TestNoBoarAnywhere fails on any surviving mention of the creature that was removed.
func TestNoBoarAnywhere(t *testing.T) {
	// from server/internal/config
	dirs := map[string][]string{
		"../../config":            {".json"},
		"../../../shared/maps":    {".json"},
		"../../../client/scripts": {".gd"},
	}
	seen := 0
	for dir, exts := range dirs {
		err := filepath.WalkDir(dir, func(path string, e os.DirEntry, err error) error {
			if err != nil || e.IsDir() {
				return err
			}
			keep := false
			for _, x := range exts {
				keep = keep || strings.HasSuffix(path, x)
			}
			if !keep {
				return nil
			}
			seen++
			body, err := os.ReadFile(path)
			if err != nil {
				return err
			}
			for i, line := range strings.Split(string(body), "\n") {
				if gone.MatchString(line) {
					t.Errorf("%s:%d still names the removed creature: %s", path, i+1, strings.TrimSpace(line))
				}
			}
			return nil
		})
		if err != nil {
			t.Fatalf("%s: %v", dir, err)
		}
	}
	if seen < 20 {
		t.Fatalf("only %d files were read: the paths are wrong, so this test proves nothing", seen)
	}
}
