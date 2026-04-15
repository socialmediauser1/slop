import { useState, useEffect, useRef, useCallback } from "react";

const W = 480;
const H = 640;
const CELL_RADIUS = 7;
const IMMUNE_RADIUS = 10;

function randBetween(a, b) {
  return a + Math.random() * (b - a);
}

function dist(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

const DISEASES = ["COVID-19", "Influenza", "Ebola", "Plague", "HIV", "Smallpox", "Rabies", "Cholera"];

export default function InfectionSim() {
  const canvasRef = useRef(null);
  const stateRef = useRef(null);
  const rafRef = useRef(null);
  const [phase, setPhase] = useState("idle"); // idle | running | won | lost
  const [stats, setStats] = useState({ healthy: 0, infected: 0, dead: 0, immune: 0, time: 0 });
  const [disease, setDisease] = useState("COVID-19");
  const [config, setConfig] = useState({
    spreadRate: 0.012,
    immuneCount: 8,
    immuneSpeed: 1.4,
    killRate: 0.004,
    cellCount: 180,
  });

  const initState = useCallback(() => {
    const cells = [];
    for (let i = 0; i < config.cellCount; i++) {
      cells.push({
        id: i,
        x: randBetween(CELL_RADIUS + 10, W - CELL_RADIUS - 10),
        y: randBetween(CELL_RADIUS + 60, H - CELL_RADIUS - 80),
        vx: randBetween(-0.3, 0.3),
        vy: randBetween(-0.3, 0.3),
        status: "healthy", // healthy | infected | dead
        infectedTime: 0,
        pulse: Math.random() * Math.PI * 2,
      });
    }
    // Patient zero
    cells[0].x = W / 2;
    cells[0].y = H / 2;
    cells[0].status = "infected";
    cells[0].infectedTime = 0;

    const immuneCells = [];
    for (let i = 0; i < config.immuneCount; i++) {
      immuneCells.push({
        id: i,
        x: randBetween(20, W - 20),
        y: randBetween(60, H - 80),
        vx: randBetween(-config.immuneSpeed, config.immuneSpeed),
        vy: randBetween(-config.immuneSpeed, config.immuneSpeed),
        target: null,
        pulse: Math.random() * Math.PI * 2,
      });
    }

    stateRef.current = {
      cells,
      immuneCells,
      tick: 0,
      startTime: performance.now(),
    };
  }, [config]);

  const drawFrame = useCallback((ctx, state, t) => {
    // Background
    ctx.fillStyle = "#050A0F";
    ctx.fillRect(0, 0, W, H);

    // Grid lines subtle
    ctx.strokeStyle = "rgba(255,255,255,0.03)";
    ctx.lineWidth = 1;
    for (let x = 0; x < W; x += 40) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
    }
    for (let y = 0; y < H; y += 40) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    }

    const { cells, immuneCells } = state;

    // Draw cells
    cells.forEach(cell => {
      if (cell.status === "dead") {
        ctx.globalAlpha = 0.2;
        ctx.fillStyle = "#1a1a2e";
        ctx.beginPath();
        ctx.arc(cell.x, cell.y, CELL_RADIUS * 0.7, 0, Math.PI * 2);
        ctx.fill();
        // X mark
        ctx.strokeStyle = "#333";
        ctx.lineWidth = 1;
        ctx.globalAlpha = 0.3;
        ctx.beginPath();
        ctx.moveTo(cell.x - 3, cell.y - 3); ctx.lineTo(cell.x + 3, cell.y + 3);
        ctx.moveTo(cell.x + 3, cell.y - 3); ctx.lineTo(cell.x - 3, cell.y + 3);
        ctx.stroke();
        ctx.globalAlpha = 1;
        return;
      }

      cell.pulse += 0.05;
      const pulseFactor = cell.status === "infected" ? 1 + 0.15 * Math.sin(cell.pulse) : 1;
      const r = CELL_RADIUS * pulseFactor;

      if (cell.status === "healthy") {
        // Glow
        const grad = ctx.createRadialGradient(cell.x, cell.y, 0, cell.x, cell.y, r * 2.5);
        grad.addColorStop(0, "rgba(100, 220, 255, 0.15)");
        grad.addColorStop(1, "rgba(100, 220, 255, 0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(cell.x, cell.y, r * 2.5, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = "#64DCFF";
        ctx.beginPath();
        ctx.arc(cell.x, cell.y, r, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = "rgba(255,255,255,0.6)";
        ctx.beginPath();
        ctx.arc(cell.x - r * 0.3, cell.y - r * 0.3, r * 0.25, 0, Math.PI * 2);
        ctx.fill();
      } else {
        // Infected — red/orange pulsing
        const infGrad = ctx.createRadialGradient(cell.x, cell.y, 0, cell.x, cell.y, r * 3);
        infGrad.addColorStop(0, `rgba(255, 60, 40, ${0.2 + 0.1 * Math.sin(cell.pulse)})`);
        infGrad.addColorStop(1, "rgba(255, 60, 40, 0)");
        ctx.fillStyle = infGrad;
        ctx.beginPath();
        ctx.arc(cell.x, cell.y, r * 3, 0, Math.PI * 2);
        ctx.fill();

        const cGrad = ctx.createRadialGradient(cell.x - r * 0.2, cell.y - r * 0.2, 0, cell.x, cell.y, r);
        cGrad.addColorStop(0, "#FF6B35");
        cGrad.addColorStop(1, "#CC1010");
        ctx.fillStyle = cGrad;
        ctx.beginPath();
        ctx.arc(cell.x, cell.y, r, 0, Math.PI * 2);
        ctx.fill();

        // Spikes on infected
        ctx.strokeStyle = "#FF4020";
        ctx.lineWidth = 0.8;
        for (let s = 0; s < 8; s++) {
          const angle = (s / 8) * Math.PI * 2 + cell.pulse * 0.3;
          ctx.beginPath();
          ctx.moveTo(cell.x + Math.cos(angle) * r, cell.y + Math.sin(angle) * r);
          ctx.lineTo(cell.x + Math.cos(angle) * (r + 4), cell.y + Math.sin(angle) * (r + 4));
          ctx.stroke();
        }
      }
    });

    // Draw immune cells
    immuneCells.forEach(ic => {
      ic.pulse += 0.08;
      const r = IMMUNE_RADIUS;

      // Glow
      const iGrad = ctx.createRadialGradient(ic.x, ic.y, 0, ic.x, ic.y, r * 3);
      iGrad.addColorStop(0, "rgba(100, 255, 150, 0.2)");
      iGrad.addColorStop(1, "rgba(100, 255, 150, 0)");
      ctx.fillStyle = iGrad;
      ctx.beginPath();
      ctx.arc(ic.x, ic.y, r * 3, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "#2EFF7A";
      ctx.beginPath();
      ctx.arc(ic.x, ic.y, r, 0, Math.PI * 2);
      ctx.fill();

      // Shield ring
      ctx.strokeStyle = `rgba(150, 255, 200, ${0.4 + 0.3 * Math.sin(ic.pulse)})`;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(ic.x, ic.y, r + 4 + 2 * Math.sin(ic.pulse), 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = "rgba(255,255,255,0.7)";
      ctx.beginPath();
      ctx.arc(ic.x - r * 0.25, ic.y - r * 0.25, r * 0.2, 0, Math.PI * 2);
      ctx.fill();

      // Line to target
      if (ic.target !== null) {
        const tgt = cells[ic.target];
        if (tgt && tgt.status === "infected") {
          ctx.strokeStyle = "rgba(100, 255, 150, 0.2)";
          ctx.lineWidth = 1;
          ctx.setLineDash([3, 6]);
          ctx.beginPath();
          ctx.moveTo(ic.x, ic.y);
          ctx.lineTo(tgt.x, tgt.y);
          ctx.stroke();
          ctx.setLineDash([]);
        }
      }
    });

    // HUD
    const healthy = cells.filter(c => c.status === "healthy").length;
    const infected = cells.filter(c => c.status === "infected").length;
    const dead = cells.filter(c => c.status === "dead").length;
    const elapsed = ((performance.now() - state.startTime) / 1000).toFixed(1);

    // Top bar bg
    ctx.fillStyle = "rgba(0,0,0,0.7)";
    ctx.fillRect(0, 0, W, 55);

    ctx.font = "bold 13px 'Courier New'";
    ctx.textAlign = "left";

    ctx.fillStyle = "#64DCFF";
    ctx.fillText(`● HEALTHY  ${healthy}`, 12, 20);
    ctx.fillStyle = "#FF4020";
    ctx.fillText(`● INFECTED ${infected}`, 12, 38);
    ctx.fillStyle = "#666";
    ctx.fillText(`✕ DEAD     ${dead}`, 200, 20);
    ctx.fillStyle = "#2EFF7A";
    ctx.fillText(`◆ IMMUNE   ${config.immuneCount}`, 200, 38);

    ctx.fillStyle = "rgba(255,255,255,0.5)";
    ctx.textAlign = "right";
    ctx.fillText(`${elapsed}s`, W - 12, 20);

    // Disease name
    ctx.font = "bold 16px 'Courier New'";
    ctx.fillStyle = "#FF4020";
    ctx.textAlign = "center";
    ctx.fillText(disease.toUpperCase(), W / 2, H - 20);

    // Bottom bar
    ctx.fillStyle = "rgba(0,0,0,0.7)";
    ctx.fillRect(0, H - 40, W, 40);

    // Progress bar
    const infectedPct = (infected + dead) / cells.length;
    ctx.fillStyle = "#1a0a0a";
    ctx.fillRect(12, H - 30, W - 24, 12);
    const barGrad = ctx.createLinearGradient(12, 0, W - 24, 0);
    barGrad.addColorStop(0, "#FF4020");
    barGrad.addColorStop(1, "#FF0060");
    ctx.fillStyle = barGrad;
    ctx.fillRect(12, H - 30, (W - 24) * infectedPct, 12);

    return { healthy, infected, dead, elapsed };
  }, [config, disease]);

  const tick = useCallback(() => {
    const state = stateRef.current;
    if (!state) return;
    const { cells, immuneCells } = state;
    state.tick++;

    // Move healthy & infected cells
    cells.forEach(cell => {
      if (cell.status === "dead") return;
      cell.x += cell.vx;
      cell.y += cell.vy;
      // Bounce walls
      if (cell.x < CELL_RADIUS + 5 || cell.x > W - CELL_RADIUS - 5) cell.vx *= -1;
      if (cell.y < CELL_RADIUS + 55 || cell.y > H - CELL_RADIUS - 45) cell.vy *= -1;
      cell.x = Math.max(CELL_RADIUS + 5, Math.min(W - CELL_RADIUS - 5, cell.x));
      cell.y = Math.max(CELL_RADIUS + 55, Math.min(H - CELL_RADIUS - 45, cell.y));

      // Random direction change
      if (Math.random() < 0.01) {
        cell.vx += randBetween(-0.1, 0.1);
        cell.vy += randBetween(-0.1, 0.1);
        const spd = Math.hypot(cell.vx, cell.vy);
        if (spd > 1) { cell.vx /= spd; cell.vy /= spd; }
      }

      if (cell.status === "infected") {
        cell.infectedTime++;
        // Kill chance
        if (Math.random() < config.killRate) {
          cell.status = "dead";
          cell.vx = 0; cell.vy = 0;
          return;
        }
        // Spread to nearby healthy
        cells.forEach(other => {
          if (other.status === "healthy" && dist(cell, other) < CELL_RADIUS * 3.5) {
            if (Math.random() < config.spreadRate) {
              other.status = "infected";
              other.infectedTime = 0;
            }
          }
        });
      }
    });

    // Move immune cells — seek nearest infected
    immuneCells.forEach(ic => {
      // Find nearest infected target
      let nearest = null;
      let nearDist = Infinity;
      cells.forEach((cell, idx) => {
        if (cell.status === "infected") {
          const d = dist(ic, cell);
          if (d < nearDist) { nearDist = d; nearest = idx; }
        }
      });
      ic.target = nearest;

      if (nearest !== null) {
        const tgt = cells[nearest];
        const dx = tgt.x - ic.x;
        const dy = tgt.y - ic.y;
        const d = Math.hypot(dx, dy);
        if (d > 2) {
          ic.vx = (dx / d) * config.immuneSpeed;
          ic.vy = (dy / d) * config.immuneSpeed;
        }
        // Kill infected on contact
        if (d < CELL_RADIUS + IMMUNE_RADIUS + 2) {
          tgt.status = "dead";
          tgt.vx = 0; tgt.vy = 0;
        }
      } else {
        // Wander
        ic.vx += randBetween(-0.1, 0.1);
        ic.vy += randBetween(-0.1, 0.1);
        const spd = Math.hypot(ic.vx, ic.vy);
        if (spd > config.immuneSpeed) { ic.vx = (ic.vx / spd) * config.immuneSpeed; ic.vy = (ic.vy / spd) * config.immuneSpeed; }
      }

      ic.x += ic.vx;
      ic.y += ic.vy;
      if (ic.x < IMMUNE_RADIUS + 5 || ic.x > W - IMMUNE_RADIUS - 5) ic.vx *= -1;
      if (ic.y < IMMUNE_RADIUS + 55 || ic.y > H - IMMUNE_RADIUS - 45) ic.vy *= -1;
      ic.x = Math.max(IMMUNE_RADIUS + 5, Math.min(W - IMMUNE_RADIUS - 5, ic.x));
      ic.y = Math.max(IMMUNE_RADIUS + 55, Math.min(H - IMMUNE_RADIUS - 45, ic.y));
    });

    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const result = drawFrame(ctx, state, state.tick);

    const healthy = result.healthy;
    const infected = result.infected;
    const dead = result.dead;
    setStats({ healthy, infected, dead, immune: config.immuneCount, time: result.elapsed });

    // Win/lose
    if (infected === 0 && dead > 0) {
      setPhase("won");
      return;
    }
    if (healthy === 0 && infected > 0) {
      setPhase("lost");
      return;
    }

    rafRef.current = requestAnimationFrame(tick);
  }, [config, drawFrame]);

  const start = () => {
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    initState();
    setPhase("running");
  };

  useEffect(() => {
    if (phase === "running") {
      rafRef.current = requestAnimationFrame(tick);
    }
    return () => { if (rafRef.current) cancelAnimationFrame(rafRef.current); };
  }, [phase, tick]);

  // Draw idle screen
  useEffect(() => {
    if (phase === "idle") {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#050A0F";
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = "rgba(255,60,40,0.08)";
      ctx.beginPath();
      ctx.arc(W / 2, H / 2, 160, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "rgba(100,220,255,0.05)";
      for (let i = 0; i < 30; i++) {
        ctx.beginPath();
        ctx.arc(randBetween(20, W - 20), randBetween(60, H - 60), CELL_RADIUS, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.font = "bold 22px 'Courier New'";
      ctx.fillStyle = "#FF4020";
      ctx.textAlign = "center";
      ctx.fillText("INFECTION", W / 2, H / 2 - 10);
      ctx.font = "13px 'Courier New'";
      ctx.fillStyle = "rgba(255,255,255,0.4)";
      ctx.fillText("SIMULATION", W / 2, H / 2 + 15);
    }
  }, [phase]);

  return (
    <div style={{
      minHeight: "100vh",
      background: "#02060A",
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "flex-start",
      padding: "20px 12px",
      fontFamily: "'Courier New', monospace",
      color: "#fff",
    }}>
      <div style={{ marginBottom: 16, textAlign: "center" }}>
        <div style={{ fontSize: 11, letterSpacing: 4, color: "#FF4020", marginBottom: 4 }}>PATHOGEN SIMULATOR</div>
        <div style={{ fontSize: 22, fontWeight: "bold", letterSpacing: 2 }}>INFECTION</div>
      </div>

      {/* Canvas */}
      <div style={{ position: "relative", borderRadius: 12, overflow: "hidden", border: "1px solid rgba(255,60,40,0.3)", boxShadow: "0 0 40px rgba(255,60,40,0.15)" }}>
        <canvas ref={canvasRef} width={W} height={H} style={{ display: "block", maxWidth: "100%", maxHeight: "60vh" }} />

        {/* Overlay end screen */}
        {(phase === "won" || phase === "lost") && (
          <div style={{
            position: "absolute", inset: 0,
            background: phase === "won" ? "rgba(0,20,10,0.85)" : "rgba(20,0,0,0.85)",
            display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
          }}>
            <div style={{ fontSize: 32, fontWeight: "bold", color: phase === "won" ? "#2EFF7A" : "#FF4020", marginBottom: 8 }}>
              {phase === "won" ? "CONTAINED ✓" : "PANDEMIC ✗"}
            </div>
            <div style={{ fontSize: 13, color: "rgba(255,255,255,0.6)", marginBottom: 4 }}>
              {phase === "won" ? `Immune system defeated ${disease}` : `${disease} wiped out the body`}
            </div>
            <div style={{ fontSize: 12, color: "rgba(255,255,255,0.4)" }}>
              Dead: {stats.dead} / {config.cellCount} cells · {stats.time}s
            </div>
          </div>
        )}
      </div>

      {/* Controls */}
      <div style={{ marginTop: 16, width: "100%", maxWidth: W, display: "flex", flexDirection: "column", gap: 12 }}>

        {/* Disease selector */}
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {DISEASES.map(d => (
            <button key={d} onClick={() => setDisease(d)} style={{
              padding: "4px 10px", borderRadius: 20, border: `1px solid ${disease === d ? "#FF4020" : "rgba(255,255,255,0.15)"}`,
              background: disease === d ? "rgba(255,60,40,0.15)" : "transparent",
              color: disease === d ? "#FF4020" : "rgba(255,255,255,0.5)",
              fontSize: 11, cursor: "pointer", letterSpacing: 1,
            }}>{d}</button>
          ))}
        </div>

        {/* Sliders */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
          {[
            { key: "spreadRate", label: "SPREAD RATE", min: 0.002, max: 0.04, step: 0.002 },
            { key: "killRate", label: "LETHALITY", min: 0.001, max: 0.015, step: 0.001 },
            { key: "immuneCount", label: "IMMUNE CELLS", min: 2, max: 20, step: 1 },
            { key: "immuneSpeed", label: "IMMUNE SPEED", min: 0.5, max: 3, step: 0.1 },
          ].map(({ key, label, min, max, step }) => (
            <div key={key} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
              <div style={{ fontSize: 9, letterSpacing: 2, color: "rgba(255,255,255,0.4)" }}>{label}</div>
              <input type="range" min={min} max={max} step={step} value={config[key]}
                onChange={e => setConfig(prev => ({ ...prev, [key]: parseFloat(e.target.value) }))}
                style={{ accentColor: "#FF4020", width: "100%" }} />
              <div style={{ fontSize: 10, color: "#FF4020" }}>{config[key]}</div>
            </div>
          ))}
        </div>

        {/* Start button */}
        <button onClick={start} style={{
          padding: "14px 0",
          background: "linear-gradient(135deg, #CC1010, #FF4020)",
          border: "none", borderRadius: 8,
          color: "#fff", fontSize: 14, fontWeight: "bold",
          letterSpacing: 3, cursor: "pointer",
          boxShadow: "0 4px 20px rgba(255,60,40,0.4)",
        }}>
          {phase === "idle" ? "▶  START SIMULATION" : "↺  RESTART"}
        </button>

        {/* Legend */}
        <div style={{ display: "flex", gap: 16, justifyContent: "center", fontSize: 10, color: "rgba(255,255,255,0.4)", letterSpacing: 1 }}>
          <span style={{ color: "#64DCFF" }}>● HEALTHY</span>
          <span style={{ color: "#FF4020" }}>● INFECTED</span>
          <span style={{ color: "#2EFF7A" }}>● IMMUNE</span>
          <span style={{ color: "#444" }}>✕ DEAD</span>
        </div>
      </div>
    </div>
  );
}
