# Nhóm còn sống

Ba nam thanh niên Việt Nam chưa nhiễm bệnh, dựng bằng script Blender + MPFB. Toàn bộ asset là CC0.

| File trong `blend/` | Nhân vật | Tuổi | Trang phục | Vũ khí |
|---|---|---|---|---|
| `dan_anh.blend` | Đàn anh, đứng giữa: rắn rỏi, da rám nắng, ria mỏng | 25 | Jacket nâu mở, áo thun xám, quần túi hộp đen | Katana trong bao |
| `to_con.blend` | Bên trái ảnh: to con, tóc húi cua | 21 | Áo field jacket xanh rêu, quần túi hộp đen | Súng trường khóa nòng |
| `deo_kinh.blend` | Bên phải ảnh: mảnh khảnh, tóc mái, đeo kính | 21 | Hoodie xanh navy, quần túi hộp kaki | Shotgun ngắn |

`nhom_song.blend` có cả ba người trong phông studio.

## Dựng lại

```bash
bash nhom_song/build.sh        # tất cả
bash nhom_song/build.sh d2     # chỉ từ bước d2 trở đi
```

| Bước | Script | Sửa gì ở đây |
|---|---|---|
| | `nhan_vat.py` | Vóc dáng, nét mặt, màu da, kiểu tóc của từng người |
| a, b | `a_nguoi.py`, `b_toc.py` | Vật liệu da, cách mọc tóc, lông mày, ria |
| c | `c_dang.py` | Dáng đứng, vị trí tay và vũ khí |
| d1 | `d1_vai.py` | Độ rộng, chiều dài áo quần, mô phỏng vải |
| d2 | `d2_chi_tiet.py` | Màu vải, túi, cúc, khóa kéo, ba lô, ủng, kính |
| e | `e_canh.py` | Chỗ đứng, đèn, máy quay |
| | `vu_khi.py` | Hình dạng vũ khí |

## Diễn hoạt

Mỗi người có một rig Mixamo tên `<id>_Khung_xuong` (tên xương `mixamorig:...`, giống hai zombie). Vũ khí gắn vào xương bàn tay: súng ở tay phải, katana ở tay trái. Dáng lưu sẵn là dáng cầm vũ khí; xóa dáng (Pose > Clear Transform > All) để về tư thế nghỉ.
