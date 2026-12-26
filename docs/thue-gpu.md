# Render trên GPU thuê

`render_kit/render_remote.sh` chạy trên máy của bạn (Mac, Linux hoặc Windows, không cần GPU) và điều khiển máy thuê qua SSH: gửi cảnh lên, cài Blender, render, tải từng khung về ngay khi xong rồi ghép MP4. Cần có `blend/h_demo.blend` do `bash build.sh` tạo ra, hoặc chép từ máy khác sang. File này khoảng 100 MB.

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

Bộ script này có từ bản một nhân vật và chưa được chạy thử với cảnh hai zombie. Nên thử bản 960 px trước khi render Full HD.
