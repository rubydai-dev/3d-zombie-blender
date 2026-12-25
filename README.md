# Zombie hẻm đêm

Nhân vật zombie 3D và bối cảnh hẻm đêm, dựng gần như hoàn toàn bằng script Python cho Blender: cơ thể, da, vết cắn, quần áo, tóc, bộ xương, biểu cảm, ánh sáng, chuyển động và cả âm thanh.

[![Xem video demo](docs/roar.jpg)](docs/demo.mp4)

**[Xem video demo (13 giây)](docs/demo.mp4)**

| Toàn cảnh | Trung cảnh |
|---|---|
| ![Zombie lê bước trong hẻm](docs/wide.jpg) | ![Zombie tiến lại gần](docs/medium.jpg) |

## Cần có

- [Blender 5.2 LTS](https://www.blender.org/download/lts/) (đã chạy với 5.2.2)
- Tiện ích [MPFB](https://extensions.blender.org/add-ons/mpfb/) 2.0.18, cài trong Blender
- Các gói [asset MakeHuman](https://static.makehumancommunity.org/assets/assetpacks.html), cài qua MPFB: `makehuman_system_assets`, `eyebrows01`, `shirts02`, `pants02`
- `ffmpeg` để ghép video
- GPU: Apple Silicon hoặc NVIDIA

## Dựng lại từ đầu

Repo không chứa file `.blend`. Chạy lần lượt các script dưới đây để tạo lại chúng trong thư mục `blend/`:

```bash
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
mkdir -p blend renders export
for s in a_body_face b1_bake_masks b2_skin_eyes c1_clothes c2_sandals c3_hair c4_assemble d_rig f_expressions e_alley; do
  "$BLENDER" -b --python scripts/$s.py || break
done
```

| Script | Việc |
|---|---|
| `a_body_face.py` | Cơ thể và khuôn mặt |
| `b1_bake_masks.py`, `b2_skin_eyes.py` | Gân, vết cắn, máu, da và mắt |
| `c1_clothes.py` … `c4_assemble.py` | Quần áo, dép tổ ong, tóc, ráp lại |
| `d_rig.py` | Bộ xương theo chuẩn Mixamo |
| `f_expressions.py` | Gầm, nhe răng, chớp mắt, liếc |
| `e_alley.py` | Hẻm đêm, đèn, máy quay |
| `h_demo.py`, `h_sound.py` | Chuyển động và âm thanh của video demo |

Mỗi script có mục `CHỈNH Ở ĐÂY` ở đầu file.

## Render video demo

Tạo `blend/h_demo.blend` (kèm một khung thử), render các khung rồi ghép video:

```bash
"$BLENDER" -b --python scripts/h_demo.py -- OUT=out/test SAVE=1 F=481
"$BLENDER" -b blend/h_demo.blend --python render_kit/render_frames.py -- OUT=out/frames W=960 S=28
bash render_kit/assemble.sh out/frames renders/demo.mp4
```

Bị ngắt giữa chừng thì chạy lại lệnh thứ hai, các khung đã xong được bỏ qua. Bản 960×540 mất khoảng 40 phút tới hơn 1 tiếng trên M1 Pro.

## Render trên GPU thuê

`render_kit/render_remote.sh` chạy trên máy của bạn (Mac, Linux hoặc Windows, không cần GPU) và điều khiển máy thuê qua SSH: gửi cảnh lên, cài Blender, render, tải từng khung về ngay khi xong rồi ghép MP4. Cần có `blend/h_demo.blend` từ bước trên, hoặc chép từ máy khác sang.

**Trên Windows:** cài [Git for Windows](https://git-scm.com/download/win), Blender và ffmpeg (`winget install Gyan.FFmpeg`), rồi chạy mọi lệnh trong **Git Bash**.

**Yêu cầu với máy thuê:** Ubuntu, GPU NVIDIA, SSH quyền root và chép được file qua `scp`. Trên RunPod, dùng địa chỉ **SSH over exposed TCP**.

**Với [SaladCloud](https://portal.salad.com):**

1. Tạo khóa SSH nếu chưa có: `ssh-keygen -t ed25519`. Dán nội dung `~/.ssh/id_ed25519.pub` vào mục **SSH Keys**.
2. Tạo container group với cấu hình:

   | Mục | Giá trị |
   |---|---|
   | Image | `ubuntu:24.04` |
   | Command | `sleep infinity` |
   | Replica | 1 |
   | GPU | RTX 4090 hoặc 3090 |
   | vCPU / RAM / ổ đĩa | 8 / 30 GB / 20 GB |
   | Biến môi trường | `NVIDIA_DRIVER_CAPABILITIES=all` |

3. Khi máy đang chạy, mở instance để lấy lệnh `ssh root@<host> -p <port>`, rồi chạy trên máy của bạn:

   ```bash
   bash render_kit/render_remote.sh <host> <port>              # 1920 px, 64 samples
   bash render_kit/render_remote.sh <host> <port> 960 16       # thử nhanh, rẻ
   ```

4. Khi script báo đã tải đủ khung, **dừng và xóa container group** để ngừng tính tiền.

Máy trên Salad có thể bị ngắt bất cứ lúc nào và mất hết dữ liệu. Khi đó, chạy lại đúng lệnh với host và port mới, chỉ các khung còn thiếu được render.

Đừng để mật khẩu, khóa hay tài khoản đăng nhập trên máy thuê.

## Nguồn và giấy phép

Áo sơ mi của Elvaerwyn (CC BY) và quần của Mindfront (CC BY 4.0) từ MakeHuman Community, đều đã chỉnh sửa. Khi đăng video hoặc ảnh render, cần ghi công theo mẫu trong [CREDITS.md](CREDITS.md).
