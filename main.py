import pygame
import math
import datetime
import time
import sys

# ─── Настройки окна ───────────────────────────────────────────────
RES = 800
CENTER = (RES // 2, RES // 2)
FPS = 60

# ─── Цвета ────────────────────────────────────────────────────────
CLR_BEZEL   = (40, 40, 40)
CLR_DIAL    = (15, 15, 15)
CLR_MARK    = (210, 210, 210)
CLR_LUME    = (160, 210, 150)   # Люминесцентный зелёный
CLR_RED     = (140, 20, 20)
CLR_TABLE   = (80, 80, 80)      # Фон «стола»
CLR_OUTLINE = (20, 20, 20)      # Контур стрелок
CLR_SUB_BG  = (5, 5, 5)         # Фон субциферблатов
CLR_DIM     = (100, 100, 100)   # Тусклый текст
CLR_GREEN   = (0, 200, 0)       # Индикатор «работает»

# ─── Радиусы ──────────────────────────────────────────────────────
R_BEZEL_OUTER = 385
R_BEZEL_INNER = 380
R_DIAL        = 360
R_MARK        = 355
R_HOUR_NUM    = 280
R_CENTER_DOT  = 15

R_UP_SUB = 105
R_UP_NUM = 65
R_DN_SUB = 115
R_DN_NUM = 85

# ─── Кнопки (под циферблатом) ─────────────────────────────────────
BTN_RADIUS     = 45
BTN_FLIGHT_POS = (CENTER[0] - 335, CENTER[1] + 280)   # Левая  (чёрная — ПОЛЁТ)
BTN_STOPW_POS  = (CENTER[0] + 335, CENTER[1] + 280)   # Правая (красная — ПУСК)

# ─── Ушки крепления ───────────────────────────────────────────────
LUG_LEFT  = (CENTER[0] - 340, CENTER[1] + 100)   # ~8 часов
LUG_RIGHT = (CENTER[0] + 340, CENTER[1] + 100)   # ~4-5 часов
LUG_RX, LUG_RY = 30, 70


# ═══════════════════════════════════════════════════════════════════
class Timer:
    """Таймер с тремя состояниями: IDLE → RUNNING → STOPPED → IDLE.

    Нажатие кнопки переключает по циклу:
      IDLE    → RUNNING   (запуск)
      RUNNING → STOPPED   (пауза, показ накопленного)
      STOPPED → IDLE      (сброс в ноль)
    """

    IDLE    = 0
    RUNNING = 1
    STOPPED = 2

    def __init__(self):
        self.state       = self.IDLE
        self._start      = 0.0
        self._accumulated = 0.0

    def press(self):
        """Обработка нажатия кнопки."""
        if self.state == self.IDLE:
            self.state       = self.RUNNING
            self._start      = time.time()
        elif self.state == self.RUNNING:
            self.state       = self.STOPPED
            self._accumulated += time.time() - self._start
        elif self.state == self.STOPPED:
            self.state       = self.IDLE
            self._accumulated = 0.0

    @property
    def elapsed(self) -> float:
        """Прошедшее время в секундах."""
        if self.state == self.RUNNING:
            return self._accumulated + (time.time() - self._start)
        return self._accumulated

    @property
    def is_running(self) -> bool:
        return self.state == self.RUNNING


# ═══════════════════════════════════════════════════════════════════
class Achs1Clock:
    """Авиационный хронометр АЧС-1 — эмуляция на pygame."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((RES, RES))
        pygame.display.set_caption("Авиационный хронометр АЧС-1")
        self.clock = pygame.time.Clock()

        # Центры субциферблатов
        self.up_c = (CENTER[0], CENTER[1] - 140)
        self.dn_c = (CENTER[0], CENTER[1] + 150)

        # Таймеры
        self.stopwatch = Timer()   # Нижняя кнопка (ПУСК)  — секундомер
        self.flight    = Timer()   # Верхняя кнопка (ПОЛЁТ) — время полёта

        # Шрифты
        self.font_main = pygame.font.SysFont("Verdana", 55, bold=True)
        self.font_sub  = pygame.font.SysFont("Verdana", 28, bold=True)
        self.font_tiny = pygame.font.SysFont("Verdana", 14, bold=True)

    # ─── Утилиты ──────────────────────────────────────────────────

    @staticmethod
    def _polar(center, radius, clock_angle):
        """Координаты точки на окружности.

        clock_angle — «часовой» угол: 0 = верх, возрастает по часовой стрелке.
        """
        rad = math.radians(clock_angle - 90)
        return (center[0] + radius * math.cos(rad),
                center[1] + radius * math.sin(rad))

    @staticmethod
    def _in_circle(point, center, radius):
        """True, если point внутри круга с центром center и радиусом radius."""
        dx = point[0] - center[0]
        dy = point[1] - center[1]
        return dx * dx + dy * dy <= radius * radius

    def draw_arced_text(self, center, text, radius, start_angle,
                        font, color, spacing=10):
        """Рисует текст по дуге."""
        for i, char in enumerate(text):
            angle = start_angle + i * spacing
            x, y = self._polar(center, radius, angle)
            char_surf = font.render(char, True, color)
            char_surf = pygame.transform.rotate(char_surf, -angle)
            self.screen.blit(char_surf, char_surf.get_rect(center=(x, y)))

    def draw_hand(self, center, clock_angle, length, width, color,
                  tail=0, needle_width=2):
        """Рисует стрелку: тело → игла, опционально противовес.

        clock_angle — направление (0 = верх, по часовой, градусы).
        tail        — длина противовеса (0 = нет).
        """
        body_end = self._polar(center, length * 0.75, clock_angle)
        tip      = self._polar(center, length, clock_angle)

        # Контур + заливка тела
        pygame.draw.line(self.screen, CLR_OUTLINE, center, body_end, width + 4)
        pygame.draw.line(self.screen, color, center, body_end, width)
        # Игла
        pygame.draw.line(self.screen, color, body_end, tip, needle_width)

        # Противовес
        if tail > 0:
            tail_end = self._polar(center, tail, clock_angle + 180)
            pygame.draw.line(self.screen, color, center, tail_end, width + 2)

    # ─── Корпус ───────────────────────────────────────────────────

    def draw_body(self):
        """Боковые крепления («ушки») и безель."""
        # Левое ухо (~8 часов)
        pygame.draw.ellipse(self.screen, CLR_BEZEL,
                            (LUG_LEFT[0] - LUG_RX, LUG_LEFT[1] - LUG_RY,
                             LUG_RX * 2, LUG_RY * 2))
        # Правое ухо (~4-5 часов)
        pygame.draw.ellipse(self.screen, CLR_BEZEL,
                            (LUG_RIGHT[0] - LUG_RX, LUG_RIGHT[1] - LUG_RY,
                             LUG_RX * 2, LUG_RY * 2))
        # Основной корпус
        pygame.draw.circle(self.screen, (10, 10, 10), CENTER, R_BEZEL_OUTER)
        pygame.draw.circle(self.screen, CLR_BEZEL, CENTER, R_BEZEL_INNER)
        pygame.draw.circle(self.screen, CLR_DIAL, CENTER, R_DIAL)

    def draw_knobs(self):
        """Кнопки под циферблатом: левая (ПОЛЁТ) и правая (ПУСК)."""
        # ── Левая кнопка — ПОЛЁТ (чёрная) ──
        lx, ly = BTN_FLIGHT_POS
        pygame.draw.circle(self.screen, (80, 80, 80), (lx, ly), BTN_RADIUS)
        pygame.draw.circle(self.screen, (35, 35, 35), (lx, ly), 32)
        # Красная точка-индикатор
        pygame.draw.circle(self.screen, CLR_RED, (lx, ly), 6)

        # ── Правая кнопка — ПУСК (красная) ──
        rx, ry = BTN_STOPW_POS
        pygame.draw.circle(self.screen, (180, 180, 180), (rx, ry), BTN_RADIUS)
        pygame.draw.circle(self.screen, (150, 150, 150), (rx, ry), 42)
        pygame.draw.circle(self.screen, CLR_RED, (rx, ry), 32)

    # ─── Циферблаты ───────────────────────────────────────────────

    def draw_main_marks(self):
        """Минутные/часовые риски и цифры основного циферблата."""
        for i in range(60):
            is_major = i % 5 == 0
            length = 25 if is_major else 10
            p1 = self._polar(CENTER, R_MARK, i * 6)
            p2 = self._polar(CENTER, R_MARK - length, i * 6)
            pygame.draw.line(self.screen, CLR_MARK, p1, p2,
                             4 if is_major else 2)

        for i in range(1, 13):
            pos = self._polar(CENTER, R_HOUR_NUM, i * 30)
            txt = self.font_main.render(str(i), True, CLR_MARK)
            self.screen.blit(txt, txt.get_rect(center=pos))

    def draw_upper_subdial(self):
        """Верхний субциферблат — ВРЕМЯ ПОЛЕТА (0–12 ч)."""
        pygame.draw.circle(self.screen, CLR_SUB_BG, self.up_c, R_UP_SUB)
        pygame.draw.circle(self.screen, CLR_MARK, self.up_c, R_UP_SUB, 2)
        self.draw_arced_text(self.up_c, "ВРЕМЯ ПОЛЕТА", 82, -50,
                             self.font_tiny, CLR_MARK, 8)
        # Красный кружок-индикатор (зелёный при работе)
        ind_color = CLR_GREEN if self.flight.is_running else CLR_RED
        pygame.draw.circle(self.screen, ind_color,
                           (self.up_c[0], self.up_c[1] + 35), 8)
        # Риски и цифры
        for i in range(12):
            a = i * 30
            is_major = i % 3 == 0
            p1 = self._polar(self.up_c, R_UP_SUB - 2, a)
            p2 = self._polar(self.up_c, R_UP_SUB - 2 - (8 if is_major else 4), a)
            pygame.draw.line(self.screen, CLR_MARK, p1, p2,
                             2 if is_major else 1)
        for i in range(1, 13):
            pos = self._polar(self.up_c, R_UP_NUM, i * 30)
            txt = self.font_tiny.render(str(i), True, CLR_MARK)
            self.screen.blit(txt, txt.get_rect(center=pos))

    def draw_lower_subdial(self):
        """Нижний субциферблат — МИН (0–30 мин секундомера)."""
        pygame.draw.circle(self.screen, CLR_SUB_BG, self.dn_c, R_DN_SUB)
        pygame.draw.circle(self.screen, CLR_MARK, self.dn_c, R_DN_SUB, 2)
        self.draw_arced_text(self.dn_c, "МИН", 45, -12,
                             self.font_sub, CLR_MARK, 12)
        # Риски (30 штук — по одной на минуту)
        for i in range(30):
            is_major = i % 5 == 0
            length = 12 if is_major else 6
            p1 = self._polar(self.dn_c, R_DN_SUB - 2, i * 12)
            p2 = self._polar(self.dn_c, R_DN_SUB - 2 - length, i * 12)
            pygame.draw.line(self.screen, CLR_MARK, p1, p2,
                             3 if is_major else 1)
        # Цифры (0, 5, 10, 15, 20, 25, 30)
        for i in range(0, 31, 5):
            pos = self._polar(self.dn_c, R_DN_NUM, i * 12)
            txt = self.font_tiny.render(str(i), True, CLR_MARK)
            self.screen.blit(txt, txt.get_rect(center=pos))

    def draw_dial_labels(self):
        """Надписи на циферблате."""
        for text, dx in (("2 СУТОК", -160), ("83134 В", 100)):
            surf = self.font_tiny.render(text, True, CLR_DIM)
            self.screen.blit(surf, (CENTER[0] + dx, CENTER[1] - 10))

    # ─── Стрелки ──────────────────────────────────────────────────

    def draw_hands(self, t: datetime.datetime):
        """Рассчитывает углы и рисует все стрелки."""
        # ── Основные стрелки: реальное время ──
        hour_val = (t.hour % 12) * 60 + t.minute
        self.draw_hand(CENTER, hour_val * 0.5, 190, 14, CLR_LUME)

        min_val = t.minute * 60 + t.second
        self.draw_hand(CENTER, min_val * 0.1, 310, 10, CLR_LUME)

        # ── Секундомер (красная кнопка ПУСК) ──
        sw_elapsed = self.stopwatch.elapsed
        sw_secs = sw_elapsed % 60
        sw_mins = (sw_elapsed / 60) % 30

        # Центральная секундная стрелка (игла) — КРАСНАЯ, управляется секундомером
        sw_sec_angle = (sw_secs / 60) * 360
        sec_tip  = self._polar(CENTER, 340, sw_sec_angle)
        sec_tail = self._polar(CENTER, 60, sw_sec_angle + 180)
        pygame.draw.line(self.screen, CLR_RED, CENTER, sec_tip, 2)
        pygame.draw.line(self.screen, CLR_RED, CENTER, sec_tail, 4)

        # Нижний субциферблат — минуты секундомера (КРАСНАЯ стрелка)
        sw_min_angle = (sw_mins / 30) * 360
        self.draw_hand(self.dn_c, sw_min_angle, 90, 4, CLR_RED)

        # ── Время полёта (чёрная кнопка) ──
        fl_elapsed = self.flight.elapsed
        fl_hours = (fl_elapsed / 3600) % 12

        # Верхний субциферблат — часы полёта
        fl_hour_angle = (fl_hours / 12) * 360
        self.draw_hand(self.up_c, fl_hour_angle, 55, 6, CLR_LUME)

        # Центральные точки
        pygame.draw.circle(self.screen, (0, 0, 0), CENTER, R_CENTER_DOT)
        pygame.draw.circle(self.screen, (0, 0, 0), self.up_c, 5)
        pygame.draw.circle(self.screen, (0, 0, 0), self.dn_c, 5)

    # ─── Главный цикл ─────────────────────────────────────────────

    def run(self):
        """Основной цикл приложения."""
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self._in_circle(event.pos, BTN_STOPW_POS, BTN_RADIUS):
                        self.stopwatch.press()
                    elif self._in_circle(event.pos, BTN_FLIGHT_POS, BTN_RADIUS):
                        self.flight.press()

            self.screen.fill(CLR_TABLE)
            self.draw_body()
            self.draw_main_marks()
            self.draw_upper_subdial()
            self.draw_lower_subdial()

            t = datetime.datetime.now()
            self.draw_hands(t)

            self.draw_knobs()
            self.draw_dial_labels()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Achs1Clock().run()
