import React from "react";
import { useCurrentFrame } from "remotion";
import { World } from "../../src/kit/World";
import { CameraRig } from "../../src/kit/camera";
import { BENCH_Y, WorkshopSet } from "../../src/kit/sets/workshop";
import { Captions } from "../../src/kit/Captions";
import { EndCard } from "../../src/kit/Overlays";
import { Part, ball, box } from "../../src/kit/toon";
import { Arrow, Callouts, Glow, type Callout } from "../../src/kit/explain";
import { Flow } from "../../src/kit/flow";
import { SpinBlur } from "../../src/kit/mech";
import { bob, envelope, life, popIn } from "../../src/kit/motion";
import { ease, ramp, rng } from "../../src/kit/timeline";
import { dings, hum } from "../../src/kit/cues";
import { cutWhooshes, type Cue } from "../../src/kit/sound";
import type { VideoSpec } from "../../src/kit/video";
import { ENGINE, Glider, Jet, RAT } from "./jet";
import { Balance, Clipboard, Panel, Tank, Weight } from "./props";
import { Crowd, Field, Kart, Racers, Sky } from "./world";
import { Photos } from "./Photos";
import { E, FIELD_Y, FPS, JET_Y, PIVOT_X, SHOTS, T, fanAngle, fieldAt, jetAt, modeAt, powerAt, ratAt } from "./story";

/** The jet wherever it is, turning about its main wheels, with its fans, wheels and wind turbine for the moment. */
const TheJet: React.FC = () => {
  const f = useCurrentFrame();
  const hidden = (f >= E.gauges && f < E.wing) || (f >= E.math && f < E.new) || (f >= E.sum && f < E.load) || (f >= E.dark && f < E.prop) || (f >= E.flying && f < E.aimed) || (f >= E.load && f < E.high);
  if (hidden) return null;
  const j = jetAt(f), rat = ratAt(f), m = modeAt(f);
  const wheels = m === "bench" || f >= E.racers && f < E.end ? 1 : 0;
  const steering = f >= E.giving && f < E.captain ? Math.sin((f - E.steer + 12) * 0.075) * ramp(f, E.steer - 6, E.steer + 6) : 0;
  const lift = m === "bench" || wheels ? 0 : 0.095;
  return (
    <group position={[j.p[0] + PIVOT_X * (lift ? 0 : 1), j.p[1] + lift, j.p[2]]} rotation={[0, j.yaw, 0]}>
      <group rotation={[j.bank, 0, -j.pitch]}>
        <group position={[lift ? 0 : -PIVOT_X, -lift, 0]}>
          <Jet fans={[fanAngle(f, 0), fanAngle(f, 1)]} warm={[powerAt(f, 0), powerAt(f, 1)]} gear={wheels} noseGear={m === "bench" ? 1 : 0}
            rat={rat.out} ratSpin={rat.turn} rudder={steering * 0.45 + (f >= E.slip && f < E.racers ? 0.4 * ramp(f, E.slid, E.sideways) : 0)} steer={steering} steerColor={f >= E.steer - 6 && f < E.captain ? "yellow" : undefined} />
          {f >= E.spun && f < E.giving ? <group position={[RAT.x + 0.01, RAT.y - RAT.len, RAT.z]} rotation={[0, 0, -Math.PI / 2]}><SpinBlur r={RAT.r} amount={ramp(f, E.spun, E.spun + 8)} color="#ffe9a8" opacity={0.4} /></group> : null}
          {m === "sky" ? [-1, 1].map((s) => {
            const on = powerAt(f, s === 1 ? 1 : 0);
            return on > 0.02 ? <Flow key={s} path={[[ENGINE.x - 0.06, ENGINE.y, s * ENGINE.z], [-0.2, ENGINE.y, s * ENGINE.z], [-0.55, ENGINE.y, s * ENGINE.z]]} count={16} speed={0.9} spread={0.008} size={0.0045} on={on} seed={s + 5} /> : null;
          }) : null}
        </group>
      </group>
    </group>
  );
};

const BenchProps: React.FC = () => {
  const f = useCurrentFrame();
  if ((f >= E.math && f < E.new) || (f >= E.sum && f < E.scale)) {
    const sum = f < E.new;
    return <Clipboard sum={1} ring={sum ? 0 : life(f, E.number, E.scale + 1, FPS, { out: 1 })} />;
  }
  if (f < E.gauges) {
    const s = popIn(f, E.kilos - 12, FPS);
    return s > 0.01 ? <group position={[0.24, BENCH_Y, 0.2]} scale={s}><Weight unit="kg" id="kg0" rest="bench" /></group> : null;
  }
  if (f < E.wing) return <Panel on={[1, 1, 1, 1]} fuel={f < E.blank - 4 && (f < E.blank - 14 || f % 4 < 2)} base={BENCH_Y} />;
  if (f < E.sum) { // the dripstick: a thin rod lowered from under the wing to read the tank
    const d = ease(ramp(f, E.checked - 6, E.tanks + 6)) * 0.05;
    return <Part geom={box(0.006, 0.05, 0.006)} color="yellow" position={[-0.055, BENCH_Y + 0.108 - d, 0.045]} tag={{ id: "stick", solid: false }} />;
  }
  if (f < E.load) {
    const lb = popIn(f, E.pound - 2, FPS), lb2 = popIn(f, E.half, FPS), kg = popIn(f, E.scale + 2, FPS);
    const tilt = 0.3 * ease(ramp(f, E.scale + 3, E.scale + 13)) - 0.09 * ease(ramp(f, E.pound, E.pound + 10)) - 0.1 * ease(ramp(f, E.half + 2, E.half + 14));
    return <Balance tilt={tilt} right={kg > 0.01 ? <group scale={kg}><Weight unit="kg" id="kg" /></group> : null}
      left={<>{lb > 0.01 ? <group scale={lb} position={[-0.0305, 0, 0]}><Weight unit="lb" id="lb" k={0.9} /></group> : null}{lb2 > 0.01 ? <group scale={lb2} position={[0.0305, 0, 0]}><Weight unit="lb" id="lb2" k={0.9} /></group> : null}</>} />;
  }
  if (f < E.high) return (
    <group>
      <Tank id="need" position={[0.1, BENCH_Y, 0.16]} level={ease(ramp(f, E.load, E.about - 4))} />
      <Tank id="got" position={[-0.1, BENCH_Y, 0.16]} level={0.49 * ease(ramp(f, E.load + 4, E.about + 4))} />
    </group>
  );
  return null;
};

/** Sparks from the scraping nose, and little puffs where the wheels touch. */
const Scrape: React.FC = () => {
  const f = useCurrentFrame();
  const puff = envelope(f, E.touch - 1, E.touch + 26, 4, 14);
  const on = envelope(f, E.nose + 2, E.stop, 3, 12);
  const r = rng(77);
  return (
    <group>
      {puff > 0 ? [-1, 1].map((s) => <Flow key={s} puff path={[[PIVOT_X, FIELD_Y + 0.012, s * 0.045], [-0.14, FIELD_Y + 0.03, s * 0.055], [-0.34, FIELD_Y + 0.07, s * 0.07]]} count={12} size={0.009} speed={0.6} spread={0.012} on={puff} opacity={0.7} seed={s + 9} />) : null}
      {on > 0 ? Array.from({ length: 22 }, (_, k) => {
        const a = r(), b = r(), c = r(), u = (f * 0.085 + a) % 1;
        const p: [number, number, number] = [0.2 - u * (0.1 + b * 0.16), FIELD_Y + 0.004 + Math.sin(u * Math.PI) * (0.012 + c * 0.03), (c - 0.5) * 0.13 * u + (b > 0.5 ? 0.012 : -0.012)];
        return <Glow key={k} geom={ball(0.0024, 8)} color={k % 3 ? "#ffd34a" : "#ff9a3a"} position={p} scale={(1 - u) * on + 0.01} />;
      }) : null}
    </group>
  );
};

const Places: React.FC = () => {
  const f = useCurrentFrame();
  const m = modeAt(f), g = fieldAt(f);
  if (m === "sky") return (
    <group>
      <Sky run={(f >= E.dark && f < E.prop ? 0.3 : 1) * f * 0.045} ground={f >= E.captain && f < E.aimed ? JET_Y - 5 : JET_Y - 8.5} />
      {f >= E.dark && f < E.prop ? <Panel fuel={false} base={JET_Y} on={[0, 1, 2, 3].map((k) => (f < E.screens + k * 7 ? 1 : 0))} /> : null}
      {f >= E.flying && f < E.aimed ? <group position={[0, JET_Y + 0.08 + bob(f, 0.012, 0.09), 0]} rotation={[0.2 * Math.sin((f - E.flying) * 0.05), 0, 0]}><Glider /></group> : null}
    </group>
  );
  if (m === "bench") return <group><WorkshopSet /><BenchProps /></group>;
  const race = f >= E.had ? popIn(f, E.race - 4, FPS) : 0, drive = (f - E.race) * 0.011;
  return (
    <group>
      <Field y={g.y} x={g.x} race={race} />
      {f >= E.race && f < E.slip ? [["red", 0.02, 0.2], ["blue", -0.2, -0.06], ["yellow", 0.1, -0.26]].map(([c, x, z], k) => (
        <group key={k} position={[g.x + 0.1 + (x as number) + drive * (1 + k * 0.12), g.y, z as number]} scale={1.5 * popIn(f, E.race + k * 4, FPS)}><Kart color={c as string} /></group>
      )) : null}
      {f >= E.racers && f < E.land ? <><Racers t={(f - E.racers) / FPS} y={g.y} />{[["red", -0.15, 0.24], ["blue", 0.1, -0.26]].map(([c, x, z], k) => <group key={k} position={[x as number, g.y, z as number]} rotation={[0, 0.5 - k, 0]}><Kart color={c as string} /></group>)}</> : null}
      {f >= E.land && f < E.all ? <Scrape /> : null}
      {f >= E.all ? <Crowd from={E.all} y={g.y} /> : null}
    </group>
  );
};

const Arrows: React.FC = () => {
  const f = useCurrentFrame();
  const g = envelope(f, E.lose + 2, E.racers, 12, 6);
  return g > 0.02 ? <Arrow from={[0.12, JET_Y + 0.2, 0.36]} to={[0.12, JET_Y - 0.1, 0.36]} r={0.009} color="yellow" grow={g} id="sink" /> : null;
};
const Wind: React.FC = () => {
  const f = useCurrentFrame();
  if (f < E.dropped || f >= E.giving) return null;
  const y = JET_Y + RAT.y - RAT.len;
  return <Flow path={[[0.16, y, 0.02], [0, y, 0.02], [-0.3, y, 0.02]]} count={26} speed={0.7} spread={0.022} size={0.003} on={envelope(f, E.dropped, E.giving, 10, 1)} />;
};

const y0 = BENCH_Y, ratY = JET_Y + RAT.y - RAT.len;
const LABELS: Callout[] = [
  { text: "kilograms", from: E.kilos, to: E.gauges, at: [0.08, y0 + 0.04, 0.27], fout: 0 },
  { text: "fuel gauges", from: E.gauges + 8, to: E.wing, at: [0, y0 + 0.5, 0.03], fout: 0 },
  { text: "dripstick", from: E.checked, to: E.sum, at: [-0.14, y0 + 0.045, 0.05], fout: 0 },
  { text: "pounds, not kilograms", from: E.pounds, to: E.scale, at: [0, y0 + 0.03, -0.25], fout: 0 },
  { text: "had", from: E.about, to: E.high, at: [-0.1, y0 + 0.25, 0.16], fout: 0 },
  { text: "needed", from: E.needed - 14, to: E.high, at: [0.1, y0 + 0.25, 0.16], fout: 0 },
  { text: "ram air turbine", from: E.dropped + 12, to: E.rush, at: [-0.2, ratY - 0.012, 0.05], fout: 0 },
  { text: "glider", from: E.flying + 10, to: E.aimed, at: [0, JET_Y + 0.22, 0], fout: 0 },
  { text: "old air base", from: E.aimed + 14, to: E.had, at: [0.6, JET_Y + 0.42, 0], fout: 0 },
  { text: "sideslip", from: E.sideways, to: E.lose, at: [0, JET_Y + 0.3, 0], fout: 0 },
  { text: "69 people safe", from: E.people, to: E.end, at: [0, JET_Y + 0.36, 0], fout: 0 },
];

const Scene: React.FC = () => (
  <World shadowBox={0.8} overlay={<>
    <EndCard from={E.end + 8} title="THE GIMLI GLIDER" />
    <Captions words={T.captions} />
    <Photos />
  </>}>
    <CameraRig keys={SHOTS} />
    <Places />
    <TheJet />
    <Wind />
    <Arrows />
    <Callouts list={LABELS} />
  </World>
);

const SOUNDS: Cue[] = [
  hum(0, E.out + 36, FPS, { pitch: 1.9, pitchTo: 0.6, gain: 0.2 }),
  { at: E.out + 20, kind: "wind", dur: 3, gain: 0.25 },
  ...cutWhooshes(SHOTS),
  { at: E.kilos - 12, kind: "pop", gain: 0.6 }, ...dings(LABELS.map((l) => l.from), 0.32),
  { at: E.blank - 4, kind: "click", gain: 0.6 }, { at: E.checked, kind: "swish", gain: 0.3 }, { at: E.number, kind: "swish", gain: 0.35 },
  { at: E.scale + 2, kind: "pop", gain: 0.6 }, { at: E.pound - 2, kind: "pop", gain: 0.6, pitch: 1.1 }, { at: E.half, kind: "pop", gain: 0.6, pitch: 1.2 },
  hum(E.high, E.quit1 + 36, FPS, { pitch: 1.8, pitchTo: 0.9, gain: 0.2 }), hum(E.then, E.quit2 + 36, FPS, { pitch: 1.3, pitchTo: 0.5, gain: 0.18 }),
  ...[0, 1, 2, 3].map((k): Cue => ({ at: E.screens + k * 7, kind: "click", gain: 0.6, pitch: 1 - k * 0.08 })),
  { at: E.dropped + 8, kind: "thud", gain: 0.4 }, { at: E.dropped, kind: "wind", dur: 3.4, gain: 0.35 }, hum(E.spun, E.captain, FPS, { pitch: 1.4, pitchTo: 2.1, gain: 0.18 }),
  { at: E.race, kind: "pop", gain: 0.6 }, hum(E.race, E.slip, FPS, { pitch: 2.4, gain: 0.12 }),
  { at: E.slid, kind: "wind", dur: 2.4, gain: 0.45 }, { at: E.touch, kind: "thud", gain: 0.6 }, { at: E.nose + 2, kind: "thud", gain: 0.7 }, { at: E.nose + 3, kind: "wind", dur: 1.3, gain: 0.4 },
  hum(E.end, E.photos, FPS, { pitch: 1.9, gain: 0.16 }), { at: E.end + 8, kind: "sparkle", gain: 0.5 }, { at: E.photos, kind: "click", gain: 0.5 }, { at: E.photo2, kind: "click", gain: 0.5 },
];

export const video: VideoSpec = { id: "gimli-glider", component: Scene, durationInFrames: T.total, fps: FPS, sounds: SOUNDS, music: { mood: "curious" } };
