# Build context: repository root.
FROM golang:1.27-bookworm AS build
WORKDIR /src/server
COPY server/go.mod server/go.sum ./
RUN go mod download
COPY server/ ./
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/gameserver ./cmd/gameserver

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/gameserver /app/gameserver
COPY server/config /app/config
COPY shared/maps /app/shared/maps
COPY shared/data /app/shared/data
WORKDIR /app
ENV SHARED_DIR=/app/shared GAME_CONFIG=/app/config/game.json
EXPOSE 7777
ENTRYPOINT ["/app/gameserver"]
