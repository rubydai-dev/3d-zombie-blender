#!/bin/bash
# Chạy TRÊN MÁY THUÊ (Ubuntu/Debian, quyền root): cài Blender, thử GPU. render_remote.sh tự gọi file này.
set -euo pipefail
cd "$(dirname "$0")"
VER=5.2.2; SHA=84098912789dc450e95697c4184fb8a90acbe5111c2ba4aede3fecb57806a168
NAME=blender-$VER-linux-x64
if [ ! -f .deps ]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends ca-certificates curl xz-utils procps libx11-6 libxrender1 libxxf86vm1 libxfixes3 libxi6 libxkbcommon0 libsm6 libice6 libgl1 libegl1 libgomp1 libstdc++6 >/dev/null
  touch .deps
fi
if [ ! -x blender/blender ]; then
  curl -fL --retry 5 -sS -o $NAME.tar.xz "https://download.blender.org/release/Blender5.2/$NAME.tar.xz"
  echo "$SHA  $NAME.tar.xz" | sha256sum -c -
  rm -rf unpack; mkdir unpack; tar -xJf $NAME.tar.xz -C unpack; rm -rf blender; mv unpack/$NAME blender; rm -rf unpack $NAME.tar.xz
fi
blender/blender --version | head -1
[ "${1:-}" = "--no-gpu" ] && { echo "SETUP_OK (khong thu GPU)"; exit 0; }
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
# Thử render thật một khung nhỏ: OptiX trước, không được thì CUDA
rm -f device.txt
for D in OPTIX CUDA; do
  rm -rf probe; echo 481 > probe.list
  timeout 600 blender/blender -b h_demo.blend --python render_frames.py -- OUT=probe W=320 S=8 DEVICE=$D LIST=probe.list > probe_$D.log 2>&1 || true
  if [ -s probe/0481.png ] && ! grep -qiE "failed to (create|load|init)|error in|out of memory" probe_$D.log; then echo $D > device.txt; break; fi
  echo "$D khong chay duoc:"; tail -5 probe_$D.log
done
[ -s device.txt ] || { echo "SETUP_FAIL: GPU khong render duoc, hay doi may khac"; exit 1; }
echo "SETUP_OK $(cat device.txt)"
