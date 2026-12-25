#!/bin/bash
# Chạy TRÊN MÁY CỦA BẠN (Mac, Linux, hoặc Windows với Git Bash): gửi cảnh lên máy thuê, render, kéo từng khung về, ghép MP4.
#   bash render_kit/render_remote.sh <host> <port> [rộng=1920] [samples=64] [số tiến trình=2]
# Máy thuê bị ngắt giữa chừng: chạy lại đúng lệnh với host/port mới, chỉ render khung còn thiếu.
set -u
[ $# -ge 2 ] || { sed -n 2,5p "$0"; exit 2; }
HOST=$1; PORT=$2; W=${3:-1920}; S=${4:-64}; JOBS=${5:-2}
cd "$(dirname "$0")/.." || exit 1
BLEND=blend/h_demo.blend; OUT=out/frames_${W}_s$S; R=/root/render; KEEP="-o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=4"
[ -f $BLEND ] || { echo "Thiếu $BLEND (xem README, phần Dựng lại từ đầu)"; exit 1; }
mkdir -p "$OUT"; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
# SSH của Salad luôn trả mã thoát 1, nên chỉ tin vào nội dung in ra
run() { ssh $KEEP -o BatchMode=yes -p "$PORT" "root@$HOST" -- "$1" 2>&1; }
missing() { for f in $(seq 1 108) $(seq 201 272) $(seq 401 508); do p=$(printf %04d "$f"); [ -s "$OUT/$p.png" ] || echo "$f"; done; }
missing > "$T/frames.list"; N=$(wc -l < "$T/frames.list" | tr -d ' ')
if [ "$N" -gt 0 ]; then
  echo "Còn $N khung cần render ($W px, $S samples)."
  echo "Kết nối (lần đầu SSH hỏi: so fingerprint với trang thuê máy rồi gõ yes)…"
  ssh $KEEP -p "$PORT" "root@$HOST" -- "mkdir -p $R/$OUT && echo KET_NOI_OK" 2>&1 | tee "$T/c"; grep -q KET_NOI_OK "$T/c" || { echo "Không kết nối được."; exit 1; }
  echo "Gửi cảnh lên…"
  scp $KEEP -P "$PORT" "$BLEND" render_kit/render_frames.py render_kit/remote_setup.sh "$T/frames.list" "root@$HOST:$R/" || true
  WANT=$(wc -c < "$BLEND" | tr -d ' '); run "echo SIZE=\$(wc -c < $R/h_demo.blend | tr -d ' ')" | grep -q "SIZE=$WANT\$" || { echo "Gửi file chưa đủ, hãy chạy lại."; exit 1; }
  echo "Cài Blender và thử GPU (vài phút)…"
  run "bash $R/remote_setup.sh" | tee "$T/setup"; grep -q "^SETUP_OK" "$T/setup" || { echo "Cài đặt lỗi."; exit 1; }
  run "pkill -x blender; sleep 1; cd $R; rm -f $OUT/part_* w*.log; for i in \$(seq 0 $((JOBS - 1))); do setsid nohup blender/blender -b h_demo.blend --python render_frames.py -- OUT=$OUT W=$W S=$S DEVICE=\$(cat device.txt) LIST=frames.list PART=\$i/$JOBS > w\$i.log 2>&1 < /dev/null & done; echo STARTED" | grep -q STARTED || { echo "Không khởi động được render."; exit 1; }
  BAD=0; START=$(date +%s)
  while :; do
    sleep "${POLL:-15}"; run "cd $R && echo ALIVE=\$(pgrep -xc blender); ls $OUT; echo LIST_END" > "$T/ls"
    if ! grep -q LIST_END "$T/ls"; then
      BAD=$((BAD + 1)); echo "Mất kết nối ($BAD/8)…"
      [ $BAD -ge 8 ] && { echo "Máy thuê đã bị ngắt. Lấy host/port mới rồi chạy lại, khung đã tải vẫn còn."; exit 1; }; continue
    fi
    BAD=0; : > "$T/get"
    for p in $(tr -d '\r' < "$T/ls" | grep -oE '^[0-9]{4}\.png$'); do [ -s "$OUT/$p" ] || echo "get $R/$OUT/$p \"$T/$p\"" >> "$T/get"; done
    if [ -s "$T/get" ]; then
      sftp $KEEP -q -o BatchMode=yes -P "$PORT" -b "$T/get" "root@$HOST" > /dev/null 2>&1
      # chỉ nhận khung tải trọn vẹn (PNG kết thúc bằng IEND)
      for p in "$T"/????.png; do [ -f "$p" ] || continue; if tail -c 12 "$p" | grep -aq IEND; then mv "$p" "$OUT/"; else rm -f "$p"; fi; done
    fi
    LEFT=$(missing | wc -l | tr -d ' '); DONE=$((N - LEFT)); EL=$(($(date +%s) - START))
    [ "$DONE" -gt 0 ] && echo "Đã tải $DONE/$N khung, còn khoảng $((EL * LEFT / DONE / 60 + 1)) phút"
    [ "$LEFT" -eq 0 ] && break
    if grep -q "ALIVE=0" "$T/ls" && [ ! -s "$T/get" ]; then echo "Render dừng sớm, nhật ký:"; run "tail -n 8 $R/w*.log"; exit 1; fi
  done
  echo; echo ">>> ĐÃ TẢI ĐỦ KHUNG. HÃY XÓA MÁY THUÊ NGAY ĐỂ NGỪNG TÍNH TIỀN. <<<"; echo
fi
bash render_kit/assemble.sh "$OUT" "renders/zombie_demo_$W.mp4"
