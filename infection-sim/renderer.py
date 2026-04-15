"""Pygame rendering for phone-first simulation videos."""

import math

import pygame


BG = (5, 8, 14)
BG_GRID = (14, 18, 28)
BG_GLOW = (255, 88, 52)
CARD_FILL = (7, 11, 20)
CARD_GRID = (18, 23, 34)
CARD_BORDER = (244, 246, 255)
CARD_OUTLINE = (255, 255, 255)
HEALTHY = (100, 220, 255)
INFECTED_CORE = (255, 107, 53)
INFECTED_EDGE = (204, 16, 16)
INFECTED_SPIKE = (255, 64, 32)
IMMUNE = (46, 255, 122)
DEAD = (26, 26, 46)
WHITE = (255, 255, 255)
MUTED = (168, 172, 182)
RED = (255, 64, 32)
GREEN = (46, 255, 122)


def _font(size):
    size = max(8, int(size))
    name = pygame.font.match_font("couriernew,consolas,monospace")
    return pygame.font.Font(name, size) if name else pygame.font.SysFont("monospace", size)


class Renderer:
    def __init__(self, sim, disease_name, render_width=None, render_height=None):
        self.sim = sim
        self.disease = disease_name
        self.set_render_size(render_width or sim.width, render_height or sim.height)

    def set_render_size(self, width, height):
        width = max(64, int(width))
        height = max(64, int(height))
        self.w = width
        self.h = height
        self.surface = pygame.Surface((self.w, self.h))

        self.frame_pad = max(18, int(self.w * 0.07))
        self.header_h = max(92, int(self.h * 0.18))
        self.footer_h = max(88, int(self.h * 0.15))

        avail_w = self.w - self.frame_pad * 2
        avail_h = self.h - self.header_h - self.footer_h
        play_w = avail_w
        play_h = int(play_w * self.sim.height / self.sim.width)
        if play_h > avail_h:
            play_h = avail_h
            play_w = int(play_h * self.sim.width / self.sim.height)

        play_x = (self.w - play_w) // 2
        play_y = self.header_h + (avail_h - play_h) // 2
        self.play_rect = pygame.Rect(play_x, play_y, play_w, play_h)

        self.scale = play_w / self.sim.width
        self.cell_radius = self.sim.cell_radius * self.scale
        self.immune_radius = self.sim.immune_radius * self.scale
        self.card_radius = max(18, int(30 * self.scale))

        base = max(12, int(17 * self.scale))
        self.font_tiny = _font(base * 0.85)
        self.font_small = _font(base)
        self.font_mid = _font(base * 1.2)
        self.font_big = _font(base * 1.8)
        self.font_huge = _font(base * 2.7)

    def _sx(self, x):
        return self.play_rect.x + int(x * self.scale)

    def _sy(self, y):
        return self.play_rect.y + int(y * self.scale)

    def _s(self, value):
        return int(value * self.scale)

    def _wrap_text(self, text, font, max_width):
        words = text.split()
        if not words:
            return []
        lines = []
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            if font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
        return lines

    def _glow(self, surf, x, y, radius, color, alpha):
        if radius <= 0:
            return
        glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for i in range(4, 0, -1):
            rr = int(radius * i / 4)
            a = int(alpha * (i / 4) * 0.4)
            pygame.draw.circle(glow, (*color, a), (radius, radius), rr)
        surf.blit(glow, (x - radius, y - radius), special_flags=pygame.BLEND_RGBA_ADD)

    def _draw_background(self, surf):
        surf.fill(BG)
        self._glow(surf, self.w // 2, int(self.h * 0.28), int(self.w * 0.38), BG_GLOW, 18)
        self._glow(surf, self.w // 2, self.play_rect.centery, int(self.play_rect.w * 0.55), (90, 110, 255), 10)

        step = max(24, int(52 * self.scale))
        for x in range(0, self.w, step):
            pygame.draw.line(surf, BG_GRID, (x, 0), (x, self.h), 1)
        for y in range(0, self.h, step):
            pygame.draw.line(surf, BG_GRID, (0, y), (self.w, y), 1)

    def _draw_arena_frame(self, surf):
        glow_pad = max(10, int(16 * self.scale))
        glow_rect = self.play_rect.inflate(glow_pad * 2, glow_pad * 2)
        glow = pygame.Surface((glow_rect.w, glow_rect.h), pygame.SRCALPHA)
        local = pygame.Rect(glow_pad, glow_pad, self.play_rect.w, self.play_rect.h)
        for i in range(4, 0, -1):
            pad = i * max(2, int(4 * self.scale))
            alpha = 18 + i * 10
            pygame.draw.rect(
                glow,
                (*CARD_OUTLINE, alpha),
                local.inflate(pad * 2, pad * 2),
                max(1, int(self.scale * 1.2)),
                border_radius=self.card_radius + pad,
            )
        surf.blit(glow, glow_rect.topleft, special_flags=pygame.BLEND_RGBA_ADD)

        pygame.draw.rect(surf, CARD_FILL, self.play_rect, border_radius=self.card_radius)

        clip = surf.get_clip()
        surf.set_clip(self.play_rect)
        grid_step = max(20, int(40 * self.scale))
        for x in range(self.play_rect.x, self.play_rect.right + 1, grid_step):
            pygame.draw.line(surf, CARD_GRID, (x, self.play_rect.y), (x, self.play_rect.bottom), 1)
        for y in range(self.play_rect.y, self.play_rect.bottom + 1, grid_step):
            pygame.draw.line(surf, CARD_GRID, (self.play_rect.x, y), (self.play_rect.right, y), 1)
        surf.set_clip(clip)

        pygame.draw.rect(
            surf,
            CARD_BORDER,
            self.play_rect,
            max(2, int(self.scale * 2.2)),
            border_radius=self.card_radius,
        )

    def _draw_chip(self, surf, label, value, color, rect):
        pygame.draw.rect(surf, (14, 18, 28), rect, border_radius=rect.h // 2)
        pygame.draw.rect(surf, color, rect, 1, border_radius=rect.h // 2)
        label_text = self.font_tiny.render(label, True, MUTED)
        value_text = self.font_small.render(str(value), True, color)
        surf.blit(label_text, (rect.x + 12, rect.y + 6))
        surf.blit(value_text, (rect.x + 12, rect.bottom - value_text.get_height() - 7))

    def _draw_timer_badge(self, surf):
        time_left = max(0, int(math.ceil(self.sim.duration - self.sim.elapsed_seconds())))
        radius = max(34, int(self.w * 0.06))
        cx = self.w - self.frame_pad - radius
        cy = max(radius + 12, int(self.header_h * 0.34))
        badge = pygame.Surface((radius * 2 + 12, radius * 2 + 12), pygame.SRCALPHA)
        pygame.draw.circle(badge, (255, 255, 255, 30), (radius + 6, radius + 6), radius + 2)
        pygame.draw.circle(badge, (14, 18, 28, 220), (radius + 6, radius + 6), radius)
        pygame.draw.circle(badge, (255, 255, 255, 225), (radius + 6, radius + 6), radius, max(2, int(self.scale * 2)))
        surf.blit(badge, (cx - radius - 6, cy - radius - 6))

        time_text = self.font_big.render(str(time_left), True, WHITE)
        surf.blit(time_text, (cx - time_text.get_width() // 2, cy - time_text.get_height() // 2))

    def _draw_header(self, surf):
        healthy, infected, dead = self.sim.counts()
        chip_y = max(14, int(self.h * 0.03))
        chip_h = max(48, int(self.h * 0.05))
        chip_gap = max(8, int(self.w * 0.012))
        chip_w = int((self.w - self.frame_pad * 2 - chip_gap * 4 - int(self.w * 0.14)) / 4)
        chip_w = max(88, chip_w)
        timer_reserve = int(self.w * 0.13)

        x = self.frame_pad
        chip_specs = [
            ("HEALTHY", healthy, HEALTHY),
            ("INFECTED", infected, RED),
            ("DEAD", dead, (120, 120, 120)),
            ("IMMUNE", self.sim.config["immune_count"], GREEN),
        ]
        for label, value, color in chip_specs:
            rect = pygame.Rect(x, chip_y, chip_w, chip_h)
            self._draw_chip(surf, label, value, color, rect)
            x += chip_w + chip_gap
            if x + chip_w > self.w - self.frame_pad - timer_reserve:
                break

        self._draw_timer_badge(surf)

        brand = self.font_tiny.render("PATHOGEN TRIAL", True, RED)
        surf.blit(brand, ((self.w - brand.get_width()) // 2, chip_y + chip_h + 10))

        question = f"Can {self.sim.config['immune_count']} immune cells stop {self.disease}?"
        lines = self._wrap_text(question, self.font_big, self.w - self.frame_pad * 2)
        title_y = chip_y + chip_h + brand.get_height() + 16
        for idx, line in enumerate(lines[:2]):
            text = self.font_big.render(line, True, WHITE)
            surf.blit(text, ((self.w - text.get_width()) // 2, title_y + idx * (text.get_height() + 4)))

    def _draw_footer(self, surf):
        healthy, infected, dead = self.sim.counts()
        total = len(self.sim.cells)
        progress = (infected + dead) / total if total else 0

        bar_w = self.play_rect.w
        bar_h = max(10, int(12 * self.scale))
        bar_x = self.play_rect.x
        bar_y = self.play_rect.bottom + max(16, int(self.h * 0.018))
        pygame.draw.rect(surf, (25, 12, 14), (bar_x, bar_y, bar_w, bar_h), border_radius=bar_h // 2)
        pygame.draw.rect(
            surf,
            RED,
            (bar_x, bar_y, int(bar_w * progress), bar_h),
            border_radius=bar_h // 2,
        )

        label = self.font_tiny.render("INFECTION PRESSURE", True, MUTED)
        pct = self.font_tiny.render(f"{int(progress * 100)}%", True, RED)
        surf.blit(label, (bar_x, bar_y - label.get_height() - 5))
        surf.blit(pct, (bar_x + bar_w - pct.get_width(), bar_y - pct.get_height() - 5))

        footer_text = self.sim.config.get("plague_tagline", self.disease)
        lines = self._wrap_text(footer_text, self.font_small, self.play_rect.w)
        y = bar_y + bar_h + 14
        for line in lines[:2]:
            text = self.font_small.render(line, True, WHITE)
            surf.blit(text, ((self.w - text.get_width()) // 2, y))
            y += text.get_height() + 3

    def draw(self):
        surf = self.surface
        self._draw_background(surf)
        self._draw_arena_frame(surf)

        clip = surf.get_clip()
        surf.set_clip(self.play_rect)
        for cell in self.sim.cells:
            self._draw_cell(surf, cell)
        for ic in self.sim.immune_cells:
            self._draw_immune(surf, ic)
        surf.set_clip(clip)

        self._draw_header(surf)
        self._draw_footer(surf)
        return surf

    def _draw_cell(self, surf, cell):
        x = self._sx(cell.x)
        y = self._sy(cell.y)

        if cell.status == "dead":
            pygame.draw.circle(surf, DEAD, (x, y), max(1, int(self.cell_radius * 0.7)))
            m = max(2, self._s(3))
            pygame.draw.line(surf, (70, 70, 78), (x - m, y - m), (x + m, y + m), max(1, self._s(1)))
            pygame.draw.line(surf, (70, 70, 78), (x + m, y - m), (x - m, y + m), max(1, self._s(1)))
            return

        pulse_factor = 1 + 0.15 * math.sin(cell.pulse) if cell.status == "infected" else 1
        r = self.cell_radius * pulse_factor

        if cell.status == "healthy":
            self._glow(surf, x, y, int(r * 2.8), HEALTHY, 46)
            pygame.draw.circle(surf, HEALTHY, (x, y), max(1, int(r)))
            pygame.draw.circle(surf, (230, 246, 255), (int(x - r * 0.28), int(y - r * 0.28)), max(1, int(r * 0.25)))
            return

        glow_alpha = int(56 + 26 * math.sin(cell.pulse))
        edge = INFECTED_EDGE
        core = INFECTED_CORE
        spike = INFECTED_SPIKE
        glow = BG_GLOW
        if cell.cloaked:
            glow_alpha = int(glow_alpha * 0.55)
            edge = (146, 56, 56)
            core = (98, 38, 38)
            spike = (255, 182, 168)
            glow = (255, 220, 210)

        self._glow(surf, x, y, int(r * 3.2), glow, glow_alpha)
        pygame.draw.circle(surf, edge, (x, y), max(1, int(r)))
        pygame.draw.circle(surf, core, (x, y), max(1, int(r * 0.72)))

        spike_inner = r
        spike_outer = r + 4 * self.scale
        spike_w = max(1, int(self.scale))
        for s in range(8):
            angle = (s / 8) * math.tau + cell.pulse * 0.3
            x1 = x + math.cos(angle) * spike_inner
            y1 = y + math.sin(angle) * spike_inner
            x2 = x + math.cos(angle) * spike_outer
            y2 = y + math.sin(angle) * spike_outer
            pygame.draw.line(surf, spike, (x1, y1), (x2, y2), spike_w)

        if cell.cloaked:
            ring_r = int(r * 1.85)
            ring = pygame.Surface((ring_r * 2 + 4, ring_r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(
                ring,
                (255, 215, 205, 44),
                (ring_r + 2, ring_r + 2),
                ring_r,
                max(1, int(self.scale)),
            )
            surf.blit(ring, (x - ring_r - 2, y - ring_r - 2))

    def _draw_immune(self, surf, ic):
        x = self._sx(ic.x)
        y = self._sy(ic.y)
        r = max(1, int(self.immune_radius))
        self._glow(surf, x, y, r * 3, (110, 255, 170), 60)
        pygame.draw.circle(surf, IMMUNE, (x, y), r)

        ring_r = int(r + 4 * self.scale + 2 * self.scale * math.sin(ic.pulse))
        ring_alpha = int(120 + 90 * math.sin(ic.pulse))
        ring_surf = pygame.Surface((ring_r * 2 + 4, ring_r * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(
            ring_surf,
            (160, 255, 210, ring_alpha),
            (ring_r + 2, ring_r + 2),
            ring_r,
            max(1, int(1.5 * self.scale)),
        )
        surf.blit(ring_surf, (x - ring_r - 2, y - ring_r - 2))
        pygame.draw.circle(surf, WHITE, (int(x - r * 0.25), int(y - r * 0.25)), max(1, int(r * 0.2)))

        if ic.target is not None:
            tgt = self.sim.cells[ic.target]
            if tgt.status == "infected":
                self._dashed_line(surf, (x, y), (self._sx(tgt.x), self._sy(tgt.y)), (100, 255, 150, 72))

    def _dashed_line(self, surf, start, end, color):
        x1, y1 = start
        x2, y2 = end
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length == 0:
            return
        dash = max(3, int(6 * self.scale))
        gap = max(3, int(7 * self.scale))
        steps = int(length // (dash + gap))
        ux, uy = dx / length, dy / length
        line_surf = pygame.Surface((surf.get_width(), surf.get_height()), pygame.SRCALPHA)
        width = max(1, int(self.scale))
        for i in range(steps + 1):
            sx = x1 + ux * i * (dash + gap)
            sy = y1 + uy * i * (dash + gap)
            ex = sx + ux * dash
            ey = sy + uy * dash
            pygame.draw.line(line_surf, color, (sx, sy), (ex, ey), width)
        surf.blit(line_surf, (0, 0))

    def draw_intro(self, seconds_left):
        surf = self.surface
        self._draw_background(surf)

        label = self.font_tiny.render("SIMULATION BRIEF", True, RED)
        surf.blit(label, ((self.w - label.get_width()) // 2, max(20, int(self.h * 0.08))))

        question = f"Can {self.sim.config['immune_count']} immune cells stop {self.disease}?"
        lines = self._wrap_text(question, self.font_huge, self.w - self.frame_pad * 2)
        y = int(self.h * 0.15)
        for line in lines[:3]:
            text = self.font_huge.render(line, True, WHITE)
            surf.blit(text, ((self.w - text.get_width()) // 2, y))
            y += text.get_height() + 6

        tagline = self.sim.config.get("plague_tagline")
        if tagline:
            for line in self._wrap_text(tagline, self.font_small, self.w - self.frame_pad * 2):
                text = self.font_small.render(line, True, MUTED)
                surf.blit(text, ((self.w - text.get_width()) // 2, y + 8))
                y += text.get_height() + 4

        box_w = min(self.w - self.frame_pad * 2, int(self.w * 0.8))
        box_h = max(54, int(self.h * 0.065))
        box_x = (self.w - box_w) // 2
        box_y = int(self.h * 0.48)
        for idx, ability in enumerate(self.sim.config.get("plague_abilities", [])[:3]):
            rect = pygame.Rect(box_x, box_y + idx * (box_h + 14), box_w, box_h)
            pygame.draw.rect(surf, (12, 16, 26), rect, border_radius=16)
            pygame.draw.rect(surf, (72, 84, 98), rect, 1, border_radius=16)
            lines = self._wrap_text(ability, self.font_small, rect.w - 28)
            text_y = rect.y + (rect.h - len(lines) * self.font_small.get_height()) // 2
            for line in lines[:2]:
                text = self.font_small.render(line, True, WHITE)
                surf.blit(text, (rect.x + 14, text_y))
                text_y += self.font_small.get_height() + 2

        timer = self.font_big.render(f"STARTS IN {seconds_left:0.1f}s", True, WHITE)
        surf.blit(timer, ((self.w - timer.get_width()) // 2, int(self.h * 0.83)))
        return surf

    def draw_outro(self, outcome):
        surf = self.draw()
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        if outcome == "contained":
            overlay.fill((0, 30, 15, 208))
            title = "CONTAINED"
            color = GREEN
            sub = f"Immune system defeated {self.disease}"
        else:
            overlay.fill((30, 0, 0, 208))
            title = "PANDEMIC"
            color = RED
            sub = f"{self.disease} overran the body"
        surf.blit(overlay, (0, 0))

        title_text = self.font_huge.render(title, True, color)
        surf.blit(title_text, ((self.w - title_text.get_width()) // 2, self.h // 2 - title_text.get_height() - 16))

        sub_text = self.font_small.render(sub, True, WHITE)
        surf.blit(sub_text, ((self.w - sub_text.get_width()) // 2, self.h // 2 + 8))

        healthy, infected, dead = self.sim.counts()
        stats = self.font_small.render(
            f"Healthy {healthy} | Infected {infected} | Dead {dead} | {self.sim.elapsed_seconds():0.1f}s",
            True,
            MUTED,
        )
        surf.blit(stats, ((self.w - stats.get_width()) // 2, self.h // 2 + sub_text.get_height() + 22))
        return surf
