import pygame

V = pygame.math.Vector2
W, H, FPS = 1000, 680, 60
ARENA = pygame.Rect(20, 100, 960, 480)
AIM_RANGE, COMBO_TIME, ATTACK_CD = 430, 5.0, 0.4
MAX_HP, MAX_ARMOR, MAX_MANA = 100, 50, 100

FIRE, WATER, WOOD, METAL, EARTH = range(5)
NAMES = ["Hỏa", "Thủy", "Mộc", "Kim", "Thổ"]
COLORS = [(255, 100, 40), (60, 150, 255), (70, 200, 90), (250, 220, 90), (180, 125, 70)]

# (trạng thái đang dính, đòn đánh vào) -> combo
COMBOS = {(FIRE, WATER): "Nổ Nhiệt", (WATER, FIRE): "Nổ Nhiệt", (WATER, EARTH): "Bùn Lầy",
          (WOOD, FIRE): "Bùng Cháy", (EARTH, METAL): "Phản Chấn", (METAL, WOOD): "Hút Linh Lực"}

# (số quái cận chiến, số quái bắn đạn, có Boss)
WAVES = [(4, 0, False), (3, 3, False), (0, 0, True)]

# ---- Cử chỉ tay (P2): chỉnh tại đây ----
PANEL_W = 240
CAMERA_INDEX = 0
STABLE_FRAMES = 5          # số khung hình giống nhau mới xác nhận (trong cửa sổ bỏ phiếu, chịu được 1-2 khung nhiễu)
VOTE_WINDOW = STABLE_FRAMES + 2   # xét STABLE_FRAMES+2 khung gần nhất, thế tay nào đủ STABLE_FRAMES phiếu thì được xác nhận
SWITCH_COOLDOWN = 0.35     # giãn cách tối thiểu giữa 2 lần đổi hệ (giây)
LOST_GRACE = 0.25          # mất tay lâu hơn mức này thì ngừng bắn
FINGER_RATIO = 1.15        # tăng nếu ngón gập bị tính là duỗi
THUMB_RATIO = 1.10         # tương tự cho ngón cái
USE_ANGLE_CHECK = True     # False: quay về cách cũ (chỉ xét khoảng cách đầu ngón), ít khung bị bỏ qua hơn nhưng dễ nhận nhầm hơn
FINGER_STRAIGHT_DEG = 125  # ngón duỗi: góc tại khớp giữa >= mức này (180 = thẳng). Hai tiêu chí lệch nhau => coi là dáng trung gian
THUMB_UP = 0.35            # ngón cái phải cao hơn gốc ngón trỏ (theo cỡ bàn tay)
DETECT_CONF = 0.6          # giảm nếu thiếu sáng, khó bắt được tay

# ---- Kết ấn 2 bước ----
KEY_ORDER = [FIRE, WOOD, WATER, METAL, EARTH]   # phím / số ngón 1..5
CAST_COOLDOWN = 1.2     # giãn cách giữa hai lần tung chiêu
AUTO_ATTACK = True      # giữ thế chọn hệ thì tự đánh thường
# SKILLS[hệ] = (chiêu sau 2 ngón, chiêu sau 3 ngón), mỗi chiêu (tên, mana)
SKILLS = [(("Song Hỏa Cầu", 20), ("Phun Lửa", 30)),
          (("Sóng Thần", 25), ("Mưa Băng", 30)),
          (("Gai Xuyên Tâm", 20), ("Rừng Trói", 30)),
          (("Vạn Kiếm", 30), ("Phi Kiếm Truy Hồn", 25)),
          (("Địa Chấn", 30), ("Kim Cang Thuẫn", 25))]

# ---- Chuỗi 3 động tác kết ấn của TỪNG nguyên tố (SỬA TẠI ĐÂY) ----
# Mỗi nguyên tố có 2 chuỗi: chuỗi thứ nhất ra chiêu SKILLS[hệ][0], chuỗi thứ hai ra chiêu SKILLS[hệ][1].
# Mỗi động tác: 0 = nắm đấm, 1..5 = giơ ngần ấy ngón (2 = chữ V, 5 = xòe tay).
# Luật (game sẽ báo lỗi rõ ràng ngay khi mở nếu vi phạm):
#   1) Động tác ĐẦU phải là 0 (nắm đấm = "ấn khởi"), vì 1..5 ngón đã dùng để chọn nguyên tố.
#   2) Hai động tác liền nhau phải khác nhau.  3) Hai chuỗi của cùng một hệ phải khác nhau.
# Nên ưu tiên các dáng dễ phân biệt trên webcam: 0, 1, 2, 5. Dáng 3 và 4 ngón dễ nhầm nhau (game sẽ cảnh báo).
SEQUENCES = {
    FIRE:  [(0, 2, 0), (0, 5, 0)],      # Hỏa : Nắm-2-Nắm -> Song Hỏa Cầu     | Nắm-5-Nắm -> Phun Lửa
    WATER: [(0, 2, 0), (0, 5, 0)],      # Thủy : Nắm-2-Nắm -> Sóng Thần       | Nắm-5-Nắm -> Mưa Băng
    WOOD:  [(0, 2, 0), (0, 5, 0)],      # Mộc  : Nắm-2-Nắm -> Gai Xuyên Tâm   | Nắm-5-Nắm -> Rừng Trói
    METAL: [(0, 2, 0), (0, 5, 0)],      # Kim  : Nắm-2-Nắm -> Vạn Kiếm        | Nắm-5-Nắm -> Phi Kiếm Truy Hồn
    EARTH: [(0, 2, 0), (0, 5, 0)],      # Thổ  : Nắm-2-Nắm -> Địa Chấn        | Nắm-5-Nắm -> Kim Cang Thuẫn
}
FAIL_GRACE = 0.8        # làm sai một bước: tạm chưa đổi hệ trong khoảng này (tránh đổi hệ nhầm khi đang sửa lỗi)
STEP_TIMEOUT = 2.0      # tối đa giữa hai động tác
CHAIN_GRACE = 1.2       # sau khi tung chiêu, chưa đổi hệ để kịp kết ấn tiếp

POSE_LABEL = {0: "Nắm", 1: "1", 2: "2", 3: "3", 4: "4", 5: "5"}


def seal_text(seq):
    """(0, 2, 0) -> 'Nắm-2-Nắm' (dùng cho HUD)."""
    return "-".join(POSE_LABEL[p] for p in seq)


def validate_sequences(seqs):
    """Kiểm tra bảng SEQUENCES. Sai luật thì ném ValueError nói rõ chỗ sai; trả về danh sách cảnh báo (dáng dễ nhầm)."""
    warns = []
    for el in range(5):
        if el not in seqs or len(seqs[el]) != 2:
            raise ValueError(f"SEQUENCES[{NAMES[el]}]: cần đúng 2 chuỗi kết ấn")
        for k, s in enumerate(seqs[el], 1):
            where = f"SEQUENCES {NAMES[el]}, chuỗi {k} {tuple(s)}"
            if len(s) != 3 or any(p not in range(6) for p in s):
                raise ValueError(f"{where}: cần đúng 3 động tác, mỗi động tác là 0 (nắm đấm) hoặc 1..5 (số ngón)")
            if s[0] != 0:
                raise ValueError(f"{where}: động tác ĐẦU phải là 0 (nắm đấm = 'ấn khởi'), vì 1..5 ngón đã dùng để chọn nguyên tố")
            if s[0] == s[1] or s[1] == s[2]:
                raise ValueError(f"{where}: hai động tác liền nhau không được giống nhau (camera không phân biệt được)")
            if {3, 4} & set(s):
                warns.append(f"{where}: có dáng 3/4 ngón, dễ nhầm với nhau trên webcam; nên ưu tiên 0, 1, 2, 5")
        if tuple(seqs[el][0]) == tuple(seqs[el][1]):
            raise ValueError(f"SEQUENCES {NAMES[el]}: hai chuỗi giống hệt nhau, không thể phân biệt hai chiêu")
    return warns


SEAL_WARNINGS = validate_sequences(SEQUENCES)
for _w in SEAL_WARNINGS:
    print("[Cảnh báo kết ấn]", _w)
