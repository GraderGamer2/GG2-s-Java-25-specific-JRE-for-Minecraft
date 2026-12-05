FROM debian:13-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential autoconf make pkg-config git ca-certificates curl python3 \
    zip unzip ccache file binutils libx11-dev libxext-dev libxrender-dev \
    libxrandr-dev libxtst-dev libxt-dev libxinerama-dev libxi-dev libxfixes-dev \
    libcups2-dev libfontconfig1-dev libfreetype6-dev libasound2-dev \
    libffi-dev libelf-dev fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /project
