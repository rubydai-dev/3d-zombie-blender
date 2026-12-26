# Chỉnh sửa nhân vật và cảnh quay

Các biến dưới đây nằm trong mục `CHỈNH Ở ĐÂY` ở đầu mỗi file, trừ khi có ghi chú khác.

## Nhân vật

Sửa xong chạy `bash build.sh`.

| Muốn đổi | Zombie nam | Zombie nữ | Biến |
|---|---|---|---|
| Gương mặt, vóc dáng | `nam/scripts/a_body_face.py` | `nu/scripts/a_body_face.py` | `FACE`, `MACRO` |
| Vết cắn, máu quanh miệng | `nam/scripts/b1_bake_masks.py` | `nu/scripts/b1_bake_masks.py` | `BITE_SIDE`, `BITE_SIZE`, `MOUTH_BLOOD`; riêng nữ có `BITE_ALONG` |
| Màu da, mắt | `nam/scripts/b2_skin_eyes.py` | `nu/scripts/b2_skin_eyes.py` | `SKIN`, `EYE` |
| Tóc | `nam/scripts/c3_hair.py` | `nu/scripts/c3_hair.py` | nam: `LEN_TOP`, `LEN_SIDE`; nữ: `DROP`, `VOLUME`, `WAVE` |
| Trang phục | `nam/scripts/c1_outfits.py` | `nu/scripts/c1_clothes.py` | nam: `OUTFITS`; nữ: `LONGER`, `CHECK` |
| Màu áo, quần, giày, tóc | `nam/scripts/c1_outfits.py` | `nu/scripts/c4_assemble.py` | nam: `OUTFITS`; nữ: `RED`, `JEANS_TINT`, `SHOE_WHITE`, `HAIR_BLOND` |
| Biểu cảm gầm, gằn | `nam/scripts/f_expressions.py` | `nu/scripts/f_expressions.py` | `EXPR` |

**Đổi trang phục nam:** trong `build.sh`, thay `ao_thun` bằng `somi_trang`, `somi_soc` hoặc `vest`.

**Con hẻm và ánh sáng** lấy từ `nam/scripts/e_alley.py`: `LAMP_COLOR`, `FOG`, `EXPOSURE`. File `nu/scripts/e_alley.py` chỉ dùng để đặt tư thế cho nữ, sửa ở đó không đổi con hẻm trong video.

## Chuyển động và máy quay

Sửa xong chạy `bash build.sh ghep`.

| Muốn đổi | File | Biến |
|---|---|---|
| Nam lệch trái bao nhiêu | `scripts/h_nam.py` | `LECH` |
| Nữ lệch phải, lùi sau bao nhiêu ở từng cảnh | `scripts/h_nu.py` | `SAU` |
| Nữ trễ nhịp hơn nam | `scripts/h_nu.py` và `scripts/h_sound.py` | `TRE` (hai file phải bằng nhau) |
| Lúc chớp mắt, liếc, gằn, gầm | `scripts/h_nam.py`, `scripts/h_nu.py` | `T_BLINK`, `T_GLANCE`, `T_SNARL`, `T_ROAR` |
| Sải bước | `scripts/h_nam.py`, `scripts/h_nu.py` | `STRIDE` |
| Độ đung đưa của tóc nữ | `scripts/h_nu.py` | `HAIR_K`, `HAIR_C`, `HAIR_FOLLOW` (giữa file) |
| Góc máy | `scripts/h_nam.py` | các dòng `keycam(...)` trong vòng lặp `SHOTS` |

Âm thanh khớp cứng với nhịp bước và lúc gầm. Nếu đổi `T_ROAR`, sửa cả `R0` trong `scripts/s_nam.py` hoặc `scripts/s_nu.py`.

## Độ dài cảnh

| Cảnh | Khung hình |
|---|---|
| 1. Toàn cảnh | 1–108 |
| 2. Trung cảnh | 201–272 |
| 3. Cận cảnh | 401–508 |

Các con số này lặp lại ở `SHOTS` (`h_nam.py`, `h_nu.py`), `RANGES` (`render_frames.py`), hàm `missing` (`render_remote.sh`) và số 288 trong `assemble.sh`. Muốn đổi độ dài thì sửa đủ các chỗ, và chỉnh lại mốc thời gian trong `s_nam.py`, `s_nu.py`.
