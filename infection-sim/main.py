"""Entry point — live simulation runner (no video export)."""

import argparse
import json
import os
import sys

import pygame

from plagues import normalize_config
from simulation import Simulation
from renderer import Renderer


CONFIG_DIR = os.path.join(os.path.dirname(__file__), "configs")
INTRO_SECONDS = 3
OUTRO_SECONDS = 2
DEFAULT_WINDOW_FILL = 0.94


def load_config(name):
    path = name if os.path.exists(name) else os.path.join(CONFIG_DIR, f"{name}.json")
    with open(path, "r", encoding="utf-8") as f:
        return normalize_config(json.load(f))


def list_configs():
    if not os.path.isdir(CONFIG_DIR):
        return []
    return sorted(f[:-5] for f in os.listdir(CONFIG_DIR) if f.endswith(".json"))


def _desktop_size():
    sizes = pygame.display.get_desktop_sizes()
    if sizes:
        return sizes[0]
    info = pygame.display.Info()
    return info.current_w, info.current_h


def _fit_window_to_display(render_width, render_height):
    screen_w, screen_h = _desktop_size()
    scale = min(
        (screen_w * DEFAULT_WINDOW_FILL) / render_width,
        (screen_h * DEFAULT_WINDOW_FILL) / render_height,
    )
    scale = max(0.1, scale)
    return int(render_width * scale), int(render_height * scale)


def run_simulation(config, headless=False, window_scale=None):
    pygame.init()
    pygame.font.init()

    sim = Simulation(config)
    config = sim.config
    renderer = None

    if headless:
        screen = None
        clock = pygame.time.Clock()
        renderer = Renderer(sim, config["disease"])
    else:
        rw, rh = config["resolution"]
        if window_scale is None:
            win_w, win_h = _fit_window_to_display(rw, rh)
        else:
            win_w = int(rw * window_scale)
            win_h = int(rh * window_scale)
        screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
        pygame.display.set_caption(f"Infection Sim — {config['disease']}")
        clock = pygame.time.Clock()
        renderer = Renderer(sim, config["disease"], win_w, win_h)

    fps = sim.fps
    intro_frames = int(INTRO_SECONDS * fps)
    outro_frames = int(OUTRO_SECONDS * fps)
    max_sim_frames = int(sim.duration * fps)

    def blit_and_flip(surf):
        if screen is None:
            return
        if surf.get_size() == screen.get_size():
            screen.blit(surf, (0, 0))
        else:
            scaled = pygame.transform.smoothscale(surf, screen.get_size())
            screen.blit(scaled, (0, 0))
        pygame.display.flip()

    running = True
    for frame in range(intro_frames):
        if not _pump_events():
            running = False
            break
        secs_left = max(0, INTRO_SECONDS - frame / fps)
        surf = renderer.draw_intro(secs_left)
        blit_and_flip(surf)
        clock.tick(fps)

    if running:
        print(f"[{config['disease']}] simulation started — "
              f"{config['cell_count']} cells, {config['immune_count']} immune")
        for frame in range(max_sim_frames):
            if not _pump_events():
                running = False
                break
            sim.update()
            surf = renderer.draw()
            blit_and_flip(surf)
            if sim.finished:
                break
            clock.tick(fps)

    outcome = sim.outcome or ("contained" if sim.counts()[1] == 0 else "pandemic")
    healthy, infected, dead = sim.counts()
    print(f"[{config['disease']}] outcome: {outcome.upper()} — "
          f"healthy={healthy} infected={infected} dead={dead} "
          f"time={sim.elapsed_seconds():0.1f}s")

    if running:
        for _ in range(outro_frames):
            if not _pump_events():
                break
            surf = renderer.draw_outro(outcome)
            blit_and_flip(surf)
            clock.tick(fps)

    if screen is not None:
        pygame.display.quit()
    return outcome


def _pump_events():
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q):
            return False
    return True


def main():
    parser = argparse.ArgumentParser(description="Infection simulation runner")
    parser.add_argument("--config", help="config name (without .json) or path")
    parser.add_argument("--batch", action="store_true", help="run all configs sequentially")
    parser.add_argument("--headless", action="store_true", help="run without opening a window")
    parser.add_argument("--scale", type=float, help="window scale factor; defaults to auto-fit")
    args = parser.parse_args()

    if args.batch:
        names = list_configs()
        if not names:
            print("No configs found in", CONFIG_DIR)
            sys.exit(1)
        print("Batch mode — configs:", ", ".join(names))
        for name in names:
            cfg = load_config(name)
            run_simulation(cfg, headless=args.headless, window_scale=args.scale)
        return

    if not args.config:
        available = ", ".join(list_configs()) or "(none)"
        print(f"Pass --config <name> or --batch. Available: {available}")
        sys.exit(1)

    cfg = load_config(args.config)
    run_simulation(cfg, headless=args.headless, window_scale=args.scale)


if __name__ == "__main__":
    main()
