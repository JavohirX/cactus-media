#!/bin/bash
# Build the command-line (headless) POV-Ray 3.8.0-beta.2 under Cygwin and
# install it into d:\source\pov-ray\povray-cli (bin/povray, include/, conf).
set -euo pipefail

SRC=/cygdrive/d/source/pov-ray/src/povunix-v3.8.0-beta.2-src
PREFIX=/cygdrive/d/source/pov-ray/povray-cli

cd "$SRC"

# Cygwin fix 1: syspovconfig.h refuses Cygwin with an #error. Enable it with the
# generic POSIX settings plus the GCC SIMD macros the AVX noise code needs.
if grep -q '^    #error "Cygwin detected' unix/povconfig/syspovconfig.h; then
  sed -i 's|^    #error "Cygwin detected.*|    // (local build: Cygwin enabled)\n    #define MACHINE_INTRINSICS_H <x86intrin.h>\n    #define ALIGN32 __attribute__ ((aligned(32)))|' \
    unix/povconfig/syspovconfig.h
fi

./configure \
  COMPILED_BY="local Cygwin build" \
  --prefix="$PREFIX" \
  --with-boost-libdir=/usr/lib \
  --without-openexr \
  --without-x \
  --disable-io-restrictions

# Cygwin fix 2: configure adds -ffast-math. With GCC 14 that breaks POV-Ray,
# which uses infinity (HUGE_VAL) as a "not set" marker: every ray misses and the
# camera rejects its own default angle. Keep -O3 -march=native, drop fast-math.
sed -i 's/ -ffast-math//' Makefile platform/Makefile source/Makefile unix/Makefile vfe/Makefile

make -j"$(nproc)"
make install
"$PREFIX/bin/povray" --version 2>&1 | head -5
