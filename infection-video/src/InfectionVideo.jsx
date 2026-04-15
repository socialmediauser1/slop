import React, {useEffect, useMemo, useRef} from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import * as PIXI from 'pixi.js';
import {createSnapshot} from './sim';
import {PHONE_HEIGHT, PHONE_WIDTH, buildConfig} from './plagues';

const colors = {
  bg: 0x060910,
  grid: 0x121826,
  healthy: 0x64dcff,
  infected: 0xff4020,
  infectedCore: 0xff7f4f,
  immune: 0x2eff7a,
  dead: 0x2a2d3a,
  white: 0xffffff,
};

const makeGlow = (graphics, color, radius, alpha) => {
  for (let i = 4; i >= 1; i--) {
    graphics.circle(0, 0, radius * (i / 4)).fill({color, alpha: alpha * (i / 4) * 0.22});
  }
};

const PixiArena = ({plagueId, frame, width, height}) => {
  const containerRef = useRef(null);
  const appRef = useRef(null);
  const stageRef = useRef(null);

  const snapshot = useMemo(() => createSnapshot({plagueId, frame}), [plagueId, frame]);

  useEffect(() => {
    const host = containerRef.current;
    if (!host) {
      return undefined;
    }
    const app = new PIXI.Application();
    appRef.current = app;

    let mounted = true;
    app.init({
      width,
      height,
      backgroundAlpha: 0,
      antialias: true,
      resolution: 1,
    }).then(() => {
      if (!mounted) {
        return;
      }
      host.innerHTML = '';
      host.appendChild(app.canvas);
      app.canvas.style.width = `${width}px`;
      app.canvas.style.height = `${height}px`;
      app.stage.removeChildren();
      stageRef.current = app.stage;
    });

    return () => {
      mounted = false;
      app.destroy(true, {children: true});
    };
  }, [width, height]);

  useEffect(() => {
    const stage = stageRef.current;
    if (!stage) {
      return;
    }

    stage.removeChildren();
    const scale = width / snapshot.config.width;

    const arenaBg = new PIXI.Graphics();
    arenaBg.roundRect(0, 0, width, height, 34).fill({color: 0x0a0e18});
    stage.addChild(arenaBg);

    const grid = new PIXI.Graphics();
    grid.stroke({color: colors.grid, alpha: 0.55, width: 1});
    const step = Math.max(20, Math.floor(40 * scale));
    for (let x = 0; x <= width; x += step) {
      grid.moveTo(x, 0).lineTo(x, height);
    }
    for (let y = 0; y <= height; y += step) {
      grid.moveTo(0, y).lineTo(width, y);
    }
    stage.addChild(grid);

    for (const cell of snapshot.cells) {
      const x = cell.x * scale;
      const y = cell.y * scale;
      const radius = 7 * scale * (cell.status === 'infected' ? 1 + 0.15 * Math.sin(cell.pulse) : 1);
      const g = new PIXI.Graphics();

      if (cell.status === 'dead') {
        g.circle(x, y, radius * 0.7).fill({color: colors.dead, alpha: 0.85});
        g.moveTo(x - radius * 0.35, y - radius * 0.35).lineTo(x + radius * 0.35, y + radius * 0.35);
        g.moveTo(x + radius * 0.35, y - radius * 0.35).lineTo(x - radius * 0.35, y + radius * 0.35);
        g.stroke({color: 0x666a74, width: Math.max(1, scale)});
        stage.addChild(g);
        continue;
      }

      const glow = new PIXI.Graphics();
      const glowColor = cell.status === 'healthy' ? colors.healthy : cell.cloaked ? 0xffd0c0 : colors.infected;
      makeGlow(glow, glowColor, radius * (cell.status === 'healthy' ? 2.6 : 3.0), cell.status === 'healthy' ? 0.32 : 0.28);
      glow.x = x;
      glow.y = y;
      stage.addChild(glow);

      if (cell.status === 'healthy') {
        g.circle(x, y, radius).fill({color: colors.healthy});
        g.circle(x - radius * 0.28, y - radius * 0.28, radius * 0.24).fill({color: colors.white, alpha: 0.65});
      } else {
        const edge = cell.cloaked ? 0x9e5555 : colors.infected;
        const core = cell.cloaked ? 0x6e3838 : colors.infectedCore;
        g.circle(x, y, radius).fill({color: edge});
        g.circle(x, y, radius * 0.72).fill({color: core});
        for (let s = 0; s < 8; s++) {
          const angle = (s / 8) * Math.PI * 2 + cell.pulse * 0.3;
          g.moveTo(x + Math.cos(angle) * radius, y + Math.sin(angle) * radius);
          g.lineTo(x + Math.cos(angle) * (radius + 4 * scale), y + Math.sin(angle) * (radius + 4 * scale));
        }
        g.stroke({color: cell.cloaked ? 0xffc0b0 : colors.infected, width: Math.max(1, scale)});
      }
      stage.addChild(g);
    }

    for (const immune of snapshot.immuneCells) {
      const x = immune.x * scale;
      const y = immune.y * scale;
      const radius = 10 * scale;
      const glow = new PIXI.Graphics();
      makeGlow(glow, 0x7cffb0, radius * 3, 0.26);
      glow.x = x;
      glow.y = y;
      stage.addChild(glow);

      const g = new PIXI.Graphics();
      g.circle(x, y, radius).fill({color: colors.immune});
      g.circle(x - radius * 0.25, y - radius * 0.25, radius * 0.18).fill({color: colors.white, alpha: 0.75});
      g.circle(x, y, radius + 5 * scale + 1.8 * scale * Math.sin(immune.pulse)).stroke({
        color: 0xa8ffd2,
        alpha: 0.65,
        width: Math.max(1, 1.5 * scale),
      });
      stage.addChild(g);
    }
  }, [snapshot, width, height]);

  return <div ref={containerRef} style={{width, height, borderRadius: 34, overflow: 'hidden'}} />;
};

const StatChip = ({label, value, color}) => (
  <div
    style={{
      minWidth: 176,
      height: 108,
      borderRadius: 999,
      border: `1px solid ${color}`,
      background: 'rgba(10,14,24,0.92)',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      padding: '0 24px',
      boxSizing: 'border-box',
    }}
  >
    <div style={{fontSize: 24, letterSpacing: 2, color: '#A6AAB5'}}>{label}</div>
    <div style={{fontSize: 36, fontWeight: 700, color}}>{value}</div>
  </div>
);

export const InfectionVideo = ({plagueId = 'sporefall'}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const config = buildConfig(plagueId);
  const introFrames = fps * 3;
  const simFrame = Math.max(0, frame - introFrames);
  const snapshot = useMemo(() => createSnapshot({plagueId, frame: simFrame}), [plagueId, simFrame]);

  const arenaWidth = 930;
  const arenaHeight = 1654;
  const scaleIn = spring({frame, fps, config: {damping: 22, stiffness: 120}});
  const introOpacity = interpolate(frame, [0, introFrames - 20, introFrames], [1, 1, 0], {extrapolateRight: 'clamp'});
  const sceneOpacity = interpolate(frame, [0, introFrames - 12, introFrames + 10], [0, 0, 1], {extrapolateRight: 'clamp'});

  const timeLeft = Math.max(0, Math.ceil(config.durationSeconds - snapshot.elapsedSeconds));
  const infectionPressure = Math.round(((snapshot.counts.infected + snapshot.counts.dead) / config.cellCount) * 100);
  const title = `Can ${config.immuneCount} immune cells stop ${config.disease}?`;

  return (
    <AbsoluteFill
      style={{
        width: PHONE_WIDTH,
        height: PHONE_HEIGHT,
        background: 'radial-gradient(circle at 50% 24%, rgba(255,84,48,0.18), rgba(5,9,16,0.98) 42%)',
        color: 'white',
        fontFamily: '"SF Pro Display", "Inter", sans-serif',
      }}
    >
      <AbsoluteFill
        style={{
          backgroundImage:
            'linear-gradient(rgba(24,31,46,0.45) 1px, transparent 1px), linear-gradient(90deg, rgba(24,31,46,0.45) 1px, transparent 1px)',
          backgroundSize: '60px 60px',
          opacity: 0.35,
        }}
      />

      <div style={{opacity: sceneOpacity}}>
        <div style={{padding: '56px 58px 0'}}>
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start'}}>
            <div style={{display: 'flex', gap: 14}}>
              <StatChip label="HEALTHY" value={snapshot.counts.healthy} color="#64DCFF" />
              <StatChip label="INFECTED" value={snapshot.counts.infected} color="#FF4020" />
              <StatChip label="DEAD" value={snapshot.counts.dead} color="#9CA3AF" />
              <StatChip label="IMMUNE" value={config.immuneCount} color="#2EFF7A" />
            </div>
            <div
              style={{
                width: 142,
                height: 142,
                borderRadius: '50%',
                border: '4px solid rgba(255,255,255,0.96)',
                display: 'grid',
                placeItems: 'center',
                background: 'rgba(10,14,24,0.88)',
                boxShadow: '0 0 36px rgba(255,255,255,0.18)',
                fontSize: 64,
                fontWeight: 800,
              }}
            >
              {timeLeft}
            </div>
          </div>

          <div style={{marginTop: 24, textAlign: 'center'}}>
            <div style={{fontSize: 26, letterSpacing: 6, color: '#FF5B3D', fontWeight: 700}}>PATHOGEN TRIAL</div>
            <div style={{fontSize: 82, fontWeight: 800, lineHeight: 1.02, marginTop: 18}}>{title}</div>
            <div style={{fontSize: 28, color: '#B4BBC6', marginTop: 18}}>{config.plagueTagline}</div>
          </div>
        </div>

        <div
          style={{
            position: 'absolute',
            left: (PHONE_WIDTH - arenaWidth) / 2,
            top: 328,
            width: arenaWidth,
            height: arenaHeight,
            transform: `scale(${0.94 + scaleIn * 0.06})`,
          }}
        >
          <div
            style={{
              position: 'absolute',
              inset: -10,
              borderRadius: 44,
              boxShadow: '0 0 46px rgba(255,255,255,0.58)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 0,
              border: '4px solid rgba(255,255,255,0.98)',
              borderRadius: 34,
              boxSizing: 'border-box',
              boxShadow: '0 0 26px rgba(255,255,255,0.38)',
              overflow: 'hidden',
              background: '#0A0E18',
            }}
          >
            <PixiArena plagueId={plagueId} frame={simFrame} width={arenaWidth} height={arenaHeight} />
          </div>
        </div>

        <div style={{position: 'absolute', left: 75, right: 75, bottom: 132}}>
          <div style={{display: 'flex', justifyContent: 'space-between', marginBottom: 10, color: '#B5BBC6', fontSize: 24, letterSpacing: 2}}>
            <span>INFECTION PRESSURE</span>
            <span style={{color: '#FF4A32', fontWeight: 700}}>{infectionPressure}%</span>
          </div>
          <div style={{height: 18, borderRadius: 999, background: 'rgba(46,18,20,0.95)', overflow: 'hidden'}}>
            <div style={{height: '100%', width: `${infectionPressure}%`, background: 'linear-gradient(90deg, #FF4020, #FF0066)'}} />
          </div>
          <div style={{textAlign: 'center', marginTop: 22, fontSize: 30, color: 'white', fontWeight: 600}}>
            {config.plagueAbilities[0]}
          </div>
        </div>
      </div>

      <AbsoluteFill
        style={{
          opacity: introOpacity,
          justifyContent: 'center',
          alignItems: 'center',
          background: 'rgba(5,8,14,0.72)',
          padding: '0 88px',
          textAlign: 'center',
        }}
      >
        <div style={{fontSize: 30, letterSpacing: 6, color: '#FF5B3D', fontWeight: 700}}>SIMULATION BRIEF</div>
        <div style={{fontSize: 112, fontWeight: 800, lineHeight: 1.01, marginTop: 18}}>{title}</div>
        <div style={{fontSize: 34, color: '#B7BEC9', marginTop: 22}}>{config.plagueTagline}</div>
        <div style={{marginTop: 42, display: 'flex', flexDirection: 'column', gap: 18}}>
          {config.plagueAbilities.map((ability) => (
            <div
              key={ability}
              style={{
                borderRadius: 22,
                border: '1px solid rgba(255,255,255,0.18)',
                background: 'rgba(10,14,24,0.88)',
                padding: '24px 28px',
                fontSize: 30,
                fontWeight: 500,
              }}
            >
              {ability}
            </div>
          ))}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
