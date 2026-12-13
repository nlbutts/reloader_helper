#!/usr/bin/env bash
set -euo pipefail

SW_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOLCHAIN_BIN="$(echo "$SW_DIR"/toolchain/arm-gnu-toolchain-*-x86_64-arm-none-eabi/bin)"
KLIPPER_DIR="$SW_DIR/klipper"

if [[ ! -x "$TOOLCHAIN_BIN/arm-none-eabi-gcc" ]]; then
    echo "ERROR: ARM GNU toolchain not found under $SW_DIR/toolchain/" >&2
    exit 1
fi

export PATH="$TOOLCHAIN_BIN:$PATH"

cd "$KLIPPER_DIR"
cp "$SW_DIR/skr_mini_e3_v3.config" .config
make olddefconfig
make clean
make -j"$(nproc)"

cp out/klipper.bin "$SW_DIR/firmware.bin"
echo ""
echo "Built Klipper $(git describe --always --tags --long --dirty)"
ls -lh "$SW_DIR/firmware.bin"
sha256sum "$SW_DIR/firmware.bin"
