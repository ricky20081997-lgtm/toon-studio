import React from "react";
import * as THREE from "three";
import { useCurrentFrame } from "remotion";
import { Assembly, Part, ball, box, cyl, geo } from "../../src/kit/toon";
import { concreteTex, grassTex, paintTex } from "../../src/kit/paint";
import { rng } from "../../src/kit/timeline";
import { blend, Person, POSES, walk, type Pose } from "../../src/kit/character";

type V3 = [number, number, number];
/** Farmland seen from very high up: a patchwork of muted fields, tree clumps and a lake, tiled every 4 m. */
const TILE = 4;
const fieldsTex = () => paintTex("gg:fields", 1024, 1024, (g, r) => {
  // uneven farms: split the tile again and again, so no two fields match and no grid shows
  const tones = ["#a3bd74", "#98b46b", "#b6b878", "#a9bd7d", "#c2b680", "#91ab66", "#adc184"];
  const split = (x: number, y: number, w: number, h: number, n: number) => {
    if (n === 0 || Math.min(w, h) < 74) {
      g.fillStyle = tones[Math.floor(r() * tones.length)]; g.fillRect(x, y, w, h);
      g.strokeStyle = "rgba(92,104,58,0.55)"; g.lineWidth = 3; g.strokeRect(x, y, w, h); return;
    }
    const c = 0.32 + r() * 0.36;
    if (w > h) { split(x, y, w * c, h, n - 1); split(x + w * c, y, w * (1 - c), h, n - 1); } else { split(x, y, w, h * c, n - 1); split(x, y + h * c, w, h * (1 - c), n - 1); }
  };
  split(0, 0, 1024, 1024, 7);
  g.lineJoin = "round"; g.strokeStyle = "#7fb0c8"; g.lineWidth = 15; g.beginPath(); g.moveTo(0, 620); g.bezierCurveTo(260, 480, 420, 760, 640, 640); g.bezierCurveTo(800, 560, 900, 700, 1024, 620); g.stroke();
  g.fillStyle = "#7fb0c8"; g.beginPath(); g.ellipse(690, 330, 112, 58, 0.5, 0, 7); g.fill(); g.beginPath(); g.ellipse(745, 372, 70, 46, 1.2, 0, 7); g.fill();
  for (let k = 0; k < 9; k++) { const cx = 80 + r() * 860, cy = 80 + r() * 860; for (let q = 0; q < 9; q++) { g.fillStyle = q % 2 ? "#6f9150" : "#789a58"; g.beginPath(); g.arc(cx + (r() - 0.5) * 90, cy + (r() - 0.5) * 60, 9 + r() * 10, 0, 7); g.fill(); } }
}, 5, [40, 40]);

const PUFF: [number, number, number, number][] = [[0, 0, 0, 0.3], [0.3, -0.04, 0.04, 0.23], [-0.32, -0.03, 0.02, 0.24], [0.12, 0.16, -0.03, 0.22], [-0.14, 0.13, 0.05, 0.2], [0.52, -0.09, 0, 0.14], [-0.53, -0.09, 0, 0.15]];
const Cloud: React.FC<{ p: V3; s: number }> = ({ p, s }) => (
  <group position={p} scale={[s * 1.25, s * 0.8, s]}>
    {PUFF.map(([x, y, z, r], k) => <Part key={k} geom={ball(r, 22)} color="#fbf7ee" position={[x, y, z]} cast={false} />)}
  </group>
);
const r0 = rng(11);
const CLOUDS = Array.from({ length: 22 }, (_, k) => {
  const near = k % 3 === 0;
  return { x: r0() * 24, y: near ? -2.6 - r0() * 1.6 : -3 + r0() * 3.6, z: near ? -1.5 + r0() * 6 : (k % 2 ? -1 : 1) * (4.5 + r0() * 7), s: 0.7 + r0() * 1.1 };
});

/** High sky. run: metres flown (the world slides back past a jet that stays near the origin); ground: its height. */
export const Sky: React.FC<{ run: number; ground: number }> = ({ run, ground }) => (
  <group>
    <group position={[-(run * 0.6 % TILE), ground, 0]}>
      <Part geom={geo("fields", () => new THREE.PlaneGeometry(TILE * 40, TILE * 40).rotateX(-Math.PI / 2))} color="#ffffff" map={fieldsTex()} cast={false} />
    </group>
    {CLOUDS.map((c, k) => {
      const x = ((((c.x - run) % 24) + 24) % 24) - 12;
      const edge = Math.min(1, (12 - Math.abs(x)) / 2.5);
      return <Cloud key={k} p={[x, 0.9 + c.y, c.z]} s={c.s * Math.max(0.01, edge)} />;
    })}
  </group>
);

const Tree: React.FC<{ p: V3; s: number }> = ({ p, s }) => (
  <group position={p} scale={s}>
    <Part geom={cyl(0.03, 0.04, 0.2, 8)} color="woodDark" position={[0, 0.1, 0]} />
    <Part geom={ball(0.17, 14)} color="#6d9a4a" position={[0, 0.31, 0]} /><Part geom={ball(0.12, 14)} color="#7dab56" position={[0.09, 0.24, 0.06]} />
  </group>
);
const Hangar: React.FC<{ p: V3; color: string }> = ({ p, color }) => (
  <group position={p}>
    <Part geom={geo("hangar", () => new THREE.CylinderGeometry(0.42, 0.42, 1, 24, 1, false, -Math.PI / 2, Math.PI).rotateX(-Math.PI / 2))} color={color} side={THREE.DoubleSide} />
    <Part geom={box(0.5, 0.27, 0.02)} color="#6d747c" position={[0, 0.135, 0.505]} />
    <Part geom={box(0.012, 0.27, 0.025)} color="#4a4f57" position={[0, 0.135, 0.508]} />
  </group>
);

const runwayTex = () => paintTex("gg:runway", 1024, 256, (g, r) => {
  g.fillStyle = "#a9a59c"; g.fillRect(0, 0, 1024, 256);
  for (let k = 0; k < 60; k++) { g.fillStyle = r() > 0.5 ? "rgba(80,74,66,0.10)" : "rgba(255,250,235,0.12)"; g.fillRect(r() * 1024, r() * 256, 30 + r() * 120, 3 + r() * 5); }
  g.strokeStyle = "rgba(80,72,60,0.45)"; g.lineWidth = 3; for (let k = 0; k < 4; k++) { g.beginPath(); g.moveTo(k * 256, 0); g.lineTo(k * 256, 256); g.stroke(); }
  g.fillStyle = "#f4efe2"; g.fillRect(0, 10, 1024, 7); g.fillRect(0, 239, 1024, 7);
  for (let k = 0; k < 2; k++) g.fillRect(90 + k * 512, 121, 300, 14);
}, 3, [15, 1]);
const checks = () => paintTex("gg:checks", 512, 64, (g) => { for (let i = 0; i < 16; i++) for (let j = 0; j < 2; j++) { g.fillStyle = (i + j) % 2 ? "#f6f1e4" : "#3d3a3c"; g.fillRect(i * 32, j * 32, 32, 32); } });

export const RUN_W = 0.96;
/** Go-kart, base on the ground, 0.11 m long, nose toward +X. */
export const Kart: React.FC<{ color: string }> = ({ color }) => (
  <group>
    <Part geom={box(0.1, 0.014, 0.036)} color={color} position={[0, 0.018, 0]} /><Part geom={box(0.018, 0.03, 0.03)} color="#4a4442" position={[-0.022, 0.038, 0]} />
    <Part geom={box(0.022, 0.012, 0.05)} color={color} position={[0.046, 0.022, 0]} />
    {[[0.032, 1], [0.032, -1], [-0.036, 1], [-0.036, -1]].map(([x, s], k) => <Part key={k} geom={cyl(0.013, 0.013, 0.014, 16)} color="#4a4442" rotation={[Math.PI / 2, 0, 0]} position={[x, 0.013, s * 0.028]} />)}
  </group>
);

/** The old air base: grass, one long runway along X, hangars and trees. race 0..1 brings in the racetrack things. */
export const Field: React.FC<{ y: number; x?: number; race?: number }> = ({ y, x = 0, race = 0 }) => {
  const r = rng(29);
  return (
    <group position={[x, y, 0]}>
      <Part geom={geo("lawn", () => new THREE.PlaneGeometry(120, 120).rotateX(-Math.PI / 2))} color="#ffffff" map={bigGrass()} position={[0, -0.012, 0]} cast={false} />
      <Part geom={geo("strip", () => new THREE.PlaneGeometry(30, RUN_W).rotateX(-Math.PI / 2))} color="#ffffff" map={runwayTex()} position={[3, 0, 0]} cast={false} tag={{ id: "runway" }} />
      {[0, 1, 2].map((k) => <Hangar key={k} p={[0.4 + k * 1.15, -0.012, -2.5]} color={["#c9b08a", "#b9c0c4", "#c9b08a"][k]} />)}
      {Array.from({ length: 26 }, (_, k) => { const s = k % 2 ? 1 : -1; return <Tree key={k} p={[-9 + r() * 22, -0.012, s * (3.6 + r() * 3.5)]} s={0.9 + r() * 0.8} />; })}
      {race > 0.01 ? (
        <group>
          {Array.from({ length: 12 }, (_, k) => <group key={k} position={[-0.9 + Math.floor(k / 2) * 0.42, 0, (k % 2 ? 1 : -1) * 0.6]} scale={race}>
            <Part geom={geo("cone", () => new THREE.ConeGeometry(0.018, 0.05, 14).translate(0, 0.025, 0))} color="orange" /></group>)}
          <group position={[1.75, 0, 0]} scale={[1, race, 1]}>
            {[-1, 1].map((s) => <Part key={s} geom={cyl(0.012, 0.012, 0.42, 10)} color="red" position={[0, 0.21, s * 0.58]} />)}
            <Part geom={box(1.16, 0.09, 0.012)} color="#ffffff" map={checks()} position={[0, 0.38, 0]} rotation={[0, Math.PI / 2, 0]} />
          </group>
        </group>
      ) : null}
    </group>
  );
};
const bigGrass = () => { const t = grassTex(); const k = "gg:grassBig"; let c = big.get(k); if (!c) { c = t.clone(); c.wrapS = c.wrapT = THREE.RepeatWrapping; c.repeat.set(90, 90); c.needsUpdate = true; big.set(k, c); } return c; };
const big = new Map<string, THREE.Texture>();

const SHIRTS = ["#d6402f", "#3a8fe0", "#f2c230", "#5f9a4a", "#8a5fb0", "#ef7a3c", "#3f9a9a"];
const HAIR = ["#4a3020", "#7a4a26", "#5a5250", "#c89a4a"];
/** A little person, 0.07 m tall (drawn larger than true scale so they read beside the jet). */
export const Tiny: React.FC<{ p: V3; yaw: number; pose: Pose; k: number }> = ({ p, yaw, pose, k }) => (
  <group position={p} scale={0.04}><Assembly id={`tiny${k}`}><Person id={`tiny${k}`} pose={pose} yaw={yaw} look={{ shirt: SHIRTS[k % 7], hair: HAIR[k % 4], pants: k % 2 ? "#3b4a63" : "#6b5a48" }} /></Assembly></group>
);
/** Everyone out and safe: a loose group that keeps cheering. */
export const Crowd: React.FC<{ from: number; y: number }> = ({ from, y }) => {
  const f = useCurrentFrame();
  return <group>{Array.from({ length: 11 }, (_, k) => {
    const row = k % 2, x = -0.3 + k * 0.062, z = 0.34 + row * 0.075;
    const c = 0.5 + 0.5 * Math.sin((f - from) * 0.28 + k * 1.7);
    return <Tiny key={k} k={k} p={[x, y + Math.max(0, c - 0.6) * 0.012, z]} yaw={0.1 * ((k % 3) - 1)} pose={blend({ ...POSES.cheer, lArm: [-2.5, 0.15], rArm: [-2.5, 0.15] }, POSES.cheer, c)} />;
  })}</group>;
};
/** Racers sprinting off the strip toward the grass, one each way. t: seconds since they saw the jet. */
export const Racers: React.FC<{ t: number; y: number }> = ({ t, y }) => (
  <group>{[[-0.3, 0.03, 1], [-0.1, -0.05, -1], [0.12, 0.06, 1], [0.26, -0.03, -1]].map(([x, z, s], k) => (
    <Tiny key={k} k={k} p={[x, y, z + s * Math.max(0, t - k * 0.06) * 0.1]} yaw={s > 0 ? 0 : Math.PI} pose={walk(t * 2.6 + k * 0.3, 0.75)} />
  ))}</group>
);
