# Headless Blender + MPFB (human generator). Used only to render character sprites.
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl unzip xz-utils \
      libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
RUN set -eux; cd /tmp; b=https://download.blender.org/release/Blender5.3; f=blender-5.3.1-linux-x64.tar.xz; \
    curl -fsSLO "$b/$f"; curl -fsSL "$b/blender-5.3.1.sha256" | grep " $f\$" | sha256sum -c -; \
    mkdir /opt/blender; tar xf "$f" -C /opt/blender --strip-components=1; ln -s /opt/blender/blender /usr/local/bin/blender; rm "$f"
RUN set -eux; h=c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad; cd /tmp; \
    curl -fsSL -o mpfb.zip "https://extensions.blender.org/download/sha256:$h/add-on-mpfb-v2.0.18.zip"; \
    echo "$h  mpfb.zip" | sha256sum -c -; \
    blender --command extension install-file --repo user_default --enable mpfb.zip; rm mpfb.zip
ENV NVIDIA_DRIVER_CAPABILITIES=all
WORKDIR /work
