"""Nhận diện cử chỉ tay (2 tay: 1 tay Joystick + 1 tay Kết ấn). Chạy riêng `python gesture.py` để thử camera."""
import math
import threading
import time
import urllib.request
from collections import Counter, deque
from pathlib import Path

import pygame
from config import *

MODEL = Path(__file__).with_name("hand_landmarker.task")
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/latest/hand_landmarker.task")
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10),
         (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (0, 17),
         (17, 18), (18, 19), (19, 20)]
SIZE = (224, 168)

# Thông số joystick tay cầm (có thể tinh chỉnh trực tiếp)
JOYSTICK_DEADZONE = 0.14       # vùng chết gọn hơn để lùi/đổi hướng bắt nhịp nhanh
JOYSTICK_MAX_DIST = 0.16       # kéo tay ngắn hơn đã đạt tốc độ tối đa, không bị hẹp khi lùi
JOYSTICK_SMOOTH = 0.36         # phản ứng nhanh hơn khi đổi hướng/lùi
JOYSTICK_ANCHOR = (0.26, 0.46) # nâng tâm lên cao để dư không gian kéo xuống/lùi

def _angle(world, a, b, c):
    """Góc (độ) tại điểm b giữa đoạn b->a và b->c; 180 = thẳng hàng."""
    v1 = (world[a].x - world[b].x, world[a].y - world[b].y, world[a].z - world[b].z)
    v2 = (world[c].x - world[b].x, world[c].y - world[b].y, world[c].z - world[b].z)
    n = math.hypot(*v1) * math.hypot(*v2)
    return 180.0 if n < 1e-9 else math.degrees(math.acos(max(-1.0, min(1.0, sum(p * q for p, q in zip(v1, v2)) / n))))


def classify(world):
    """Trả về (thế tay, chuỗi ngón). Thế: 0 = nắm đấm, 1..5 = số ngón, None = trung gian / không chắc.
    Mỗi ngón được xét bằng HAI tiêu chí độc lập (khoảng cách đầu ngón-cổ tay so với khớp giữa, và độ thẳng của ngón);
    chỉ khi cả hai cùng nói 'duỗi' hoặc cùng nói 'gập' mới kết luận, lệch nhau (ngón cong lửng) => None thay vì đoán bừa.
    Ngón cái chỉ xét khoảng cách (như cũ)."""
    def d(a, b):
        return math.dist((world[a].x, world[a].y, world[a].z), (world[b].x, world[b].y, world[b].z))

    def state(far, straight):
        return True if (far and straight) else False if (not far and not straight) else None
    four = []
    for t in (8, 12, 16, 20):
        far = d(t, 0) > d(t - 2, 0) * FINGER_RATIO
        four.append(state(far, _angle(world, t - 3, t - 2, t) >= FINGER_STRAIGHT_DEG if USE_ANGLE_CHECK else far))
    thumb = d(4, 17) > d(3, 17) * THUMB_RATIO      # ngón cái: chỉ xét khoảng cách tới gốc ngón út (độ thẳng không phân biệt được cái đang áp vào lòng bàn tay)
    code = "".join("?" if f is None else "1" if f else "0" for f in [thumb] + four)
    if None in four:
        return None, code
    n, pose = sum(four), None
    if n == 0:
        pose = 0                                  # nắm đấm: ngón cái nằm đâu cũng được
    elif four == [i < n for i in range(4)]:      # duỗi lần lượt từ ngón trỏ
        if n == 4:
            pose = 5 if thumb else 4
        elif not thumb:
            pose = n
    return pose, code


def palm_center(marks):
    """Lấy tâm lòng bàn tay (ổn định hơn đầu ngón tay khi cử động)."""
    ids = (0, 5, 9, 13, 17)
    return sum(m.x for i, m in enumerate(marks) if i in ids) / len(ids), \
           sum(m.y for i, m in enumerate(marks) if i in ids) / len(ids)


class Worker(threading.Thread):
    def __init__(self, mirror=True):
        super().__init__(daemon=True)
        self.mirror, self.running = mirror, True
        self.status = "Đang khởi động..."
        # (seq, seal_pose, seal_code, frame_bytes, joy_raw_vec_or_None)
        self.result = (0, None, "-----", None, None)

    def fail(self, message, error=None):
        self.status = message
        print(message, error or "")

    def run(self):
        try:
            import cv2
            import mediapipe as mp
        except Exception as e:
            return self.fail("Thiếu thư viện (xem console)", e)
        try:
            if not MODEL.exists():
                self.status = "Đang tải model..."
                tmp = MODEL.with_suffix(".tmp")
                urllib.request.urlretrieve(MODEL_URL, tmp)
                tmp.replace(MODEL)
            vision = mp.tasks.vision
            options = vision.HandLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(model_asset_buffer=MODEL.read_bytes()),
                running_mode=vision.RunningMode.VIDEO,
                num_hands=2,
                min_hand_detection_confidence=DETECT_CONF,
                min_hand_presence_confidence=DETECT_CONF)
            detector = vision.HandLandmarker.create_from_options(options)
        except Exception as e:
            return self.fail("Lỗi model (xem console)", e)
        cap = cv2.VideoCapture(CAMERA_INDEX)
        try:
            if not cap.isOpened():
                return self.fail("Không mở được webcam")
            seq, stamp = 0, 0
            while self.running:
                ok, img = cap.read()
                if not ok:
                    return self.fail("Mất tín hiệu webcam")
                if self.mirror:
                    img = cv2.flip(img, 1)
                rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                stamp = max(stamp + 1, int(time.monotonic() * 1000))
                res = detector.detect_for_video(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), stamp)
                small = cv2.resize(rgb, SIZE)
                element, code = None, "-----"
                joy_vec = None

                hands = []
                if res.hand_landmarks and res.hand_world_landmarks:
                    for idx, marks in enumerate(res.hand_landmarks):
                        w_marks = res.hand_world_landmarks[idx]
                        cx, cy = palm_center(marks)
                        pose, p_code = classify(w_marks)
                        hands.append({
                            "x": cx, "y": cy,
                            "marks": marks, "pose": pose, "code": p_code
                        })

                # Phân vai 2 tay theo vị trí X (sau khi lật gương: tay trái ở x nhỏ, tay phải ở x lớn)
                # Nếu chỉ có 1 tay: nếu tay ở nửa trái màn hình (x < 0.52) có thể dùng làm joystick,
                # ngược lại dùng làm tay kết ấn để vẫn thao tác dễ dàng.
                joy_hand = None
                seal_hand = None
                if len(hands) >= 2:
                    hands.sort(key=lambda h: h["x"])
                    joy_hand, seal_hand = hands[0], hands[1]
                elif len(hands) == 1:
                    h = hands[0]
                    if h["x"] < 0.45:
                        joy_hand = h
                    else:
                        seal_hand = h

                if joy_hand is not None:
                    # Tâm neo joystick nâng lên cao hơn để dư khoảng trống kéo lùi/xuống dưới
                    anchor_x, anchor_y = 0.26, 0.46
                    hx = max(0.04, min(0.96, joy_hand["x"]))
                    hy = max(0.04, min(0.96, joy_hand["y"]))
                    dx = (hx - anchor_x) / JOYSTICK_MAX_DIST
                    dy = (hy - anchor_y) / JOYSTICK_MAX_DIST
                    mag = math.hypot(dx, dy)
                    if mag > 1e-5:
                        clamped = min(1.0, mag)
                        if clamped <= JOYSTICK_DEADZONE:
                            joy_vec = (0.0, 0.0, joy_hand["x"], joy_hand["y"], anchor_x, anchor_y, 0.0)
                        else:
                            scaled = (clamped - JOYSTICK_DEADZONE) / (1.0 - JOYSTICK_DEADZONE)
                            nx, ny = (dx / mag) * scaled, (dy / mag) * scaled
                            joy_vec = (nx, ny, joy_hand["x"], joy_hand["y"], anchor_x, anchor_y, scaled)
                    else:
                        joy_vec = (0.0, 0.0, joy_hand["x"], joy_hand["y"], anchor_x, anchor_y, 0.0)

                    jpts = [(int(m.x * SIZE[0]), int(m.y * SIZE[1])) for m in joy_hand["marks"]]
                    for a, b in BONES:
                        cv2.line(small, jpts[a], jpts[b], (80, 220, 255), 1)
                    cv2.circle(small, (int(anchor_x * SIZE[0]), int(anchor_y * SIZE[1])), 10, (80, 220, 255), 1)
                    cv2.circle(small, (int(joy_hand["x"] * SIZE[0]), int(joy_hand["y"] * SIZE[1])), 5, (0, 255, 255), -1)

                if seal_hand is not None:
                    element, code = seal_hand["pose"], seal_hand["code"]
                    spts = [(int(m.x * SIZE[0]), int(m.y * SIZE[1])) for m in seal_hand["marks"]]
                    for a, b in BONES:
                        cv2.line(small, spts[a], spts[b], (255, 255, 255), 1)
                    for pt in spts:
                        cv2.circle(small, pt, 2, (0, 255, 0), -1)

                seq += 1
                self.result = (seq, element, code, small.tobytes(), joy_vec)
                self.status = "Camera hoạt động"
        except Exception as e:
            self.fail("Lỗi nhận diện (xem console)", e)
        finally:
            self.running = False
            cap.release()
            detector.close()


class GestureInput:
    """Cùng handle()/poll() như KeyboardInput. G: bật/tắt, M: lật gương.
    Cung cấp `move_vec` (pygame.Vector2 trong [-1..1]) cho tay Joystick."""
    def __init__(self, controller, enabled=True):
        self.c, self.worker, self.mirror = controller, None, True
        self.move_vec = pygame.Vector2(0, 0)
        self.joy_info = None   # (nx, ny, hx, hy, ax, ay, mag)
        self.reset()
        if enabled:
            self.start()

    def reset(self):
        self.seq, self.candidate, self.count, self.pose, self.confirmed = 0, None, 0, None, None
        self.window = deque(maxlen=VOTE_WINDOW)         # các thế tay của vài khung gần nhất (bỏ phiếu chống nhiễu)
        self.seen = self.switched = 0
        self.move_vec.update(0, 0)
        self.joy_info = None
        self.c.set_attack("gesture", False)

    def start(self):
        self.reset()
        self.worker = Worker(self.mirror)
        self.worker.start()

    def stop(self):
        if self.worker:
            self.worker.running = False
            self.worker.join(timeout=1)
            self.worker = None
        self.reset()

    def handle(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_g:
            self.toggle_camera()
        elif event.key == pygame.K_m:
            self.toggle_mirror()

    def toggle_camera(self):
        self.stop() if self.worker else self.start()

    def toggle_mirror(self):
        self.mirror = not self.mirror
        if self.worker:
            self.worker.mirror = self.mirror

    def poll(self):
        if not self.worker:
            self.move_vec.update(0, 0)
            self.joy_info = None
            return
        now = time.monotonic()
        seq, raw, _, _, joy_vec = self.worker.result
        if joy_vec is not None:
            nx, ny, hx, hy, ax, ay, mag = joy_vec
            target = pygame.Vector2(nx, ny)
            self.move_vec = self.move_vec.lerp(target, JOYSTICK_SMOOTH)
            if self.move_vec.length() < 0.03:
                self.move_vec.update(0, 0)
            self.joy_info = (self.move_vec.x, self.move_vec.y, hx, hy, ax, ay, mag)
        else:
            self.move_vec = self.move_vec.lerp(pygame.Vector2(0, 0), 0.45)
            if self.move_vec.length() < 0.03:
                self.move_vec.update(0, 0)
            self.joy_info = None

        if seq != self.seq:                       # chỉ đếm khung hình mới
            self.seq = seq
            self.window.append(raw)
            votes = Counter(p for p in self.window if p is not None).most_common(1)
            if votes and votes[0][1] >= STABLE_FRAMES:     # thế tay đủ phiếu trong cửa sổ: chịu được 1-2 khung nhiễu
                cand = votes[0][0]
                if cand == self.pose:
                    self.seen = now
                else:
                    self.change(cand, now)
        if now - self.seen > LOST_GRACE or not self.worker.running:
            self.pose = self.confirmed = None     # mất tay: giữ hệ, ngừng đánh
        self.c.set_attack("gesture", AUTO_ATTACK and self.confirmed is not None
                          and self.confirmed == self.c.current and self.c.selected)

    def change(self, pose, now):
        if self.c.push_seal(pose) or pose == 0:
            self.confirmed = None
        elif now < self.c.grace_until:
            self.confirmed = None                 # vừa tung chiêu: chưa đổi hệ
        elif now < self.c.fail_until:
            self.confirmed = None                 # vừa làm sai bước: chưa đổi hệ, và KHÔNG nhớ dáng này để thử lại khi hết thời gian chặn
            return
        elif now - self.switched < SWITCH_COOLDOWN:
            return                                # thử lại ở khung sau
        else:
            self.confirmed = KEY_ORDER[pose - 1]
            self.c.select(self.confirmed)
            self.switched = now
        self.pose, self.seen = pose, now

    @property
    def charge(self):
        """Thời gian còn lại để giơ động tác kế tiếp."""
        return max(0, self.c.seq_until - time.monotonic()) / STEP_TIMEOUT if self.c.seq else 0


if __name__ == "__main__":
    import cv2
    import numpy as np
    w = Worker()
    w.start()
    while w.is_alive():
        _, element, code, frame, joy = w.result
        if frame:
            img = np.frombuffer(frame, np.uint8).reshape(SIZE[1], SIZE[0], 3)
            img = cv2.resize(cv2.cvtColor(img, cv2.COLOR_RGB2BGR), (672, 504))
            jtxt = f"JOY ({joy[0]:+.2f},{joy[1]:+.2f})" if joy else "JOY (-)"
            label = "FIST" if element == 0 else str(element or "-")
            cv2.putText(img, f"SEAL: {label} {code} | {jtxt}", (10, 30), 0, 0.8, (0, 255, 255), 2)
            cv2.imshow("Gesture 2-hand test (Q: thoat)", img)
        if cv2.waitKey(15) & 0xFF == ord("q"):
            break
    w.running = False
    w.join(timeout=2)