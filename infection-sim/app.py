"""Interactive launcher — pick disease + params, run simulation, repeat.
Window is resizable; layout and fonts scale with the current window size."""

import pygame

from plagues import DEFAULT_PLAGUE_ID, PLAGUES, PLAGUE_ORDER, build_config
from simulation import Simulation, SIM_WIDTH, SIM_HEIGHT
from renderer import Renderer


INITIAL_WIN_W = 540
INITIAL_WIN_H = 960
MIN_WIN_W = 380
MIN_WIN_H = 680
CANVAS_ASPECT = SIM_WIDTH / SIM_HEIGHT  # 0.75
WINDOW_FLAGS = pygame.RESIZABLE | getattr(pygame, "MAXIMIZED", 0)

BG = (2, 6, 10)
PANEL = (5, 10, 15)
ACCENT = (255, 64, 32)
TEXT = (230, 230, 230)
MUTED = (150, 150, 150)
HEALTHY = (100, 220, 255)
INFECTED = (255, 64, 32)
IMMUNE_C = (46, 255, 122)
DEAD_C = (80, 80, 80)

INFO_BG = (10, 14, 20)
INFO_BORDER = (60, 22, 16)


def _font(size):
    size = max(8, int(size))
    name = pygame.font.match_font("couriernew,consolas,monospace")
    return pygame.font.Font(name, size) if name else pygame.font.SysFont("monospace", size)


def _initial_window_size():
    sizes = pygame.display.get_desktop_sizes()
    if sizes:
        screen_w, screen_h = sizes[0]
    else:
        info = pygame.display.Info()
        screen_w, screen_h = info.current_w, info.current_h
    return max(MIN_WIN_W, screen_w), max(MIN_WIN_H, screen_h)


class Slider:
    def __init__(self, key, label, lo, hi, step, decimals):
        self.key = key
        self.label = label
        self.lo = lo
        self.hi = hi
        self.step = step
        self.decimals = decimals
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.dragging = False

    def value_to_x(self, value):
        t = (value - self.lo) / (self.hi - self.lo)
        return self.rect.x + t * self.rect.w

    def x_to_value(self, x):
        t = max(0, min(1, (x - self.rect.x) / self.rect.w))
        raw = self.lo + t * (self.hi - self.lo)
        snapped = round(raw / self.step) * self.step
        return max(self.lo, min(self.hi, snapped))

    def handle(self, event, config):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            hit = self.rect.inflate(10, 24)
            if hit.collidepoint(mx, my):
                self.dragging = True
                config[self.key] = self.x_to_value(mx)
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            config[self.key] = self.x_to_value(event.pos[0])
            return True
        return False

    def draw(self, surf, config, font_label, font_val):
        lbl = font_label.render(self.label, True, MUTED)
        surf.blit(lbl, (self.rect.x, self.rect.y - lbl.get_height() - 4))

        pygame.draw.rect(surf, (20, 20, 24), self.rect, border_radius=2)
        val = config[self.key]
        fx = int(self.value_to_x(val))
        filled = pygame.Rect(self.rect.x, self.rect.y, fx - self.rect.x, self.rect.h)
        pygame.draw.rect(surf, ACCENT, filled, border_radius=2)
        handle_r = max(5, self.rect.h + 2)
        pygame.draw.circle(surf, ACCENT, (fx, self.rect.y + self.rect.h // 2), handle_r)
        pygame.draw.circle(surf, (255, 200, 180), (fx, self.rect.y + self.rect.h // 2), max(2, handle_r // 2))

        fmt = f"{{:.{self.decimals}f}}" if self.decimals else "{:.0f}"
        vtxt = font_val.render(fmt.format(val), True, ACCENT)
        surf.blit(vtxt, (self.rect.x, self.rect.y + self.rect.h + 4))


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Infection Simulator")
        initial_w, initial_h = _initial_window_size()
        self.screen = pygame.display.set_mode(
            (initial_w, initial_h), WINDOW_FLAGS
        )
        initial_w, initial_h = self.screen.get_size()
        self.clock = pygame.time.Clock()

        self.selected_plague_id = DEFAULT_PLAGUE_ID
        self.config = build_config(
            self.selected_plague_id,
            resolution=[SIM_WIDTH, SIM_HEIGHT],
        )
        self.sliders = []

        # layout vars, filled by _relayout()
        self.win_w = initial_w
        self.win_h = initial_h
        self.canvas_rect = pygame.Rect(0, 0, SIM_WIDTH, SIM_HEIGHT)
        self.disease_buttons = []
        self.info_rect = pygame.Rect(0, 0, 0, 0)
        self.start_button = pygame.Rect(0, 0, 0, 0)
        self.legend_y = 0
        self.font_tiny = self.font_small = self.font_body = None
        self.font_btn = self.font_title = self.font_label = self.font_header = None
        self.sim_surface = pygame.Surface((SIM_WIDTH, SIM_HEIGHT))

        self.state = "menu"  # menu | intro | running | outro
        self.sim = None
        self.renderer = None
        self.intro_frames = 0
        self.outro_frames = 0
        self.outcome = None

        # Sim-view state (speed toggle, top bar)
        self.speed_options = [1, 2, 4, 8]
        self.speed_index = 0
        self.sim_canvas_rect = pygame.Rect(0, 0, 0, 0)
        self.sim_speed_btn = pygame.Rect(0, 0, 0, 0)
        self.sim_back_btn = pygame.Rect(0, 0, 0, 0)

        self._relayout(initial_w, initial_h)
        self._relayout_sim_view()

    # ---- responsive layout ----

    def _relayout(self, w, h):
        w = max(MIN_WIN_W, w)
        h = max(MIN_WIN_H, h)
        self.win_w = w
        self.win_h = h
        self._relayout_sim_view()

        # Font sizes scale with window width.
        fs = w / INITIAL_WIN_W
        self.font_tiny = _font(10 * fs)
        self.font_label = _font(9 * fs)
        self.font_small = _font(12 * fs)
        self.font_body = _font(14 * fs)
        self.font_btn = _font(15 * fs)
        self.font_header = _font(11 * fs)
        self.font_title = _font(22 * fs)

        pad = max(10, int(14 * fs))
        header_h = int(60 * fs)

        # Controls footprint: plague pills + info panel + start button + legend.
        pill_h = int(self.font_small.get_height() + 10)
        pill_area_h = pill_h * 3 + 12  # allow 3 rows worst case
        info_h = max(96, int(132 * fs))
        start_btn_h = max(38, int(46 * fs))
        legend_h = int(self.font_small.get_height() + 16)
        controls_h = pill_area_h + info_h + start_btn_h + legend_h + pad * 3

        # Canvas area = everything between header and controls, constrained to 3:4 aspect.
        avail_h = h - header_h - controls_h - pad
        avail_w = w - pad * 2
        if avail_h < 120:
            avail_h = 120
        canvas_h = avail_h
        canvas_w = int(canvas_h * CANVAS_ASPECT)
        if canvas_w > avail_w:
            canvas_w = avail_w
            canvas_h = int(canvas_w / CANVAS_ASPECT)
        cx = (w - canvas_w) // 2
        cy = header_h
        self.canvas_rect = pygame.Rect(cx, cy, canvas_w, canvas_h)

        # Disease pills — pack into rows below the canvas.
        self.disease_buttons = []
        btn_y = self.canvas_rect.bottom + pad
        btn_x = pad
        gap = max(4, int(6 * fs))
        for plague_id in PLAGUE_ORDER:
            name = PLAGUES[plague_id]["name"]
            text_w, text_h = self.font_small.size(name)
            bw = text_w + int(22 * fs)
            bh = text_h + int(10 * fs)
            if btn_x + bw > w - pad:
                btn_x = pad
                btn_y += bh + gap
            self.disease_buttons.append((plague_id, pygame.Rect(btn_x, btn_y, bw, bh)))
            btn_x += bw + gap
        last_row_bottom = btn_y + (self.disease_buttons[0][1].h if self.disease_buttons else 0)

        # Sliders — 2-column grid.
        info_top = last_row_bottom + int(20 * fs)
        self.info_rect = pygame.Rect(pad, info_top, w - pad * 2, info_h)
        self.start_button = pygame.Rect(pad, self.info_rect.bottom + int(18 * fs), w - pad * 2, start_btn_h)
        self.legend_y = self.start_button.bottom + int(12 * fs)

        # If the controls push past the bottom, shrink canvas.
        if self.legend_y + legend_h > h:
            overflow = self.legend_y + legend_h - h
            new_canvas_h = max(120, self.canvas_rect.h - overflow)
            new_canvas_w = int(new_canvas_h * CANVAS_ASPECT)
            self.canvas_rect = pygame.Rect(
                (w - new_canvas_w) // 2, header_h, new_canvas_w, new_canvas_h
            )
            # Re-run pill + info layout with shifted canvas.
            self._relayout_controls_only(pad, fs, info_h, start_btn_h)

    def _relayout_controls_only(self, pad, fs, info_h, start_btn_h):
        self.disease_buttons = []
        btn_y = self.canvas_rect.bottom + pad
        btn_x = pad
        gap = max(4, int(6 * fs))
        for plague_id in PLAGUE_ORDER:
            name = PLAGUES[plague_id]["name"]
            text_w, text_h = self.font_small.size(name)
            bw = text_w + int(22 * fs)
            bh = text_h + int(10 * fs)
            if btn_x + bw > self.win_w - pad:
                btn_x = pad
                btn_y += bh + gap
            self.disease_buttons.append((plague_id, pygame.Rect(btn_x, btn_y, bw, bh)))
            btn_x += bw + gap
        last_row_bottom = btn_y + (self.disease_buttons[0][1].h if self.disease_buttons else 0)
        info_top = last_row_bottom + int(20 * fs)
        self.info_rect = pygame.Rect(pad, info_top, self.win_w - pad * 2, info_h)
        self.start_button = pygame.Rect(
            pad,
            self.info_rect.bottom + int(18 * fs),
            self.win_w - pad * 2,
            start_btn_h,
        )
        self.legend_y = self.start_button.bottom + int(12 * fs)

    def _relayout_sim_view(self):
        """Running/intro/outro layout: full-window canvas with a top bar."""
        w, h = self.win_w, self.win_h
        fs = w / INITIAL_WIN_W
        pad = max(8, int(12 * fs))
        bar_h = max(36, int(44 * fs))

        btn_w = max(90, int(110 * fs))
        self.sim_back_btn = pygame.Rect(pad, pad, btn_w, bar_h)
        self.sim_speed_btn = pygame.Rect(w - pad - btn_w, pad, btn_w, bar_h)

        avail_top = pad + bar_h + pad
        avail_h = h - avail_top - pad
        avail_w = w - pad * 2
        canvas_h = avail_h
        canvas_w = int(canvas_h * CANVAS_ASPECT)
        if canvas_w > avail_w:
            canvas_w = avail_w
            canvas_h = int(canvas_w / CANVAS_ASPECT)
        cx = (w - canvas_w) // 2
        cy = avail_top + (avail_h - canvas_h) // 2
        self.sim_canvas_rect = pygame.Rect(cx, cy, canvas_w, canvas_h)

        # Retarget the renderer at the new canvas size so drawing stays crisp.
        if self.renderer is not None:
            self.renderer.set_render_size(canvas_w, canvas_h)

    # ---- main loop ----

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.VIDEORESIZE:
                    self.screen = pygame.display.set_mode(
                        (event.w, event.h), pygame.RESIZABLE
                    )
                    self._relayout(event.w, event.h)
                    continue
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    if self.state in ("intro", "running", "outro"):
                        self._return_to_menu()
                    else:
                        pygame.quit()
                        return
                if self.state == "menu":
                    self._menu_event(event)
                elif self.state in ("intro", "running", "outro"):
                    self._sim_view_event(event)

            if self.state == "menu":
                self._draw_menu()
            elif self.state == "intro":
                self._tick_intro()
            elif self.state == "running":
                self._tick_running()
            elif self.state == "outro":
                self._tick_outro()

            pygame.display.flip()
            self.clock.tick(60)

    # ---- menu ----

    def _select_plague(self, plague_id):
        self.selected_plague_id = plague_id
        self.config = build_config(
            plague_id,
            resolution=[SIM_WIDTH, SIM_HEIGHT],
        )

    def _sim_view_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if self.sim_back_btn.collidepoint(mx, my):
                self._return_to_menu()
                return
            if self.sim_speed_btn.collidepoint(mx, my):
                self.speed_index = (self.speed_index + 1) % len(self.speed_options)
                return
            if self.state == "outro":
                self._return_to_menu()

    def _menu_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            for plague_id, rect in self.disease_buttons:
                if rect.collidepoint(mx, my):
                    self._select_plague(plague_id)
                    return
            if self.start_button.collidepoint(mx, my):
                self._start_simulation()
                return

    def _blit_sim_surface(self, sim_surf):
        scaled = pygame.transform.smoothscale(sim_surf, self.canvas_rect.size)
        self.screen.blit(scaled, self.canvas_rect.topleft)

    def _draw_sim_view(self, sim_surf):
        screen = self.screen
        screen.fill(BG)

        # Canvas
        border = self.sim_canvas_rect.inflate(4, 4)
        pygame.draw.rect(screen, (50, 14, 10), border, border_radius=8)
        pygame.draw.rect(screen, PANEL, self.sim_canvas_rect)
        if sim_surf.get_size() == self.sim_canvas_rect.size:
            screen.blit(sim_surf, self.sim_canvas_rect.topleft)
        else:
            scaled = pygame.transform.smoothscale(sim_surf, self.sim_canvas_rect.size)
            screen.blit(scaled, self.sim_canvas_rect.topleft)

        # Back button
        self._draw_bar_button(self.sim_back_btn, "◀ BACK", MUTED, (20, 20, 24))

        # Speed button
        speed = self.speed_options[self.speed_index]
        self._draw_bar_button(self.sim_speed_btn, f"⏩ {speed}x", ACCENT, (40, 10, 8))

    def _draw_bar_button(self, rect, text, text_color, fill):
        screen = self.screen
        pygame.draw.rect(screen, fill, rect, border_radius=8)
        pygame.draw.rect(screen, text_color, rect, 1, border_radius=8)
        t = self.font_btn.render(text, True, text_color)
        screen.blit(t, (rect.x + (rect.w - t.get_width()) // 2,
                        rect.y + (rect.h - t.get_height()) // 2))

    def _draw_menu(self, preview_surf=None):
        screen = self.screen
        screen.fill(BG)

        # Header
        label = self.font_header.render("PATHOGEN SIMULATOR", True, ACCENT)
        screen.blit(label, ((self.win_w - label.get_width()) // 2, int(14 * self.win_w / INITIAL_WIN_W)))
        title = self.font_title.render("INFECTION", True, TEXT)
        screen.blit(title, ((self.win_w - title.get_width()) // 2,
                            int(30 * self.win_w / INITIAL_WIN_W)))

        # Canvas frame
        border = self.canvas_rect.inflate(4, 4)
        pygame.draw.rect(screen, (50, 14, 10), border, border_radius=8)
        pygame.draw.rect(screen, PANEL, self.canvas_rect)

        if preview_surf is not None:
            self._blit_sim_surface(preview_surf)
        else:
            self._draw_idle_canvas()

        # Disease pills
        for plague_id, rect in self.disease_buttons:
            name = PLAGUES[plague_id]["name"]
            selected = plague_id == self.selected_plague_id
            bg = (40, 10, 8) if selected else (18, 18, 22)
            border_col = ACCENT if selected else (60, 60, 70)
            pygame.draw.rect(screen, bg, rect, border_radius=rect.h // 2)
            pygame.draw.rect(screen, border_col, rect, 1, border_radius=rect.h // 2)
            color = ACCENT if selected else MUTED
            text = self.font_small.render(name, True, color)
            screen.blit(text, (rect.x + (rect.w - text.get_width()) // 2,
                               rect.y + (rect.h - text.get_height()) // 2))

        self._draw_plague_info()

        # Start button
        pygame.draw.rect(screen, (180, 20, 16), self.start_button, border_radius=8)
        pygame.draw.rect(screen, ACCENT, self.start_button.inflate(-4, -4), border_radius=6)
        btxt = self.font_btn.render("▶  START SIMULATION", True, (255, 255, 255))
        screen.blit(btxt, (self.start_button.x + (self.start_button.w - btxt.get_width()) // 2,
                           self.start_button.y + (self.start_button.h - btxt.get_height()) // 2))

        # Legend
        legend_items = [("● HEALTHY", HEALTHY), ("● INFECTED", INFECTED),
                        ("● IMMUNE", IMMUNE_C), ("✕ DEAD", DEAD_C)]
        spacing = self.win_w // len(legend_items)
        for i, (txt, color) in enumerate(legend_items):
            t = self.font_small.render(txt, True, color)
            screen.blit(t, (i * spacing + (spacing - t.get_width()) // 2, self.legend_y))

    def _draw_plague_info(self):
        plague = PLAGUES[self.selected_plague_id]
        rect = self.info_rect
        pygame.draw.rect(self.screen, INFO_BG, rect, border_radius=10)
        pygame.draw.rect(self.screen, INFO_BORDER, rect, 1, border_radius=10)

        pad = max(10, rect.w // 30)
        title = self.font_body.render(plague["name"].upper(), True, ACCENT)
        self.screen.blit(title, (rect.x + pad, rect.y + pad))

        tagline = self.font_small.render(plague["tagline"], True, TEXT)
        self.screen.blit(tagline, (rect.x + pad, rect.y + pad + title.get_height() + 6))

        base_y = rect.y + pad + title.get_height() + tagline.get_height() + 18
        line_gap = max(16, self.font_small.get_height() + 4)
        for idx, ability in enumerate(plague["abilities"][:3]):
            text = self.font_small.render(f"> {ability}", True, MUTED)
            self.screen.blit(text, (rect.x + pad, base_y + idx * line_gap))

    def _draw_idle_canvas(self):
        cr = self.canvas_rect
        cx = cr.centerx
        cy = cr.centery
        glow_r = min(cr.w, cr.h) // 3
        glow = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        for i in range(5, 0, -1):
            pygame.draw.circle(glow, (255, 60, 40, 10 + i * 4), (glow_r, glow_r), glow_r // 5 * i)
        self.screen.blit(glow, (cx - glow_r, cy - glow_r))

        import random as _r
        _r.seed(42)
        for _ in range(30):
            px = cr.x + _r.randint(20, cr.w - 20)
            py = cr.y + _r.randint(60, cr.h - 60)
            pygame.draw.circle(self.screen, (30, 60, 80), (px, py), max(4, cr.w // 60))

        t1 = self.font_title.render("INFECTION", True, ACCENT)
        self.screen.blit(t1, (cx - t1.get_width() // 2, cy - t1.get_height()))
        t2 = self.font_small.render("SIMULATION", True, (120, 120, 120))
        self.screen.blit(t2, (cx - t2.get_width() // 2, cy + 4))

    # ---- simulation lifecycle ----

    def _start_simulation(self):
        cfg = build_config(
            self.selected_plague_id,
            resolution=[SIM_WIDTH, SIM_HEIGHT],
            duration_seconds=60,
            fps=60,
        )
        self.config = dict(cfg)
        self.sim = Simulation(cfg)
        self.renderer = Renderer(
            self.sim,
            cfg["disease"],
            self.sim_canvas_rect.w,
            self.sim_canvas_rect.h,
        )
        self.intro_frames = 0
        self.outro_frames = 0
        self.outcome = None
        self.speed_index = 0
        self.state = "intro"

    def _return_to_menu(self):
        self.sim = None
        self.renderer = None
        self.state = "menu"

    def _tick_intro(self):
        seconds_left = max(0, 3 - self.intro_frames / 60)
        surf = self.renderer.draw_intro(seconds_left)
        self._draw_sim_view(surf)
        self.intro_frames += 1
        if self.intro_frames >= 180:
            self.state = "running"
            print(f"[{self.config['disease']}] simulation started — "
                  f"{self.config['cell_count']} cells, {int(self.config['immune_count'])} immune")

    def _tick_running(self):
        speed = self.speed_options[self.speed_index]
        for _ in range(speed):
            self.sim.update()
            if self.sim.finished:
                break
        surf = self.renderer.draw()
        self._draw_sim_view(surf)
        if self.sim.finished or self.sim.elapsed_seconds() >= self.sim.duration:
            self.outcome = self.sim.outcome or (
                "contained" if self.sim.counts()[1] == 0 else "pandemic")
            healthy, infected, dead = self.sim.counts()
            print(f"[{self.config['disease']}] outcome: {self.outcome.upper()} — "
                  f"healthy={healthy} infected={infected} dead={dead} "
                  f"time={self.sim.elapsed_seconds():0.1f}s")
            self.state = "outro"

    def _tick_outro(self):
        surf = self.renderer.draw_outro(self.outcome)
        self._draw_sim_view(surf)
        self.outro_frames += 1
        if self.outro_frames >= 180:
            self._return_to_menu()


def main():
    App().run()


if __name__ == "__main__":
    main()
