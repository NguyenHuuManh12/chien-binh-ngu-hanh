"""Cốt truyện, Bậc Thầy Ngũ Hành và lời thoại. Chương 0-4 là 5 khu vực, chương 5 là Điện Ma Vương."""
from config import *
from enemies import Boss

H_ = "Kẻ được triệu hồi"


def skills(el):
    a, b = SKILLS[el]
    return f"Nắm-2-Nắm: {a[0]}. Nắm-5-Nắm: {b[0]}."


def master(name, kind, goal, title, ask, wait, report, idle):
    say = lambda lines: [(name, x) if isinstance(x, str) else x for x in lines]
    return dict(name=name, kind=kind, goal=goal, title=title, ask=say(ask), wait=say(wait),
                report=say(report), idle=say(idle))


# kind: cast (tung chiêu kết ấn) | kill (diệt quái) | light (thắp đèn bằng lửa) | survive (sống sót) | boss
MASTERS = {
    0: master("Bậc Thầy Hỏa", "cast", 2, "Thạo ấn Hỏa",
              ["Ta là Viêm Lão, Bậc Thầy Hỏa của Vương Quốc. Ai muốn đi xa phải thạo ấn Hỏa trước.",
               "Giơ 1 ngón chọn Hỏa, rồi kết ấn: Nắm, giơ 2 hoặc 5 ngón, rồi Nắm. Hãy tung 2 chiêu lên cọc tập.",
               (H_, "Rõ rồi, thưa Bậc Thầy.")],
              ["Chưa đủ 2 chiêu đâu. Nhớ: Nắm - 2 - Nắm hoặc Nắm - 5 - Nắm."],
              ["Tốt lắm! Ấn Hỏa của ngươi đã vững vàng. " + skills(FIRE),
               "Cổng Hành Trình giờ đã mở. Hãy băng qua Khu Rừng Chết Chóc tới Vương Quốc Tinh Linh (Mộc), rồi Nhân Ngư (Thủy), Golem (Thổ), Cổ Khí (Kim).",
               "Mỗi vương quốc có một Bậc Thầy. Thu đủ năm nguyên tố rồi quay về gặp Hiền giả, ngài sẽ mở Trận Pháp Dịch Chuyển tới Ma Vương."],
              ["Đi đi. Vương Quốc luôn mở cửa đón ngươi trở về."]),
    1: master("Bậc Thầy Mộc", "kill", 6, "Diệt yêu thú hóa điên",
              ["Ta là Aelindra, Bậc Thầy Mộc của Tộc Tinh Linh. Rừng Thiêng đang bị tha hóa.",
               "Hãy diệt 6 yêu thú đã hóa điên trong rừng. Xong việc, ta sẽ truyền Mộc ấn cho ngươi."],
              ["Rừng vẫn còn yêu thú. Diệt đủ 6 con rồi hãy quay lại."],
              ["Rừng đã yên. Nhận lấy sức mạnh Mộc! Giơ 2 ngón để chọn hệ này. " + skills(WOOD),
               "Mộc trói chân kẻ địch và hồi sinh lực. Hãy thử Mộc rồi Hỏa để tạo Bùng Cháy."],
              ["Rừng sẽ nhớ ơn ngươi, người triệu hồi."]),
    2: master("Bậc Thầy Thủy", "light", 3, "Thắp ba Đèn Thiêng",
              ["Ta là Marin, Bậc Thầy Thủy của Tộc Nhân Ngư. Ba Đèn Thiêng bên hồ đã tắt.",
               "Hãy dùng lửa thắp lại cả ba ngọn đèn. Nước và lửa vốn tương hỗ, ngươi sẽ hiểu."],
              ["Vẫn còn đèn chưa sáng. Bắn lửa vào đèn để thắp."],
              ["Đèn đã sáng, hồ đã yên. Nhận lấy sức mạnh Thủy! Giơ 3 ngón để chọn hệ này. " + skills(WATER),
               "Thủy làm chậm kẻ địch. Hỏa rồi Thủy sẽ gây Nổ Nhiệt diện rộng."],
              ["Hồ nước luôn chào đón ngươi."]),
    3: master("Bậc Thầy Thổ", "survive", 25, "Giữ vững thạch trận",
              ["Ta là Gorun, Bậc Thầy Thổ của Tộc Golem. Thạch trận đang rung chuyển, quái đá sắp ập tới.",
               "Hãy sống sót 25 giây trước làn sóng quái. Đứng vững như đá, rồi quay lại gặp ta."],
              ["Thạch trận chưa yên. Hãy sống sót đủ 25 giây."],
              ["Ngươi vững như đá! Nhận lấy sức mạnh Thổ. Xòe cả bàn tay để chọn hệ này. " + skills(EARTH),
               "Thổ dựng khiên và làm choáng. Thủy rồi Thổ sẽ tạo Bùn Lầy giữ chân cả đàn."],
              ["Đất mẹ luôn che chở ngươi."]),
    4: master("Bậc Thầy Kim", "boss", 1, "Hạ Thiết Giáp Vệ",
              ["Ta là Kai, Bậc Thầy Kim của Tộc Cổ Khí. Thiết Giáp Vệ của ta đã phản chủ.",
               "Hãy hạ hắn. Giáp hắn dày, cần kiên nhẫn và né đòn. Xong việc, ta sẽ truyền Kim ấn."],
              ["Thiết Giáp Vệ vẫn còn đó. Giáp dày thì hãy kiên nhẫn."],
              ["Giáp hắn cũng không cản nổi ngươi. Nhận lấy sức mạnh Kim! Giơ 4 ngón để chọn hệ này. " + skills(METAL),
               "Kim xuyên giáp và phá đạn địch. Đủ Ngũ Hành rồi! Hãy quay về Vương Quốc Hỏa gặp Hiền giả."],
              ["Lưỡi kiếm này luôn sẵn sàng cho ngươi."]),
}

NPC_LINES = {
    "sage": ["Ngọn lửa trong ngươi đã thức tỉnh.", "Hãy gặp Bậc Thầy Hỏa ở bên kia thảm đỏ.", "Bốn nguyên tố còn lại nằm ở bốn tộc xa xôi."],
    "guard1": ["Cổng Hành Trình chỉ mở khi Bậc Thầy Hỏa gật đầu.", "Quân Ma Vương đang tràn khắp nơi. Cẩn thận!"],
    "guard2": ["Vương quốc này từng yên bình, cho đến khi Ma Vương trỗi dậy.", "Chúc ngươi thượng lộ bình an, người triệu hồi!"],
    "mage": ["Bốn trụ đá kia chỉ sáng khi ngươi tìm được nguyên tố.", "Bậc Thầy Hỏa sẽ dạy ngươi cách kết ấn.", "Khi đủ Ngũ Hành, hãy tìm Hiền giả để mở Trận Pháp."]}

CHAPTERS = [
    ("Vương Quốc Hỏa", FIRE, (44, 40, 58), [], "",
     [(H_, "Đây là đâu? Một sảnh đá cổ... và cả một vương quốc đang thắp đuốc?"),
      ("Người Triệu Hồi", "Chào mừng đến Vương Quốc Hỏa, người từ thế giới khác. Ta là Người Triệu Hồi."),
      ("Người Triệu Hồi", "Ma Vương đã phong ấn bốn trụ đá kia. Chỉ trụ Hỏa còn sáng, vì ngọn lửa đầu tiên đã thức tỉnh trong ngươi."),
      ("Người Triệu Hồi", "Hãy gặp Bậc Thầy Hỏa ở bên kia thảm đỏ. Ông ấy sẽ chỉ đường cho ngươi đi tìm Mộc, Thủy, Thổ, Kim.")], []),
    ("Vương Quốc Tinh Linh", WOOD, (30, 52, 36), [], "",
     [(H_, "Cây cổ thụ phát sáng xanh ngọc... đây hẳn là Vương Quốc Tinh Linh."),
      ("Tinh Linh canh rừng", "Người lạ, Bậc Thầy Mộc đang đợi ở phía đông. Cẩn thận yêu thú hóa điên!")], []),
    ("Vương Quốc Nhân Ngư", WATER, (30, 46, 66), [], "",
     [(H_, "Mặt hồ lấp lánh, cầu đá và san hô... đây là Vương Quốc Nhân Ngư."),
      ("Nhân Ngư gác đền", "Bậc Thầy Thủy chờ ở bờ phía đông. Hãy tìm ba Đèn Thiêng.")], []),
    ("Vương Quốc Golem", EARTH, (58, 42, 30), [], "",
     [(H_, "Thạch trụ cổ và tinh thể đất... đây là Vương Quốc Golem."),
      ("Golem canh trụ", "Rầm... Bậc Thầy Thổ ở phía đông. Đứng vững, người nhỏ bé.")], []),
    ("Vương Quốc Cổ Khí", METAL, (52, 50, 44), [], "",
     [(H_, "Lò rèn rực lửa, đe và thạch anh... đây là Vương Quốc Cổ Khí."),
      ("Thợ máy Cổ Khí", "Bậc Thầy Kim ở phía đông. Coi chừng Thiết Giáp Vệ phản chủ.")], []),
    ("Khu Rừng Chết Chóc", None, (34, 28, 34), [], "",
     [(H_, "Cây khô, sương xám... khu rừng này đã chết từ lâu. Có thứ gì đó đang nhìn mình.")], []),
    ("Đầm Sương Mù", None, (30, 50, 40), [], "",
     [(H_, "Bùn sâu và sương dày. Mình phải tránh những vũng lầy kia.")], []),
    ("Hẻm Núi Vỡ", None, (90, 68, 50), [], "",
     [(H_, "Vách đá nứt toác, khe nứt rực lửa dưới chân. Đi cho cẩn thận.")], []),
    ("Hoang Mạc Phế Khí", None, (84, 66, 50), [], "",
     [(H_, "Sắt vụn khắp nơi, hơi nóng phun lên từ các khe. Xưởng Cổ Khí hẳn ở gần đây.")], []),
    ("Lãnh Địa Ma Vương", None, (48, 20, 28), [], "",
     [(H_, "Bầu trời đỏ như máu... đây chính là Lãnh Địa của Ma Vương."),
      ("Lính Ma Vương", "Kẻ ngoại giới! Giết hắn trước khi hắn tới lâu đài!")], []),
    ("Lâu Đài Ma Vương", None, (40, 30, 56), [], "",
     [(H_, "Bên trong lâu đài lạnh buốt. Phía trước là cửa phòng chủ nhân."),
      ("Ma Vương", "Hai tinh anh của ta canh giữ cửa. Qua được chúng rồi hãy tới gặp ta.")], []),
    ("Phòng Ma Vương", None, (36, 16, 30), [], "",
     [("Ma Vương", "Một kẻ ngoại giới? Đơn lẻ một nguyên tố không xuyên nổi giáp của ta."),
      (H_, "Vậy thì ta phối hợp cả năm!")],
     [("Người Triệu Hồi", "Ma Vương đã tan biến. Cánh cổng về nhà đang mở..."), (H_, "Hẹn gặp lại, Ngũ Hành.")]),
]


SAGE_FORMATION = [("Người Triệu Hồi", "Ngươi đã thu thập đủ Ngũ Hành! Ta cảm nhận năm nguyên tố cùng cộng hưởng trong ngươi."),
                  ("Người Triệu Hồi", "Ta sẽ mở Trận Pháp Dịch Chuyển ngay trên Tế Đàn, đưa ngươi tới Lãnh Địa của Ma Vương."),
                  ("Người Triệu Hồi", "Hãy phá tan quân lính, vượt lâu đài, hạ hai tinh anh gác cửa rồi đối đầu Ma Vương!"),
                  (H_, "Ta sẵn sàng.")]
NPC_LINES.update({
    "elf_guard": ["Rừng Thiêng nghe thấy bước chân của ngươi, người lạ.", "Bậc Thầy Mộc đứng bên phải, cạnh vòng đá ngọc.",
                  "Yêu thú hóa điên hay lao thẳng vào người. Hãy né sang bên!"],
    "elf_elder": ["Cây cổ thụ nhớ mọi ân oán của khu rừng này.", "Mộc trói chân kẻ địch. Trói rồi đốt bằng Hỏa sẽ thành Bùng Cháy.",
                  "Hãy giúp Aelindra, rừng sẽ trao cho ngươi sức mạnh."],
    "elf_trader": ["Mật hoa, sương đêm, lá thuốc... ghé lại sau khi ngươi thắng nhé!", "Tin vui: Aelindra đang chờ một người dũng cảm."],
    "mer_guard": ["Nước chảy là nhịp thở của chúng ta. Đừng làm đục hồ.", "Ba Đèn Thiêng nằm quanh hồ: bên trái, giữa hồ, và gần bờ phải."],
    "mer_villager": ["Lửa mà cũng thắp đèn cho chúng ta sao? Lạ thật!", "Bắn thẳng vào đèn, ánh sáng sẽ lan ra mặt hồ."],
    "mer_trader": ["Ngọc trai, vỏ sò, san hô hồng... xong việc ghé xem nhé!", "Thủy làm chậm kẻ địch. Hỏa rồi Thủy sẽ gây Nổ Nhiệt!"],
    "gol_guard": ["Đá không nói nhiều. Đá chỉ đứng vững.", "Bậc Thầy Gorun ở phía đông, cạnh tinh thể đất."],
    "gol_mason": ["Thạch trận rung là quái đá sắp tới. Đừng đứng yên một chỗ.", "Thổ dựng khiên và làm choáng. Kết ấn Địa Chấn khi bị vây."],
    "gol_elder": ["Ta đã đứng đây ba nghìn mùa mưa.", "Thủy rồi Thổ sẽ thành Bùn Lầy giữ chân cả đàn."],
    "mech_guard": ["Lò rèn không bao giờ tắt. Đừng chạm vào đe nóng.", "Thiết Giáp Vệ phản chủ, giáp rất dày. Đánh chậm mà chắc."],
    "mech_smith": ["Kim loại không sợ lửa, nhưng sợ sự kiên nhẫn.", "Kim xuyên giáp và phá đạn địch. Thử Phi Kiếm Truy Hồn!"],
    "mech_trader": ["Bánh răng, lò xo, thạch anh... mua gì cũng được sau khi ngươi thắng.", "Bậc Thầy Kai đang chờ ở phía đông, trên bục rèn."]})


def npc(key, role, sprite, color, pos, sway=0):
    return dict(key=key, role=role, sprite=sprite, color=color, pos=pos, sway=sway)


# Bản sắc từng vương quốc: tên, khẩu hiệu, cờ phướn (vải, viền, biểu tượng), NPC phụ (Bậc Thầy nằm riêng trong MASTERS)
KINGDOMS = {
    0: dict(name="Vương Quốc Hỏa", motto="Nơi ngọn lửa đầu tiên cháy mãi", npcs=[]),
    1: dict(name="Vương Quốc Tinh Linh", motto="Rừng thiêng thì thầm với người biết lắng nghe",
            cloth=(34, 110, 70), trim=(200, 240, 170), emblem="leaf", frame=(110, 80, 44), npcs=[
                npc("elf_guard", "Lính gác Tinh Linh", "guard", (90, 190, 130), (190, 290), 20),
                npc("elf_elder", "Trưởng lão Tinh Linh", "elder", (110, 200, 150), (540, 320)),
                npc("elf_trader", "Thương nhân rừng", "merchant", (200, 170, 90), (700, 470), 16)]),
    2: dict(name="Vương Quốc Nhân Ngư", motto="Nước chảy, đền sáng, ngọc trai không bao giờ khô",
            cloth=(24, 110, 160), trim=(240, 240, 255), emblem="pearl", frame=(236, 120, 150), npcs=[
                npc("mer_guard", "Lính gác Nhân Ngư", "guard", (80, 190, 220), (200, 300), 20),
                npc("mer_villager", "Dân Nhân Ngư", "villager", (120, 210, 230), (340, 330), 16),
                npc("mer_trader", "Thương nhân san hô", "merchant", (240, 150, 170), (520, 480))]),
    3: dict(name="Vương Quốc Golem", motto="Đá không nói nhiều, đá chỉ đứng vững",
            cloth=(140, 100, 50), trim=(240, 200, 120), emblem="rune", frame=(120, 100, 80), npcs=[
                npc("gol_guard", "Golem gác trụ", "guard", (170, 140, 100), (200, 300)),
                npc("gol_mason", "Golem thợ đá", "villager", (150, 130, 100), (400, 440), 20),
                npc("gol_elder", "Trưởng lão Golem", "elder", (190, 160, 110), (680, 400))]),
    4: dict(name="Vương Quốc Cổ Khí", motto="Bánh răng quay, lò rèn không bao giờ tắt",
            cloth=(90, 100, 120), trim=(230, 180, 80), emblem="gear", frame=(200, 160, 60), npcs=[
                npc("mech_guard", "Lính gác Cổ Khí", "guard", (170, 180, 200), (200, 300), 20),
                npc("mech_smith", "Thợ máy Cổ Khí", "villager", (200, 150, 80), (470, 380), 16),
                npc("mech_trader", "Thương nhân linh kiện", "merchant", (190, 190, 210), (660, 430))]),
}


class DemonKing(Boss):
    """Giáp tối chặn phần lớn sát thương; combo phá giáp trong 4 giây."""
    def damage(self, amount, pierce=False):
        self.hp -= amount if self.broken > 0 else amount * 0.3

    def tick(self, dt):
        self.broken -= dt
        super().tick(dt)
