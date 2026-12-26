# Ba người trên phố

Video nháp 11 giây (640×360, 24 hình/giây): ba nhân vật của [`nhom_song/`](../nhom_song/README.md) đi chậm về phía ống kính giữa một con phố bỏ hoang ban ngày, vừa đi vừa nói. Một cú máy lùi liên tục, không nhạc nền, không phụ đề.

**[Xem video nháp](nhap/nhap_360p.mp4)**

> **Chỉ là demo tham khảo, không dùng làm mẫu cho video sau.** Đường, nhà và xe đều là ảnh tĩnh `anh/pho.png` chiếu lên các mặt phẳng, không có model 3D cảnh vật. Các video sau phải dựng cảnh vật bằng model 3D thật, trừ khi chủ project yêu cầu khác.

| Bắt đầu file giọng | Nhân vật (vị trí trong khung) | Lời thoại | File giọng |
|---|---|---|---|
| 0 giây | Vinh, `deo_kinh` (phải) | "Tháng trước giờ này kẹt xe cứng ngắc hà." | `1_vinh` |
| 4,1 giây | Hoàng, `to_con` (trái) | "Ừ. Giờ tao thèm nghe tiếng kèn xe ghê." | `2_hoang` |
| 7,2 giây | Minh, `dan_anh` (giữa), ngước nhìn trời | "Đi lẹ đi. Tắt nắng là tụi nó ra đó." | `3_minh` |

## Dựng lại

Cần máy Mac (bước a dùng `afconvert` có sẵn trong macOS), Blender và MPFB như [README chính](../README.md#cần-có). Phải có sẵn ba model trong `nhom_song/blend/`; nếu chưa có, chạy `bash nhom_song/build.sh` trước.

Chạy từ thư mục gốc của project:

```bash
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
mkdir -p demo_pho/{out,blend,nhap}

# a. Tách xe khỏi ảnh phố, vá nền, trộn âm thanh
"$BLENDER" -b --python-exit-code 1 --python demo_pho/scripts/a_anh_am.py
# b. Dựng cảnh -> demo_pho/blend/pho.blend
"$BLENDER" -b --python-exit-code 1 --python demo_pho/scripts/b_dien.py
# c. Render: <thư mục> <rộng> <số mẫu> <khung đầu> <khung cuối>
"$BLENDER" -b --python-exit-code 1 --python demo_pho/scripts/c_render.py -- out/360p 640 8 1 264
# d. Ghép hình và tiếng: <thư mục khung> <file ra>
"$BLENDER" -b --python-exit-code 1 --python demo_pho/scripts/d_ghep.py -- out/360p nhap/nhap_360p.mp4
```

- Đường dẫn sau dấu `--` tính từ `demo_pho/`.
- Bước a và b chỉ mất vài giây. Bước c mất khoảng 4 giây mỗi khung trên M1 Pro.
- Bị ngắt giữa chừng thì chạy lại đúng lệnh c, các khung đã xong được bỏ qua. Khi đổi cảnh hoặc độ phân giải, dùng thư mục mới để không lẫn khung cũ.
- Bản 480p: đổi `640` thành `854` và dùng thư mục mới, ví dụ `out/480p`.

## Chỉnh sửa

| Muốn đổi | Chỗ sửa | Chạy lại từ bước |
|---|---|---|
| Vị trí, nhịp bước, file giọng của từng người | `CH` trong `b_dien.py` | b |
| Hướng đầu và mắt theo thời gian | `LOOK` trong `b_dien.py` | b |
| Tốc độ đi, nhịp bước | `SPEED`, `STEP` trong `b_dien.py` | b |
| Hướng và độ mạnh của nắng | `EL`, `SUN`, `SKY` trong `b_dien.py` | b |
| Rung máy | mục `máy quay` cuối `b_dien.py` | b |
| Lúc bắt đầu mỗi câu thoại | `t` của `CH` trong `b_dien.py` **và** mốc tương ứng trong `a_anh_am.py` (hai chỗ phải bằng nhau) | a |
| Âm lượng bước chân, ba lô, gió | các số cạnh tên `sfx_...` trong `a_anh_am.py` | a, rồi d |

Độ dài 11 giây (264 khung) nằm ở `SEC` trong `b_dien.py`, `N` trong `a_anh_am.py` và số 264 trong `d_ghep.py`.

**Đổi ảnh phố:** thay `anh/pho.png` thì phải đo lại phối cảnh (`F_`, `VX`, `VY`, `IW`, `IH`, `CZ` và vị trí xe trong `b_dien.py`), và vẽ lại đa giác tách xe (`C` trong `a_anh_am.py`).

## Giọng nói và hiệu ứng

Tạo bằng ElevenLabs API. Script gọi API không được lưu trong project; thông số để tạo lại:

| File | Voice ID |
|---|---|
| `1_vinh` | `DYU5Wti11cvcPXwMXHUf` |
| `2_hoang` | `cvguG4SQfZYZ0wHQTNLF` |
| `3_minh` | `K7ewtjKRNtwwt3lKQ6M0` |

- **Giọng nói:** endpoint `text-to-speech/<voice>/with-timestamps`, model `eleven_v3`, `language_code` là `vi`, `stability` 0.5, thêm `[quietly]` trước câu thoại. Phần `alignment` trả về được lưu thành file `.json` cạnh file `.mp3`; `b_dien.py` cần file này để làm khẩu hình.
- **Hiệu ứng `sfx_...`:** endpoint `sound-generation`, `duration_seconds` 11, `prompt_influence` 0.5.

Khóa API đặt trong file `.env` ở thư mục gốc (`ELEVENLABS_API_KEY=...`), file này không nằm trong git.

## Còn chưa ổn

- Vinh vào lời muộn: file giọng có khoảng 1,8 giây gần như im lặng ở đầu.
- Răng nhìn hơi thưa khi há miệng.
- Nắng trên người còn dịu so với nền.
- Tiếng bước chân không khớp từng bước.
- Vài vật sát lề đường hơi méo ở những giây đầu.

## Giấy phép

Chỉ âm thanh ElevenLabs cần ghi công, vì bản nháp dùng gói miễn phí (cũng không được dùng thương mại). Bản chính thức cần tạo lại giọng nói và hiệu ứng bằng gói trả phí. Ba nhân vật là CC0, ảnh phố tạo bằng AI, đều không cần ghi công. Chi tiết: [CREDITS.md](../CREDITS.md#video-ba-người-trên-phố-demo_pho).
