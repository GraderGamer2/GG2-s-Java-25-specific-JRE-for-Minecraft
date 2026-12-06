FROM debian:13-slim AS gcc16
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential ca-certificates curl xz-utils bzip2 flex bison texinfo \
    libgmp-dev libmpfr-dev libmpc-dev libisl-dev zlib1g-dev python3 \
    && rm -rf /var/lib/apt/lists/*
COPY ci/gcc16.sha512 /tmp/gcc16.sha512
COPY ci/install-gcc16.sh /tmp/install-gcc16.sh
RUN bash /tmp/install-gcc16.sh && rm /tmp/install-gcc16.sh /tmp/gcc16.sha512

FROM debian:13-slim
# Refresh apt layers weekly rather than retaining an unbounded stale cache.
ARG APT_CACHE_EPOCH=local
RUN echo "APT refresh epoch: $APT_CACHE_EPOCH" && apt-get update && apt-get install -y --no-install-recommends \
    build-essential autoconf make pkg-config git ca-certificates curl python3 \
    zip unzip ccache file binutils cmake zlib1g-dev libx11-dev libxext-dev libxrender-dev \
    libxrandr-dev libxtst-dev libxt-dev libxinerama-dev libxi-dev libxfixes-dev \
    libcups2-dev libfontconfig1-dev libfreetype6-dev libasound2-dev \
    libffi-dev libelf-dev fonts-dejavu-core xvfb xauth \
    libgmp10 libmpfr6 libmpc3 libisl23 zlib1g \
    && rm -rf /var/lib/apt/lists/*
COPY --from=gcc16 /opt/gg2-gcc /opt/gg2-gcc
ENV PATH="/opt/gg2-gcc/bin:${PATH}" \
    CC=/opt/gg2-gcc/bin/gcc CXX=/opt/gg2-gcc/bin/g++
RUN test "$(gcc -dumpfullversion)" = 16.2.0 && test "$(g++ -dumpfullversion)" = 16.2.0
# Give the non-root host UID a real passwd entry inside the container.
ARG HOST_UID=1000
ARG HOST_GID=1000
RUN if ! getent group "$HOST_GID" >/dev/null; then groupadd -g "$HOST_GID" gg2build; fi \
    && if ! getent passwd "$HOST_UID" >/dev/null; then useradd -M -u "$HOST_UID" -g "$HOST_GID" -s /bin/bash gg2build; fi
WORKDIR /project
