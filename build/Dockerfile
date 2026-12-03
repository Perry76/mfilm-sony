# Build environment for M-Film (Magic Lantern + film OS) for the Canon EOS 60D.
# Mirrors M-Film's GitHub CI (.github/workflows/camera.yml): Ubuntu 24.04, the
# distro's arm-none-eabi toolchain, and magiclantern_simplified at the commit the
# fork is made against. Python modules come from apt; setuptools provides the
# distutils shim that Magic Lantern's module build still imports.
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends \
        build-essential make git zip unzip ca-certificates python3 \
        gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi qemu-user \
        python3-docutils python3-setuptools python3-numpy python3-scipy python3-pil python3-segno \
        gcc-mingw-w64-x86-64 \
    && rm -rf /var/lib/apt/lists/*

# The Magic Lantern commit M-Film 0.2.4 is built against (camera.yml, setup_wsl.sh).
ARG ML_COMMIT=ed3e7c0dfacfdeaf3349dee73edf9e3621217462
RUN git clone -q --filter=blob:none https://github.com/reticulatedpines/magiclantern_simplified.git /root/ml/magiclantern_simplified \
    && git -C /root/ml/magiclantern_simplified checkout -q "$ML_COMMIT" \
    && git config --global --add safe.directory '*'

# build_fork.sh copies M-Film's sources into the ML checkout and patches it, so
# every build runs in a fresh container (docker run --rm) from this clean state.
WORKDIR /work
