# Headless Godot used for import, validation, tests and Windows export.
# Nothing here has to be installed on the developer's or the player's PC.
FROM debian:bookworm-slim
ARG GODOT_VERSION=4.8
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl unzip zip python3 xvfb xauth \
      libgl1 libgl1-mesa-dri libegl1 libfontconfig1 libxcursor1 libxinerama1 libxi6 libxrandr2 \
      libxkbcommon0 libxkbcommon-x11-0 libasound2 libpulse0 libudev1 libdbus-1-3 \
    && rm -rf /var/lib/apt/lists/*
RUN set -eux; cd /tmp; \
    base="https://github.com/godotengine/godot/releases/download/${GODOT_VERSION}-stable"; \
    bin="Godot_v${GODOT_VERSION}-stable_linux.x86_64"; tpl="Godot_v${GODOT_VERSION}-stable_export_templates.tpz"; \
    curl -fsSLO "$base/SHA512-SUMS.txt"; curl -fsSLO "$base/$bin.zip"; curl -fsSLO "$base/$tpl"; \
    grep -E " ($bin.zip|$tpl)\$" SHA512-SUMS.txt | sha512sum -c -; \
    unzip -q "$bin.zip"; install -m755 "$bin" /usr/local/bin/godot; \
    dir="/root/.local/share/godot/export_templates/${GODOT_VERSION}.stable"; mkdir -p "$dir"; \
    unzip -q "$tpl" 'templates/windows_release_x86_64*' 'templates/windows_debug_x86_64*' templates/version.txt; \
    mv templates/* "$dir/"; rm -rf /tmp/*
WORKDIR /work
