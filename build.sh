#!/bin/bash
# Dựng toàn bộ cảnh hai zombie từ đầu -> blend/h_demo.blend (chưa render video)
#   bash build.sh          dựng tất cả
#   bash build.sh ghep     chỉ làm lại chuyển động và ghép cảnh (khi chỉ sửa scripts/)
set -euo pipefail
cd "$(dirname "$0")"
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
[ -x "$BLENDER" ] || command -v "$BLENDER" >/dev/null || { echo "Không thấy Blender. Đặt biến BLENDER=<đường dẫn>."; exit 1; }
mkdir -p out blend {nam,nu}/{blend,textures,renders}

step() {  # step <thư mục> <script> [tham số...]
  local dir=$1 s=$2; shift 2; local log=out/build_${dir//[^a-z]/}_$s.log
  "$BLENDER" -b --python-exit-code 1 --python "$dir/scripts/$s.py" -- "$@" >"$log" 2>&1 || { echo "LỖI ở $dir/scripts/$s.py, xem $log"; grep -E 'Error|Thiếu' "$log" | tail -3; return 1; }
  echo "xong $dir/scripts/$s.py"
}
# "none" = không render ảnh duyệt
nam() { step nam a_body_face && step nam b1_bake_masks && step nam b2_skin_eyes none && step nam c2_sandals && step nam c3_hair && step nam c1_outfits ao_thun save && step nam d_rig none && step nam f_expressions none && step nam e_alley none; }
nu() { step nu a_body_face && step nu b1_bake_masks && step nu b2_skin_eyes none && step nu c1_clothes && step nu c3_hair && step nu c4_assemble none && step nu d_rig none && step nu f_expressions none && step nu e_alley none; }

if [ "${1:-}" != ghep ]; then
  nam & P=$!
  nu & Q=$!
  ok=1; wait $P || ok=0; wait $Q || ok=0
  [ $ok = 1 ] || exit 1
fi
step . h_nam; step . h_nu; step . ghep
echo "Đã có blend/h_demo.blend"
