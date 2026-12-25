# Nguồn và giấy phép

Tra ngày 25/12/2026. Nguồn: https://static.makehumancommunity.org/assets/assetpacks.html

## Công cụ
| Tên | Phiên bản | Giấy phép |
|---|---|---|
| Blender | 5.2.2 LTS | GPL (không áp lên ảnh/video render) |
| MPFB | 2.0.18 | Mã nguồn GPL-3.0-or-later; asset lõi CC0 |

| Rig Mixamo | kèm MPFB 2.0.18 | CC0 (asset lõi) |
| Chuyển động Mixamo (khi bạn tải về) | Adobe | Miễn phí bản quyền cho phim, kể cả thương mại; không bắt buộc ghi công; không được phát tán file chuyển động gốc. https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html |

## Asset đang dùng trong nhân vật
| Asset | Tác giả | Pack | Giấy phép |
|---|---|---|---|
| Lưới cơ thể và target khuôn mặt | MakeHuman | kèm MPFB | CC0 |
| Da `young_asian_male` | MakeHuman | makehuman_system_assets | CC0 |
| Mắt `high-poly` | MakeHuman | makehuman_system_assets | CC0 |
| Răng `teeth_base`, lưỡi `tongue01` | MakeHuman | makehuman_system_assets | CC0 |
| Lông mi `eyelashes01` | MakeHuman | makehuman_system_assets | CC0 |
| Lông mày `mindfront_eyebrows_05` | Mindfront | eyebrows01 | CC0 |
| Sơ mi `elvs_male_shirt_untucked_bd1` (đã sửa: nới eo, mô phỏng nếp, vật liệu mới, rách, máu) | Elvaerwyn | shirts02 | **CC-BY** |
| Quần `mindfront_male_trousers_2` (đã sửa: màu, bụi đất) | Mindfront | pants02 | **CC-BY 4.0** |

## Dán vào mô tả video YouTube (bắt buộc vì có asset CC-BY)
```
3D assets (modified):
"elvs_male_shirt_untucked_bd1" by Elvaerwyn, CC BY
"mindfront_male_trousers_2" by Mindfront, CC BY 4.0 - https://creativecommons.org/licenses/by/4.0/
Source: MakeHuman Community asset packs - https://static.makehumancommunity.org/assets/assetpacks.html
```

## Tự dựng bằng script (không dùng asset ngoài)
- Gân, máu khô, vết cắn, quầng mắt, mảng bầm: `scripts/b1_bake_masks.py`, `scripts/b2_skin_eyes.py`
- Dép tổ ong: `scripts/c2_sandals.py`; tóc: `scripts/c3_hair.py`; vết rách, bẩn, máu trên áo: `scripts/c1_clothes.py`, `scripts/c4_assemble.py`

- Biểu cảm gầm, gằn, há miệng, nhắm mắt: `scripts/f_expressions.py`, kết hợp từ các target biểu cảm kèm MPFB (CC0)
- Bối cảnh hẻm đêm, đèn, đồ vật: `scripts/e_alley.py` (toàn bộ hình khối và vật liệu tự dựng)

## Đã cài, chưa dùng
| Pack | Giấy phép |
|---|---|
| skins02, eyelashes01 (pack của Mindfront) | CC0 |
| Các mẫu khác trong shirts02, pants02 | CC-BY: phải ghi tên tác giả nếu dùng |
