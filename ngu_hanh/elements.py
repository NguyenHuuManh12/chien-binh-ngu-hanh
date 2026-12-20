"""Lớp trung gian giữa nguồn điều khiển và combat."""
import time
import sound
import pygame
from config import KEY_ORDER, NAMES, SEQUENCES, STEP_TIMEOUT, CHAIN_GRACE, FAIL_GRACE


class ElementController:
    def __init__(self):
        self.current, self.previous = 0, None
        self.unlocked = set()
        self.selected = False
        self._held, self._skill = {}, 0
        self.grace_until = 0                  # sau khi TUNG CHIÊU: dáng tay đang làm không đổi hệ (bỏ qua hẳn)
        self.fail_until = 0                   # sau khi LÀM SAI bước: chưa đổi hệ; hết thời gian mà vẫn giữ dáng đó thì mới áp dụng
        self.flash = ((), 0)              # chuỗi vừa hoàn thành, để HUD sáng đèn
        self.reset_seq()

    def reset_seq(self, notice=""):
        self.seq, self.seq_until = [], 0
        self.notice = (notice, time.monotonic() + 1.2)

    def select(self, element):
        if element not in self.unlocked:
            return
        if self.selected and element != self.current:
            self.previous = self.current
        if not self.selected or element != self.current:
            self.reset_seq()
        self.current, self.selected = element, True

    def push_seal(self, pose):
        """Trả về True nếu thế tay này thuộc chuỗi kết ấn (không dùng để đổi hệ)."""
        self.tick()
        if not self.selected or (not self.seq and pose != 0):
            return False
        if self.seq and pose == self.seq[-1]:
            return True                   # camera chớp: không tính hai lần
        seqs = SEQUENCES[self.current]            # chuỗi kết ấn của NGUYÊN TỐ ĐANG CHỌN
        trial = tuple(self.seq + [pose])
        if not any(tuple(s)[:len(trial)] == trial for s in seqs):
            self.reset_seq("Sai ấn, làm lại từ nắm đấm")
            self.fail_until = time.monotonic() + FAIL_GRACE        # đang sửa lỗi: chưa đổi hệ nhầm
            return True
        self.seq, self.seq_until = list(trial), time.monotonic() + STEP_TIMEOUT
        print(f"[ẤN] {NAMES[self.current]} {len(trial)}/3: {trial}")
        sound.sfx("seal", len(trial))
        if len(trial) == 3:
            self._skill = [tuple(s) for s in seqs].index(trial) + 1
            self.flash = (trial, time.monotonic() + 0.6)
            self.grace_until = time.monotonic() + CHAIN_GRACE
            self.reset_seq()
        return True

    def tick(self):
        if self.seq and time.monotonic() > self.seq_until:
            self.reset_seq("Hết giờ, chuỗi ấn đã reset" if len(self.seq) > 1 else "")      # mới có nắm đấm: im lặng reset

    def set_attack(self, source, held):
        self._held[source] = held

    @property
    def attacking(self):
        return any(self._held.values())

    def request_skill(self, slot):
        self._skill = slot

    def consume_skill(self):
        slot, self._skill = self._skill, 0
        return slot


class KeyboardInput:
    def __init__(self, controller):
        self.c = controller

    def handle(self, event):
        if event.type == pygame.KEYDOWN:
            if pygame.K_1 <= event.key <= pygame.K_5:
                n = event.key - pygame.K_1 + 1
                if event.mod & pygame.KMOD_SHIFT:                  # Shift+1..5: làm động tác "n ngón" trong chuỗi kết ấn
                    self.c.push_seal(n)
                else:
                    self.c.select(KEY_ORDER[n - 1])
            elif event.key in (pygame.K_z, pygame.K_x, pygame.K_c):     # từng bước
                self.c.push_seal({pygame.K_z: 0, pygame.K_x: 2, pygame.K_c: 5}[event.key])
            elif event.key in (pygame.K_f, pygame.K_v) and self.c.selected:  # tung nhanh
                self.c.request_skill(1 if event.key == pygame.K_f else 2)

    def poll(self):
        held = pygame.key.get_pressed()[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]
        self.c.set_attack("keyboard", held)
