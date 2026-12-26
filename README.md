# Zombie hẻm đêm

Hai zombie 3D lê bước trong một con hẻm đêm: nam đi trước, nữ theo sau, rồi cả hai cùng gầm. Nhân vật, bối cảnh, chuyển động và âm thanh được dựng bằng script Python cho Blender. Toàn bộ asset của video này là CC0, **không cần ghi công** khi đăng.

[![Xem video demo](docs/canh3.jpg)](docs/demo.mp4)

**[Xem video demo (13 giây, bản xem thử 360p)](docs/demo.mp4)**

| Toàn cảnh | Trung cảnh |
|---|---|
| ![Hai zombie đi vào hẻm](docs/canh1.jpg) | ![Hai zombie tiến lại gần](docs/canh2.jpg) |

## Video thứ hai: Ba người trên phố

[![Ba người cầm vũ khí đi giữa con phố bỏ hoang](docs/pho.jpg)](demo_pho/nhap/nhap_360p.mp4)

**[Xem video nháp (11 giây, 360p, có lời thoại)](demo_pho/nhap/nhap_360p.mp4)**

> **Chỉ là demo tham khảo, không dùng làm mẫu cho video sau.** Cảnh phố không phải model 3D mà là một ảnh tĩnh, chỉ ba nhân vật là 3D. Các video sau phải dựng cảnh vật bằng model 3D thật, trừ khi chủ project yêu cầu khác.

Ba thanh niên chưa nhiễm bệnh thận trọng đi giữa một con phố Việt Nam bỏ hoang ban ngày: Hoàng bên trái, Minh ở giữa, Vinh bên phải. Họ nhắc lại chuyện kẹt xe ngày trước, rồi Minh giục cả nhóm đi nhanh trước khi tắt nắng.

- **Góc quay:** góc nhìn thứ ba, một cú máy liên tục ở tầm mắt, lùi dần trước mặt ba người.
- **Bối cảnh:** một ảnh phố tĩnh tạo bằng AI, chiếu lên vài mặt phẳng (đường, hai dãy nhà, xe) để tạo cảm giác chiều sâu.
- **Âm thanh:** giọng nói tiếng Việt, tiếng bước chân, ba lô và gió tạo bằng ElevenLabs. Bản nháp dùng gói miễn phí nên cần ghi công ElevenLabs khi đăng.

Lời thoại, cách dựng lại và chỉnh sửa: [demo_pho/README.md](demo_pho/README.md). Các phần dưới đây dành cho video zombie.

## Cần có

- [Blender 5.2 LTS](https://www.blender.org/download/lts/) (đã chạy với 5.2.2)
- Tiện ích [MPFB](https://extensions.blender.org/add-ons/mpfb/) 2.0.18, cài trong Blender
- Hai gói [asset MakeHuman](https://static.makehumancommunity.org/assets/assetpacks.html), cài qua MPFB: `makehuman_system_assets`, `eyebrows01`
- `ffmpeg` để ghép video
- GPU: Apple Silicon hoặc NVIDIA

## Làm video

**1. Dựng cảnh.** Tạo `blend/h_demo.blend`, mất khoảng 1,5 phút trên M1 Pro:

```bash
bash build.sh
```

Nếu Blender không nằm ở vị trí mặc định trên Mac, chạy `BLENDER=<đường dẫn tới blender> bash build.sh`.

**2. Render 288 khung hình:**

```bash
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b blend/h_demo.blend --python render_kit/render_frames.py -- OUT=out/360p W=640 S=12
```

| Bản | Tham số | Thời gian trên M1 Pro |
|---|---|---|
| Xem thử 360p | `W=640 S=12` | khoảng 30 phút |
| 486p | `W=864 S=16` | khoảng 50 phút (ước tính) |
| Full HD | `W=1920 S=64` | lâu hơn nhiều, nên [thuê GPU](docs/thue-gpu.md) |

Bị ngắt giữa chừng thì chạy lại đúng lệnh đó, các khung đã xong được bỏ qua. Khi đổi cảnh hoặc độ phân giải, dùng thư mục `OUT` mới để không lẫn khung cũ.

**3. Ghép video và âm thanh:**

```bash
bash render_kit/assemble.sh out/360p renders/demo.mp4
```

## Chỉnh sửa

Mỗi script có mục `CHỈNH Ở ĐÂY` ở đầu file. Bảng tra từng phần nằm ở [docs/chinh-sua.md](docs/chinh-sua.md).

- Sửa nhân vật (`nam/`, `nu/`): chạy lại `bash build.sh`.
- Chỉ sửa chuyển động, máy quay (`scripts/`): chạy `bash build.sh ghep` cho nhanh.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `nam/scripts/` | Zombie nam: áo thun trắng dính máu, quần jean, dép tổ ong, vết cắn ở cổ |
| `nu/scripts/` | Zombie nữ: tóc nhuộm vàng, croptop caro, quần jean, giày trắng, vết cắn ở cẳng tay trái |
| `nhom_song/` | Ba nhân vật nam chưa nhiễm bệnh, xem [hướng dẫn riêng](nhom_song/README.md) |
| `demo_pho/` | Video ba người vừa đi vừa nói trên phố, xem [hướng dẫn riêng](demo_pho/README.md) |
| `scripts/` | Chuyển động, ghép hai nhân vật, âm thanh |
| `render_kit/` | Render khung hình, ghép video, render trên GPU thuê |
| `docs/` | Video demo, ảnh và hướng dẫn |

Các thư mục `blend/`, `textures/`, `renders/`, `out/` do script tạo ra và không nằm trong git. Các ảnh trong `demo_pho/anh/`, trừ `pho.png`, cũng vậy.

## Giấy phép asset

Mọi asset của video zombie và của ba nhân vật đều là CC0. Riêng `demo_pho/` có thêm ảnh phố tạo bằng AI (không cần ghi công) và âm thanh ElevenLabs (bản nháp dùng gói miễn phí, cần ghi công). Danh sách nguồn: [CREDITS.md](CREDITS.md).
