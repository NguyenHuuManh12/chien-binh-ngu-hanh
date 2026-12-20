# ⚔️ Chiến Binh Ngũ Hành: Kẻ Được Triệu Hồi

> Game **2D Top-Down Isekai Action RPG** phong cách pixel-art viết bằng **Python** & **Pygame**, tích hợp điều khiển **2 tay qua webcam** bằng **MediaPipe HandLandmarker** (tay trái làm Analog Joystick di chuyển, tay phải chọn hệ & kết ấn Ngũ Hành), kèm bàn phím dự phòng.

---

## 📸 Hình ảnh / Demo
<!-- Bạn có thể bỏ ảnh chụp màn hình vào thư mục docs/ rồi mở comment dưới đây -->
<!-- ![Gameplay Preview](docs/preview.png) -->
- **Video demo / Bản phát hành:** *(Đính kèm link YouTube/Drive hoặc mục GitHub Releases tại đây)*

---

## ✨ Điểm nổi bật & Kỹ thuật
- **Điều khiển 2 tay đa luồng (Computer Vision):**
  - Chạy luồng camera riêng (`gesture.py`) kết hợp **OpenCV** và **MediaPipe HandLandmarker** để không làm tụt FPS game.
  - Hỗ trợ **Analog Joystick** trên tay di chuyển (có `deadzone`, làm mượt vector, hỗ trợ lật gương camera).
  - Nhận diện cử chỉ tay kết ấn bao gồm số ngón (`0–5`) và các dáng đặc trưng: **Like**, **Rock & Roll**, **3 ngón giữa chụm lại**.
- **Hệ thống chiến đấu Ngũ Hành (5 nguyên tố – 10 kỹ năng):**
  - Mỗi nguyên tố (**Hỏa, Mộc, Thủy, Kim, Thổ**) có bộ thao tác tay kết ấn 3 bước và 2 kỹ năng riêng biệt kèm hiệu ứng trạng thái (cháy, hồi máu/mana, trói chân, khiên chặn đòn, choáng, giáp đá...).
- **Cơ chế Boss lớp nguyên tố & Tương khắc:**
  - Boss có khả năng tạo **lớp nguyên tố** bảo vệ, cường hóa đòn đánh theo đúng nguyên tố đó và giảm sát thương từ hệ không khắc chế.
  - Người chơi phải dùng **đúng nguyên tố tương khắc** để phá lớp, gây choáng/mất phòng thủ tạm thời rồi dồn sát thương.
- **Tích hợp tài nguyên Pixel-Art & Fallback an toàn:**
  - Quản lý tập trung qua `asset_loader.py` với bộ cache tối ưu cho `element_icons`, `skill_art` và `pixel_art`.
  - Tự động giữ nét pixel khi scale và có cơ chế fallback vẽ thủ công nếu thiếu file hoặc chạy với cờ `--no-assets`.

---

## 🖐️ Cơ chế kết ấn 5 nguyên tố

| Nguyên tố | Chiêu 1 | Chiêu 2 |
| :--- | :--- | :--- |
| **Hỏa** | `Nắm (0)` → `2 ngón` → `Nắm (0)` *(Thương lửa)* | `Nắm (0)` → `Nắm (0)` → `5 ngón` *(Phun lửa)* |
| **Mộc** | `Like` → `Nắm (0)` → `2 ngón` *(Sinh khí thiên nhiên)* | `5 ngón` → `Nắm (0)` → `5 ngón` *(Vùng dây leo)* |
| **Thủy** | `1 ngón` → `2 ngón` → `1 ngón` *(Thủy kiếm khí)* | `Nắm (0)` → `Nắm (0)` → `Rock & Roll` *(Rồng nước)* |
| **Kim** | `1 ngón` → `1 ngón` → `1 ngón` *(Mưa kiếm khí)* | `3 ngón giữa chụm lại` *(Khiên kim loại)* |
| **Thổ** | `Nắm (0)` → `2 ngón` → `5 ngón` *(Sóng đất)* | `Nắm (0)` → `Nắm (0)` → `Nắm (0)` *(Giáp đất đá)* |

### Vòng tương khắc phá lớp Boss
- **Thủy** khắc **Hỏa**
- **Thổ** khắc **Thủy**
- **Mộc** khắc **Thổ**
- **Kim** khắc **Mộc**
- **Hỏa** khắc **Kim**

---

## 🚀 Cài đặt & Chạy game

### Yêu cầu
- Python **3.10+** (khuyến nghị)
- Webcam (tùy chọn; có thể chạy bằng bàn phím với cờ `--no-cam`)

### 1. Cài thư viện
```bash
pip install -r ngu_hanh/requirements.txt
