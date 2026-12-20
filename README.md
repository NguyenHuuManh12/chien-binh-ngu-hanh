# Chiến Binh Ngũ Hành: Kẻ Được Triệu Hồi

Game hành động Pygame, 2D nhìn từ trên xuống, lấy cảm hứng từ Ngũ Hành (Hỏa, Thủy, Mộc, Kim, Thổ).
Bạn điều khiển bằng **hai tay**: một tay lái nhân vật (Joystick), tay còn lại **kết ấn** trước webcam để chọn nguyên tố và tung chiêu.

## Tính năng chính
- **Điều khiển 2 tay**: Joystick di chuyển + nhận diện cử chỉ kết ấn bằng webcam (MediaPipe). Có thể chơi bằng bàn phím khi không có webcam.
- **5 nguyên tố, 10 chiêu thức**, mỗi hệ có 2 chiêu:

| Hệ | Chiêu 1 | Chiêu 2 |
|---|---|---|
| Hỏa | Song Hỏa Cầu | Phun Lửa |
| Thủy | Sóng Thần | Mưa Băng |
| Mộc | Gai Xuyên Tâm | Rừng Trói |
| Kim | Vạn Kiếm | Phi Kiếm Truy Hồn |
| Thổ | Địa Chấn | Kim Cang Thuẫn |

- Quái thường, quái bắn, tinh anh và boss (Ma Vương), có trạng thái đòn đánh riêng.
- Luồng cốt truyện theo chương, bản đồ chống kẹt, âm thanh, HUD `1-000`.
- **Pixel art PNG riêng** (không sinh bằng code), tự động dùng bản vẽ tay nếu thiếu file.

## Cài đặt
Cần Python 3.10+.

```
pip install -r requirements.txt
```
Gồm: `pygame-ce`, `mediapipe`, `opencv-contrib-python`, `numpy`.

## Chạy game
```
python main.py                       # toàn màn hình, dùng webcam
python main.py --windowed            # chạy trong cửa sổ
python main.py --windowed --no-cam   # không dùng webcam (chơi bằng bàn phím)
python main.py --no-assets           # tắt ảnh PNG, dùng cách vẽ thủ công
```

## Điều khiển
**Kết ấn bằng webcam**: nắm đấm (ấn khởi) rồi giơ 1 đến 5 ngón để chọn nguyên tố. Mỗi hệ có hai chuỗi ấn:

- Nắm - 2 ngón - Nắm: chiêu 1
- Nắm - 5 ngón - Nắm: chiêu 2

Chuỗi có thể đổi trong `config.py` (`SEQUENCES`). Game tự báo lỗi nếu chuỗi vi phạm luật (động tác đầu phải là nắm đấm, hai động tác liền nhau phải khác nhau, hai chuỗi của một hệ phải khác nhau).

**Bàn phím / chuột**
| Phím | Tác dụng |
|---|---|
| `1`-`5` | Chọn nguyên tố |
| `Z` / `X` / `C` | Nhập từng bước ấn (nắm / 2 ngón / 5 ngón) |
| `F` / `V` | Tung nhanh chiêu 1 / chiêu 2 |
| `Space` hoặc chuột trái | Đánh thường (giữ thế chọn hệ cũng tự đánh) |
| `P` / `Esc` | Tạm dừng |
| `F11` | Bật/tắt toàn màn hình |
| `T` (ở sảnh) | Mở bản đồ di chuyển giữa các vùng |

## Cấu trúc thư mục
```
ngu_hanh/
├─ main.py          Vòng lặp chính, cốt truyện, trạng thái game
├─ config.py        Hằng số, danh sách chiêu (SKILLS), chuỗi ấn (SEQUENCES)
├─ player.py        Nhân vật chính
├─ enemies.py       Quái, quái bắn, tinh anh, boss, totem
├─ combat.py        Xử lý chiêu thức, đạn, vùng, hiệu ứng
├─ elements.py      Chọn nguyên tố, nhập ấn từ bàn phím
├─ gesture.py       Nhận diện cử chỉ webcam
├─ ui.py            Vẽ HUD, thanh nguyên tố, nhân vật, quái, hiệu ứng
├─ art.py           Vẽ thủ công (dùng làm fallback)
├─ asset_loader.py  Nạp PNG, cache, fallback
├─ story.py / scene.py / world.py / wilds.py / menu.py / sound.py / fx.py
└─ assets/
   ├─ pixel_art/      hero, quái, boss, đạn, hiệu ứng, khiên, đèn thiêng...
   ├─ skill_art/      art của 10 chiêu thức (1x và các bản phóng x4..x10)
   └─ element_icons/  icon 16px và huy hiệu 24px của 5 nguyên tố
```

## Hệ thống asset
`asset_loader.py` tự quét thư mục `assets/`:
- Ưu tiên bản `1x` (hoặc bản phóng nhỏ nhất), phóng bằng `pygame.transform.scale` để giữ nét pixel.
- Cache theo `(key, state, frame, size, flip, ...)`.
- Thiếu file thì chỉ cảnh báo một lần rồi vẽ thủ công, game vẫn chạy bình thường.

Chỉnh nhanh trong `asset_loader.py`:
- `ANIM_FPS`: tốc độ animation từng loại
- `GLOBAL_SPEED`: nhân tốc độ chung
- `MAX_FIT_PX`: giới hạn phóng to hiệu ứng vùng lớn
- `ENABLED`: bật/tắt toàn bộ asset

Kiểm tra đủ file: `python -c "import pygame, asset_loader as A; pygame.init(); A.init(True); print(A.check())"` (in `[]` là đủ).

## Ghi chú
- Phần art chỉ ảnh hưởng hiển thị; hitbox (`pos`, `radius`) và số liệu gameplay không đổi.
- Art khiên kim loại được gắn hiển thị cho Kim Cang Thuẫn vì game chưa có chiêu khiên kim riêng.
