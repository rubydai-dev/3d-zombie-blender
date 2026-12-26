#!/bin/bash
# Dựng 3 nhân vật còn sống -> blend/to_con.blend, dan_anh.blend, deo_kinh.blend, nhom_song.blend
#   bash build.sh            dựng tất cả
#   bash build.sh d2         chỉ làm lại từ bước d2 (a, b, c, d1, d2 hoặc e)
#   RONG=1920 MAU=96 bash build.sh e     đổi độ rộng ảnh và số mẫu render
set -uo pipefail
cd "$(dirname "$0")"
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; TU=${1:-a}
[ -x "$BLENDER" ] || command -v "$BLENDER" >/dev/null || { echo "Không thấy Blender. Đặt biến BLENDER=<đường dẫn>."; exit 1; }
case $TU in a|b|c|d1|d2|e) ;; *) echo "Bước không hợp lệ: $TU"; exit 1;; esac
mkdir -p blend renders out
step() { local s=$1; shift; local log="out/$s${1:+_$1}.log"; "$BLENDER" -b --python-exit-code 1 --python "scripts/$s.py" -- "$@" >"$log" 2>&1 || { echo "LỖI ở $s $*, xem nhom_song/$log"; grep -E 'Error|Thiếu' "$log" | tail -3; return 1; }; echo "xong $s ${1:-}"; }
nguoi() { local go=0 s; for s in a_nguoi b_toc c_dang d1_vai d2_chi_tiet; do [ "${s%%_*}" = "$TU" ] && go=1; [ $go = 0 ] || step $s "$1" || return 1; done; }
if [ "$TU" != e ]; then
  P=(); for c in to_con dan_anh deo_kinh; do nguoi $c & P+=($!); done
  ok=1; for p in "${P[@]}"; do wait $p || ok=0; done; [ $ok = 1 ] || exit 1
fi
step e_canh "${RONG:-1920}" "${MAU:-64}" && echo "Đã có blend/nhom_song.blend và renders/nhom_song.png"
