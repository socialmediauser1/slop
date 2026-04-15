import {buildConfig} from './plagues';

const CELL_RADIUS = 7;
const IMMUNE_RADIUS = 10;
const SPREAD_RADIUS = CELL_RADIUS * 3.5;
const DETECTION_RADIUS = 130;
const TOP_BOUND = 20;
const BOTTOM_BOUND = 20;

const mulberry32 = (seed) => {
  let t = seed >>> 0;
  return () => {
    t += 0x6d2b79f5;
    let r = Math.imul(t ^ (t >>> 15), 1 | t);
    r ^= r + Math.imul(r ^ (r >>> 7), 61 | r);
    return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
  };
};

const between = (random, min, max) => min + random() * (max - min);

export const createSnapshot = ({plagueId, frame}) => {
  const config = buildConfig(plagueId);
  const random = mulberry32(1337);
  const cells = [];
  const immuneCells = [];

  for (let i = 0; i < config.cellCount; i++) {
    cells.push({
      id: i,
      x: between(random, CELL_RADIUS + 10, config.width - CELL_RADIUS - 10),
      y: between(random, CELL_RADIUS + TOP_BOUND + 5, config.height - CELL_RADIUS - BOTTOM_BOUND - 5),
      vx: between(random, -0.6, 0.6),
      vy: between(random, -0.6, 0.6),
      status: 'healthy',
      infectedTime: 0,
      pulse: random() * Math.PI * 2,
      cloaked: false,
    });
  }

  cells[0].x = config.width / 2;
  cells[0].y = config.height / 2;
  cells[0].status = 'infected';

  for (let i = 0; i < config.immuneCount; i++) {
    immuneCells.push({
      id: i,
      x: between(random, 20, config.width - 20),
      y: between(random, TOP_BOUND + 20, config.height - BOTTOM_BOUND - 20),
      vx: between(random, -config.immuneSpeed, config.immuneSpeed),
      vy: between(random, -config.immuneSpeed, config.immuneSpeed),
      target: null,
      pulse: random() * Math.PI * 2,
    });
  }

  const infectCell = (cell) => {
    if (cell.status !== 'healthy') {
      return false;
    }
    cell.status = 'infected';
    cell.infectedTime = 0;
    cell.cloaked = false;
    return true;
  };

  const triggerDeathBurst = (origin) => {
    const radius = config.plagueTraits.deathBurstRadius ?? 0;
    const chance = config.plagueTraits.deathBurstChance ?? 0;
    const radiusSq = radius * radius;
    if (radius <= 0 || chance <= 0) {
      return;
    }
    for (const other of cells) {
      if (other.status !== 'healthy') {
        continue;
      }
      const dx = other.x - origin.x;
      const dy = other.y - origin.y;
      if (dx * dx + dy * dy <= radiusSq && random() < chance) {
        infectCell(other);
      }
    }
  };

  const killCell = (cell) => {
    if (cell.status === 'dead') {
      return;
    }
    const wasInfected = cell.status === 'infected';
    cell.status = 'dead';
    cell.vx = 0;
    cell.vy = 0;
    cell.cloaked = false;
    if (wasInfected && config.plagueId === 'sporefall') {
      triggerDeathBurst(cell);
    }
  };

  const nearestHealthy = (origin, radius) => {
    let nearest = null;
    let best = radius * radius;
    for (const cell of cells) {
      if (cell.status !== 'healthy') {
        continue;
      }
      const dx = cell.x - origin.x;
      const dy = cell.y - origin.y;
      const d2 = dx * dx + dy * dy;
      if (d2 < best) {
        best = d2;
        nearest = cell;
      }
    }
    return nearest;
  };

  const packCount = (origin, radius) => {
    const radiusSq = radius * radius;
    let count = 0;
    for (const other of cells) {
      if (other === origin || other.status !== 'infected') {
        continue;
      }
      const dx = other.x - origin.x;
      const dy = other.y - origin.y;
      if (dx * dx + dy * dy < radiusSq) {
        count++;
      }
    }
    return count;
  };

  const isCloaked = (cell) => {
    if (config.plagueId !== 'phantom_fever') {
      return false;
    }
    const cycle = config.plagueTraits.cloakCycle ?? 1;
    const duration = config.plagueTraits.cloakDuration ?? 0;
    if (cell.infectedTime < 30) {
      return false;
    }
    return cell.infectedTime % cycle < duration;
  };

  const applyInfectedAbility = (cell) => {
    if (config.plagueId === 'phantom_fever') {
      cell.cloaked = isCloaked(cell);
      if (cell.cloaked) {
        const boost = config.plagueTraits.cloakSpeedBoost ?? 1;
        const speed = Math.hypot(cell.vx, cell.vy);
        if (speed > 0) {
          const next = Math.min(1.8, speed * boost);
          cell.vx = (cell.vx / speed) * next;
          cell.vy = (cell.vy / speed) * next;
        }
      }
      return;
    }

    cell.cloaked = false;
    if (config.plagueId !== 'howl_pox') {
      return;
    }

    const target = nearestHealthy(cell, config.plagueTraits.huntRadius ?? 0);
    if (!target) {
      return;
    }
    const dx = target.x - cell.x;
    const dy = target.y - cell.y;
    const dist = Math.hypot(dx, dy);
    if (dist <= 0) {
      return;
    }
    const bonus = packCount(cell, config.plagueTraits.packRadius ?? 0) * (config.plagueTraits.packSpeedBonus ?? 0);
    const speed = (config.plagueTraits.huntSpeed ?? 1.0) + bonus;
    cell.vx = (dx / dist) * speed;
    cell.vy = (dy / dist) * speed;
  };

  for (let tick = 0; tick < frame; tick++) {
    const maxSpeed = 1.4;
    const contactDist = CELL_RADIUS + IMMUNE_RADIUS + 2;
    const det2 = DETECTION_RADIUS * DETECTION_RADIUS;

    for (const cell of cells) {
      if (cell.status === 'dead') {
        continue;
      }

      if (cell.status === 'infected') {
        cell.infectedTime++;
        applyInfectedAbility(cell);
      }

      cell.x += cell.vx;
      cell.y += cell.vy;
      cell.pulse += 0.05;

      if (cell.x < CELL_RADIUS + 5 || cell.x > config.width - CELL_RADIUS - 5) {
        cell.vx *= -1;
      }
      if (cell.y < TOP_BOUND + 5 || cell.y > config.height - BOTTOM_BOUND - 5) {
        cell.vy *= -1;
      }

      cell.x = Math.max(CELL_RADIUS + 5, Math.min(config.width - CELL_RADIUS - 5, cell.x));
      cell.y = Math.max(TOP_BOUND + 5, Math.min(config.height - BOTTOM_BOUND - 5, cell.y));

      if (random() < 0.01) {
        cell.vx += between(random, -0.15, 0.15);
        cell.vy += between(random, -0.15, 0.15);
        const speed = Math.hypot(cell.vx, cell.vy);
        if (speed > maxSpeed) {
          cell.vx = (cell.vx / speed) * maxSpeed;
          cell.vy = (cell.vy / speed) * maxSpeed;
        }
      }

      if (cell.status === 'infected') {
        if (random() < config.killRate) {
          killCell(cell);
          continue;
        }

        for (const other of cells) {
          if (other.status !== 'healthy') {
            continue;
          }
          const dx = cell.x - other.x;
          const dy = cell.y - other.y;
          if (dx * dx + dy * dy < SPREAD_RADIUS * SPREAD_RADIUS && random() < config.spreadRate) {
            infectCell(other);
          }
        }
      }
    }

    for (const immune of immuneCells) {
      immune.pulse += 0.08;
      let nearest = null;
      let best = det2;

      for (let idx = 0; idx < cells.length; idx++) {
        const cell = cells[idx];
        if (cell.status !== 'infected') {
          continue;
        }
        const dx = cell.x - immune.x;
        const dy = cell.y - immune.y;
        const d2 = dx * dx + dy * dy;
        if (cell.cloaked) {
          const reveal = config.plagueTraits.cloakRevealRadius ?? 0;
          if (d2 > reveal * reveal) {
            continue;
          }
        }
        if (d2 < best) {
          best = d2;
          nearest = idx;
        }
      }

      immune.target = nearest;
      if (nearest !== null) {
        const target = cells[nearest];
        const dx = target.x - immune.x;
        const dy = target.y - immune.y;
        const dist = Math.hypot(dx, dy);
        if (dist > 2) {
          immune.vx = (dx / dist) * config.immuneSpeed;
          immune.vy = (dy / dist) * config.immuneSpeed;
        }
        if (dist < contactDist) {
          killCell(target);
        }
      } else {
        immune.vx += between(random, -0.15, 0.15);
        immune.vy += between(random, -0.15, 0.15);
        const speed = Math.hypot(immune.vx, immune.vy);
        if (speed > config.immuneSpeed) {
          immune.vx = (immune.vx / speed) * config.immuneSpeed;
          immune.vy = (immune.vy / speed) * config.immuneSpeed;
        }
      }

      immune.x += immune.vx;
      immune.y += immune.vy;
      if (immune.x < IMMUNE_RADIUS + 5 || immune.x > config.width - IMMUNE_RADIUS - 5) {
        immune.vx *= -1;
      }
      if (immune.y < TOP_BOUND + 10 || immune.y > config.height - BOTTOM_BOUND - 10) {
        immune.vy *= -1;
      }

      immune.x = Math.max(IMMUNE_RADIUS + 5, Math.min(config.width - IMMUNE_RADIUS - 5, immune.x));
      immune.y = Math.max(TOP_BOUND + 10, Math.min(config.height - BOTTOM_BOUND - 10, immune.y));
    }
  }

  const healthy = cells.filter((cell) => cell.status === 'healthy').length;
  const infected = cells.filter((cell) => cell.status === 'infected').length;
  const dead = cells.filter((cell) => cell.status === 'dead').length;
  const elapsedSeconds = frame / config.fps;
  const outcome = infected === 0 ? 'contained' : healthy === 0 ? 'pandemic' : null;

  return {config, cells, immuneCells, counts: {healthy, infected, dead}, elapsedSeconds, outcome};
};
