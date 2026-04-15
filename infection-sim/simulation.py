"""Pure simulation logic — cells, infection spread, immune AI. No rendering."""

import math
import random

from plagues import normalize_config


SIM_WIDTH = 540
SIM_HEIGHT = 960
CELL_RADIUS = 7
IMMUNE_RADIUS = 10
SPREAD_RADIUS = CELL_RADIUS * 3.5
DETECTION_RADIUS = 130
HUD_TOP = 20
HUD_BOTTOM = 20


class Cell:
    __slots__ = ("id", "x", "y", "vx", "vy", "status", "infected_time", "pulse", "cloaked")

    def __init__(self, cid, x, y, vx, vy):
        self.id = cid
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.status = "healthy"  # healthy | infected | dead
        self.infected_time = 0
        self.pulse = random.random() * math.tau
        self.cloaked = False


class ImmuneCell:
    __slots__ = ("id", "x", "y", "vx", "vy", "target", "pulse")

    def __init__(self, cid, x, y, vx, vy):
        self.id = cid
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.target = None
        self.pulse = random.random() * math.tau


class Simulation:
    """Runs in a fixed 540x960 phone-shaped physics space to keep dynamics stable.
    The renderer scales positions to the output resolution."""

    def __init__(self, config):
        self.config = normalize_config(config)
        self.render_width, self.render_height = self.config["resolution"]
        self.width = SIM_WIDTH
        self.height = SIM_HEIGHT
        self.cell_radius = CELL_RADIUS
        self.immune_radius = IMMUNE_RADIUS
        self.spread_radius = SPREAD_RADIUS
        self.hud_top = HUD_TOP
        self.hud_bottom = HUD_BOTTOM
        self.fps = self.config["fps"]
        self.duration = self.config["duration_seconds"]
        self.spread_rate = self.config["spread_rate"]
        self.kill_rate = self.config["kill_rate"]
        self.immune_speed = self.config["immune_speed"]
        self.detection_radius = self.config.get("detection_radius", DETECTION_RADIUS)
        self.plague_id = self.config.get("plague_id")
        self.plague_traits = dict(self.config.get("plague_traits", {}))
        self.tick_count = 0
        self.finished = False
        self.outcome = None  # "contained" | "pandemic" | "timeout"

        self.cells = []
        for i in range(self.config["cell_count"]):
            x = random.uniform(CELL_RADIUS + 10, self.width - CELL_RADIUS - 10)
            y = random.uniform(CELL_RADIUS + HUD_TOP + 5,
                               self.height - CELL_RADIUS - HUD_BOTTOM - 5)
            vx = random.uniform(-0.6, 0.6)
            vy = random.uniform(-0.6, 0.6)
            self.cells.append(Cell(i, x, y, vx, vy))

        # Patient zero in the middle
        self.cells[0].x = self.width / 2
        self.cells[0].y = self.height / 2
        self.cells[0].status = "infected"

        self.immune_cells = []
        for i in range(self.config["immune_count"]):
            x = random.uniform(20, self.width - 20)
            y = random.uniform(HUD_TOP + 10, self.height - HUD_BOTTOM - 10)
            vx = random.uniform(-self.immune_speed, self.immune_speed)
            vy = random.uniform(-self.immune_speed, self.immune_speed)
            self.immune_cells.append(ImmuneCell(i, x, y, vx, vy))

    def _infect_cell(self, cell):
        if cell.status != "healthy":
            return False
        cell.status = "infected"
        cell.infected_time = 0
        cell.cloaked = False
        return True

    def _kill_cell(self, cell):
        if cell.status == "dead":
            return
        was_infected = cell.status == "infected"
        cell.status = "dead"
        cell.vx = 0
        cell.vy = 0
        cell.cloaked = False
        if was_infected and self.plague_id == "sporefall":
            self._trigger_death_burst(cell)

    def _trigger_death_burst(self, origin):
        radius = self.plague_traits.get("death_burst_radius", 0)
        chance = self.plague_traits.get("death_burst_chance", 0)
        if radius <= 0 or chance <= 0:
            return
        radius_sq = radius * radius
        for other in self.cells:
            if other.status != "healthy":
                continue
            dx = other.x - origin.x
            dy = other.y - origin.y
            if dx * dx + dy * dy <= radius_sq and random.random() < chance:
                self._infect_cell(other)

    def _is_cloaked(self, cell):
        if self.plague_id != "phantom_fever":
            return False
        cycle = max(1, int(self.plague_traits.get("cloak_cycle", 1)))
        duration = max(0, int(self.plague_traits.get("cloak_duration", 0)))
        if cell.infected_time < 30:
            return False
        return cell.infected_time % cycle < duration

    def _nearest_healthy(self, origin, radius):
        nearest = None
        near_dist_sq = radius * radius
        for cell in self.cells:
            if cell.status != "healthy":
                continue
            dx = cell.x - origin.x
            dy = cell.y - origin.y
            d2 = dx * dx + dy * dy
            if d2 < near_dist_sq:
                near_dist_sq = d2
                nearest = cell
        return nearest

    def _pack_count(self, origin, radius):
        count = 0
        radius_sq = radius * radius
        for other in self.cells:
            if other is origin or other.status != "infected":
                continue
            dx = other.x - origin.x
            dy = other.y - origin.y
            if dx * dx + dy * dy < radius_sq:
                count += 1
        return count

    def _apply_infected_ability(self, cell):
        if self.plague_id == "phantom_fever":
            cell.cloaked = self._is_cloaked(cell)
            if cell.cloaked:
                boost = self.plague_traits.get("cloak_speed_boost", 1.0)
                speed = math.hypot(cell.vx, cell.vy)
                if speed > 0:
                    cell.vx = cell.vx / speed * min(1.8, speed * boost)
                    cell.vy = cell.vy / speed * min(1.8, speed * boost)
            return

        cell.cloaked = False
        if self.plague_id != "howl_pox":
            return

        hunt_radius = self.plague_traits.get("hunt_radius", 0)
        target = self._nearest_healthy(cell, hunt_radius)
        if target is None:
            return

        dx = target.x - cell.x
        dy = target.y - cell.y
        dist = math.hypot(dx, dy)
        if dist <= 0:
            return

        pack_radius = self.plague_traits.get("pack_radius", 0)
        pack_bonus = self.plague_traits.get("pack_speed_bonus", 0)
        pack_count = self._pack_count(cell, pack_radius)
        speed = self.plague_traits.get("hunt_speed", 1.0) + pack_count * pack_bonus
        cell.vx = dx / dist * speed
        cell.vy = dy / dist * speed

    def counts(self):
        healthy = infected = dead = 0
        for c in self.cells:
            if c.status == "healthy":
                healthy += 1
            elif c.status == "infected":
                infected += 1
            else:
                dead += 1
        return healthy, infected, dead

    def elapsed_seconds(self):
        return self.tick_count / self.fps

    def update(self):
        if self.finished:
            return

        self.tick_count += 1
        w, h = self.width, self.height
        cr = self.cell_radius
        ir = self.immune_radius
        sr2 = self.spread_radius * self.spread_radius
        top_bound = self.hud_top + 5
        bot_bound = h - self.hud_bottom - 5
        jitter = 0.15
        max_speed = 1.4

        # Move and infect
        for cell in self.cells:
            if cell.status == "dead":
                continue

            if cell.status == "infected":
                cell.infected_time += 1
                self._apply_infected_ability(cell)

            cell.x += cell.vx
            cell.y += cell.vy
            cell.pulse += 0.05

            if cell.x < cr + 5 or cell.x > w - cr - 5:
                cell.vx *= -1
            if cell.y < top_bound or cell.y > bot_bound:
                cell.vy *= -1
            cell.x = max(cr + 5, min(w - cr - 5, cell.x))
            cell.y = max(top_bound, min(bot_bound, cell.y))

            if random.random() < 0.01:
                cell.vx += random.uniform(-jitter, jitter)
                cell.vy += random.uniform(-jitter, jitter)
                spd = math.hypot(cell.vx, cell.vy)
                if spd > max_speed:
                    cell.vx = cell.vx / spd * max_speed
                    cell.vy = cell.vy / spd * max_speed

            if cell.status == "infected":
                if random.random() < self.kill_rate:
                    self._kill_cell(cell)
                    continue

                for other in self.cells:
                    if other.status != "healthy":
                        continue
                    dx = cell.x - other.x
                    dy = cell.y - other.y
                    if dx * dx + dy * dy < sr2:
                        if random.random() < self.spread_rate:
                            self._infect_cell(other)

        # Immune AI — only chase infected cells within detection radius.
        contact_dist = cr + ir + 2
        det2 = self.detection_radius * self.detection_radius
        for ic in self.immune_cells:
            ic.pulse += 0.08
            nearest = None
            near_dist_sq = det2
            for idx, cell in enumerate(self.cells):
                if cell.status != "infected":
                    continue
                dx = cell.x - ic.x
                dy = cell.y - ic.y
                d2 = dx * dx + dy * dy
                if cell.cloaked:
                    reveal_radius = self.plague_traits.get("cloak_reveal_radius", 0)
                    if d2 > reveal_radius * reveal_radius:
                        continue
                if d2 < near_dist_sq:
                    near_dist_sq = d2
                    nearest = idx
            ic.target = nearest

            if nearest is not None:
                tgt = self.cells[nearest]
                dx = tgt.x - ic.x
                dy = tgt.y - ic.y
                d = math.hypot(dx, dy)
                if d > 2:
                    ic.vx = (dx / d) * self.immune_speed
                    ic.vy = (dy / d) * self.immune_speed
                if d < contact_dist:
                    self._kill_cell(tgt)
            else:
                ic.vx += random.uniform(-jitter, jitter)
                ic.vy += random.uniform(-jitter, jitter)
                spd = math.hypot(ic.vx, ic.vy)
                if spd > self.immune_speed:
                    ic.vx = (ic.vx / spd) * self.immune_speed
                    ic.vy = (ic.vy / spd) * self.immune_speed

            ic.x += ic.vx
            ic.y += ic.vy
            if ic.x < ir + 5 or ic.x > w - ir - 5:
                ic.vx *= -1
            if ic.y < self.hud_top + 10 or ic.y > h - self.hud_bottom - 10:
                ic.vy *= -1
            ic.x = max(ir + 5, min(w - ir - 5, ic.x))
            ic.y = max(self.hud_top + 10, min(h - self.hud_bottom - 10, ic.y))

        healthy, infected, dead = self.counts()
        if infected == 0 and dead > 0:
            self.finished = True
            self.outcome = "contained"
        elif healthy == 0 and infected > 0:
            self.finished = True
            self.outcome = "pandemic"
        elif self.elapsed_seconds() >= self.duration:
            self.finished = True
            self.outcome = "contained" if infected == 0 else "pandemic"
