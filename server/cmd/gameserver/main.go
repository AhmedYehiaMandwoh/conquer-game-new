// Command gameserver runs authentication and every world zone in one process.
package main

import (
	"context"
	"errors"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/database"
	"twinrealms/server/internal/network"
	"twinrealms/server/internal/world"
)

func main() {
	slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stdout, nil)))
	if err := run(); err != nil {
		slog.Error("fatal", "err", err)
		os.Exit(1)
	}
}

func run() error {
	stop, cancelStop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancelStop()

	cfg, err := config.Load(config.Env("GAME_CONFIG", "config/game.json"))
	if err != nil {
		return err
	}
	url := os.Getenv("DATABASE_URL")
	if url == "" {
		return errors.New("DATABASE_URL is not set")
	}
	maps, err := world.LoadMaps(config.Env("SHARED_DIR", "../shared"))
	if err != nil {
		return err
	}
	db, err := database.Open(stop, url)
	if err != nil {
		return err
	}
	defer db.Close()

	// zones outlive the sessions so final positions can still be read
	zoneCtx, stopZones := context.WithCancel(context.Background())
	defer stopZones()
	save := func(all []world.Position) {
		ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
		defer cancel()
		for _, p := range all {
			if err := db.SavePosition(ctx, p.CharacterID, p.MapID, p.Pos.X, p.Pos.Y, p.At); err != nil {
				slog.Error("autosave", "err", err)
				return
			}
		}
	}
	zones := map[string]*world.Zone{}
	for id, m := range maps {
		z := world.NewZone(m, time.Duration(cfg.TickMS)*time.Millisecond, time.Duration(cfg.AutosaveSeconds)*time.Second, save)
		zones[id] = z
		go z.Run(zoneCtx)
	}
	srv, err := network.New(stop, cfg, db, zones)
	if err != nil {
		return err
	}
	h := &http.Server{Addr: config.Env("LISTEN_ADDR", ":7777"), Handler: srv.Handler(), ReadHeaderTimeout: 5 * time.Second}
	failed := make(chan error, 1)
	go func() { failed <- h.ListenAndServe() }()
	slog.Info("server ready", "addr", h.Addr, "maps", len(zones))
	select {
	case err := <-failed:
		return err
	case <-stop.Done():
	}
	slog.Info("shutting down")
	srv.Wait() // hijacked sockets are not tracked by http.Server
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	return h.Shutdown(ctx)
}
