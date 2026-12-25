#!/bin/bash
# Ghép khung hình + âm thanh thành MP4:  bash render_kit/assemble.sh <thư mục khung> <ra.mp4>
set -euo pipefail
[ $# -eq 2 ] || { sed -n 2p "$0"; exit 2; }
HERE=$(cd "$(dirname "$0")/.." && pwd); SRC=$(cd "$1" && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
# Python có numpy: ưu tiên bản kèm Blender (Mac, Windows), sau đó tới Python của máy
BPY=""
for p in "${BLENDER_PYTHON:-}" /Applications/Blender.app/Contents/Resources/*/python/bin/python3* "/c/Program Files/Blender Foundation"/*/*/python/bin/python.exe python3 python; do
  [ -n "$p" ] && "$p" -c "import numpy" >/dev/null 2>&1 && { BPY=$p; break; }
done
[ -n "$BPY" ] || { echo "Cần Blender, hoặc Python có numpy (pip install numpy)."; exit 1; }
command -v ffmpeg >/dev/null || { echo "Thiếu ffmpeg (Mac: brew install ffmpeg, Windows: winget install Gyan.FFmpeg)."; exit 1; }
i=0; for f in "$SRC"/[0-9][0-9][0-9][0-9].png; do i=$((i + 1)); ln -s "$f" "$T/$(printf %04d $i).png"; done
[ $i -eq 288 ] || { echo "Mới có $i/288 khung, chưa ghép."; exit 1; }
"$BPY" "$HERE/scripts/h_sound.py" "$T/sound.wav"; mkdir -p "$(dirname "$2")"
ffmpeg -v error -y -framerate 24 -i "$T/%04d.png" -i "$T/sound.wav" -filter_complex "[0]tpad=stop_mode=add:stop_duration=1:color=black,noise=alls=4:allf=t,format=yuv420p[v];[1]volume=-0.6dB[a]" \
  -map "[v]" -map "[a]" -t 13 -c:v libx264 -crf 17 -preset slow -c:a aac -b:a 192k -map_metadata -1 -movflags +faststart "$2"
echo "Xong: $2"
