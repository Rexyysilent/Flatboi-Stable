#!/usr/bin/env bash
# Build isolated trees from a local Git checkout. Never patch the user's checkout.
set -euo pipefail
if (( $# < 2 )); then echo "Usage: bash tools/build.sh VILLA_CLONE NEW_DIR [extra CMake flags...]" >&2; exit 2; fi
base=$(cd "$(dirname "$0")/.." && pwd)
src=$(cd "$1" && pwd)
mkdir -- "$2"
dest=$(cd "$2" && pwd)
shift 2
pin=659e2fadb836d44063ed831d85517154ec852f11
git -C "$src" cat-file -e "$pin^{commit}"
python3 -B "$base/tools/verify.py"
for arm in stable slim; do
  tree="$dest/$arm-src"
  build="$dest/$arm-build"
  git clone --no-hardlinks --no-checkout -- "$src" "$tree"
  git -C "$tree" checkout --detach "$pin"
  if [[ $arm == stable ]]; then
    git -C "$tree" apply --check --whitespace=error "$base/flatboi-stable-v1.patch"
    git -C "$tree" apply --whitespace=error "$base/flatboi-stable-v1.patch"
    python3 -B "$base/tools/verify.py" --tree "$tree"
  fi
  cmake -G Ninja -S "$tree/volume-cartographer" -B "$build" \
    -DCMAKE_BUILD_TYPE=Release -DVC_GIT_SHA1="$pin" -DVC_BUILD_APPS=OFF \
    -DVC_BUILD_FLATBOI=ON -DVC_BUILD_PYTHON=OFF -DVC_READER_ENABLE_CUDA=OFF \
    -DVC_OBJECT_STORE_BUILD_SERVER=OFF -DVC_USE_PCH=OFF -DVC_USE_LTO=OFF \
    -DVC_DEBUG_INFO=OFF -DFLATBOI_BUILD_SLIM_TESTS=ON -DVC_MARCH_NATIVE=OFF \
    -DVC_BUILD_FIBERLETS=OFF "$@"
  cmake --build "$build" --parallel "${JOBS:-2}" --target flatboi test_slim_assembly
  cmake --build "$build" --target check_slim_assembly
  test -x "$build/bin/flatboi"
  sha256sum "$build/bin/flatboi"
done
