import words from "./audio/words.json";
import { ease, ramp, timeline, type Word } from "../../src/kit/timeline";
import { shot, topDown, type Key, type V3 } from "../../src/kit/camera";
import { box3, fitShot, type Box } from "../../src/kit/shots";
import { spinAngle } from "../../src/kit/motion";
import { BENCH_Y } from "../../src/kit/sets/workshop";

/** The true story of the jet that ran out of fuel. Every event is keyed to a spoken word. The tail holds the photos. */
export const FPS = 30;
export const PHOTO_SEC = 6.6;
export const T = timeline(words as Word[], FPS, PHOTO_SEC);
const at = T.at;
const L = (n: number) => T.lineStart(n) - 5; // a cut lands just before its line

export const E = {
  out: at("out", { line: 0 }), seven: at("seven") - 4,
  true: L(1), math: at("math", { line: 1 }) - 12,
  new: L(2), measured: at("measured") - 4, kilos: at("kilograms"),
  gauges: L(3), blank: at("blank"), wing: at("so", { line: 3 }) - 2, checked: at("checked"), tanks: at("tanks"),
  sum: L(4), number: at("number"), pounds: at("pounds"),
  scale: L(5), pound: at("pound"), half: at("half", { line: 5 }), kilo: at("kilogram"), load: at("so", { line: 5 }) - 2, about: at("about"), needed: at("needed"),
  high: L(6), one: at("one", { line: 6 }) - 4, quit1: at("engine"), then: at("then", { line: 6 }) - 3, quit2: at("other", { line: 6 }),
  dark: L(7), screens: at("screens"),
  prop: L(8), dropped: at("dropped"), wind: at("wind"),
  rush: L(9), spun: at("spun"), giving: at("giving") - 3, steer: at("power"),
  captain: L(10), flying: at("flying") - 3,
  aimed: L(11), had: at("that", { line: 11 }) - 3, race: at("become"),
  slip: L(12), sideways: at("sideways"), slid: at("slid"), lose: at("to", { line: 12 }) - 4,
  racers: L(13), land: at("and", { line: 13 }) - 3, touch: at("landed") + 4, noseCut: at("its", { line: 13 }) - 2, nose: at("nose"), stop: T.lineEnd(13) + 6,
  all: L(14), people: at("sixty-nine"), survived: at("survived"),
  end: L(15), repaired: at("it", { line: 15 }) - 3, flew: at("flew"),
  photos: T.lineEnd(15) + 14, photo2: T.lineEnd(15) + 14 + 88,
};

export type Mode = "sky" | "bench" | "field";
export const modeAt = (f: number): Mode =>
  f < E.math ? "sky" : f < E.high ? "bench" : f < E.aimed ? "sky" : f < E.end ? "field" : "sky";
/** The runway's height on screen space; it climbs toward the jet on the way down. The jet stays near the origin. */
export const JET_Y = BENCH_Y;
export const FIELD_Y = BENCH_Y;

const down = (f: number) => ease(ramp(f, E.slip - 10, E.racers));
/** Field scenes: height of the ground, and how far the field has slid back past the jet. */
export const fieldAt = (f: number) => {
  if (f < E.slip) return { y: FIELD_Y - 1.5, x: 3.2 - ramp(f, E.aimed, E.slip) * 0.8 };
  if (f < E.racers) return { y: FIELD_Y - 1.15 + down(f) * 0.75, x: 2.6 - ramp(f, E.slip, E.racers) * 1.5 };
  if (f < E.land) return { y: FIELD_Y, x: 0 };
  const t = ramp(f, E.land, E.stop);
  return { y: FIELD_Y, x: 2.6 - 3.4 * (1 - (1 - t) * (1 - t)) };
};

export const NOSE_DOWN = 0.232; // radians: the angle at which the nose touches with no nose wheel
export const PIVOT_X = -0.03;
/** The jet's pose: position, nose-down pitch, right bank, yaw. */
export const jetAt = (f: number) => {
  const sway = Math.sin(f * 0.07);
  const o = { p: [0, JET_Y + sway * 0.008, 0] as V3, pitch: 0, bank: sway * 0.025, yaw: 0, scale: 1 };
  const m = modeAt(f);
  if (m === "bench") return { ...o, p: [0, BENCH_Y, -0.1] as V3, bank: 0 };
  if (m === "sky") {
    if (f >= E.high && f < E.captain) o.pitch = 0.05 * ramp(f, E.quit2, E.quit2 + 40);
    if (f >= E.giving && f < E.captain) o.bank = 0.42 * Math.sin((f - E.steer) * 0.075) * ramp(f, E.steer, E.steer + 14);
    return o;
  }
  if (f < E.slip) return { ...o, pitch: 0.07 };
  if (f < E.racers) {
    const s = ease(ramp(f, E.slid - 4, E.sideways + 14));
    return { ...o, bank: -0.42 * s + sway * 0.02, yaw: -0.52 * s, pitch: 0.08 };
  }
  if (f < E.land) { // seen far off behind the racers, coming in
    const t = ramp(f, E.racers, E.land);
    return { ...o, p: [-3.4 + t * 1.5, JET_Y + 0.5 - t * 0.22, 0] as V3, pitch: -0.05, bank: sway * 0.03 };
  }
  const h = 0.13 * (1 - ease(ramp(f, E.land - 8, E.touch)));
  const n = ramp(f, E.noseCut - 4, E.nose + 3);
  const rattle = f < E.stop && f > E.nose + 3 ? Math.sin(f * 2.1) * 0.0015 : 0;
  return { ...o, p: [0, JET_Y + h, 0] as V3, bank: 0, pitch: -0.06 * (1 - n) + NOSE_DOWN * n * n + rattle };
};

/** Fan angle of each engine [left, right]: they wind down when the fuel is gone. */
const wind = (k: number, q: number) => 15 * (1 - ramp(k, q, q + 36));
const fanSpeed = (k: number, s: 0 | 1) => {
  if (k < E.high) return wind(k, E.out);
  if (k >= E.end) return 15;
  return wind(k, s === 0 ? E.quit1 : E.quit2);
};
export const fanAngle = (f: number, s: 0 | 1) => spinAngle(f, (k) => fanSpeed(k, s), f >= E.end ? E.end : f >= E.high ? E.high : 0);
export const powerAt = (f: number, s: 0 | 1) => fanSpeed(f, s) / 15;
export const ratAt = (f: number) => ({ out: f < E.prop || f >= E.end ? 0 : ease(ramp(f, E.dropped - 4, E.dropped + 14)), turn: spinAngle(f, (k) => 34 * ramp(k, E.dropped + 4, E.spun), E.prop) });

// ---- the shot list
const jetBox = (y = JET_Y): Box => box3([0, y + 0.01, 0], [0.58, 0.2, 0.56], true);
const B: V3 = [0, BENCH_Y, 0];
const at2 = (dx: number, dy: number, dz: number): V3 => [dx, JET_Y + dy, dz];
const pair = (a: number, z: number, b: Box, e: [number, number], az: [number, number], o: { fill?: number; band?: "frame" | "clear" | "end"; push?: number } = {}): Key[] =>
  [fitShot(a, b, e[0], az[0], { fill: o.fill, band: o.band, cut: a > 0 }), fitShot(z - 1, b, e[1], az[1], { fill: (o.fill ?? 0.9) * (o.push ?? 1.06), band: o.band })];
const drift = (a: number, z: number, t: V3, d: [number, number], e: [number, number], az: [number, number]): Key[] =>
  [shot(a, t, d[0], e[0], az[0], { cut: true }), shot(z - 1, t, d[1], e[1], az[1])];

export const SHOTS: Key[] = [
  ...pair(0, E.seven, jetBox(), [9, 11], [44, 34], { fill: 0.84 }),
  ...pair(E.seven, E.true, jetBox(), [50, 46], [-30, -40], { fill: 0.62 }),
  ...pair(E.true, E.math, jetBox(), [5, 7], [10, 18], { fill: 0.84 }),
  ...drift(E.math, E.new, [0, BENCH_Y, 0.02], [0.86, 0.72], [58, 62], [-14, -6]),
  ...pair(E.new, E.measured, box3([0, BENCH_Y, -0.1], [0.58, 0.24, 0.56], true), [27, 28], [40, 32], { fill: 0.84 }),
  ...drift(E.measured, E.gauges, [0.2, BENCH_Y + 0.08, 0.14], [0.95, 0.85], [24, 25], [16, 24]),
  ...drift(E.gauges, E.wing, [0, BENCH_Y + 0.21, 0], [1.3, 1.12], [9, 7], [-16, -6]),
  ...drift(E.wing, E.sum, [-0.05, BENCH_Y + 0.06, 0.05], [0.62, 0.54], [5, 7], [24, 34]),
  topDown(E.sum, [0, BENCH_Y, 0.0], 0.96, { cut: true }), topDown(E.scale - 1, [0, BENCH_Y, 0.0], 0.84),
  ...drift(E.scale, E.load, [0, BENCH_Y + 0.13, 0], [1.42, 1.32], [14, 16], [-16, -6]),
  ...drift(E.load, E.high, [0, BENCH_Y + 0.12, 0.16], [1.22, 1.12], [22, 24], [22, 14]),
  ...pair(E.high, E.one, jetBox(), [36, 32], [62, 54], { fill: 0.86 }),
  ...drift(E.one, E.then, at2(0.05, 0.055, -0.09), [0.36, 0.32], [5, 7], [140, 132]),
  ...drift(E.then, E.dark, at2(0.05, 0.055, 0.09), [0.36, 0.32], [5, 7], [44, 36]),
  ...drift(E.dark, E.prop, [0, JET_Y + 0.21, 0], [1.2, 1.06], [7, 6], [10, 3]),
  ...drift(E.prop, E.rush, at2(-0.09, 0.05, 0.02), [0.46, 0.38], [-7, -4], [34, 24]),
  ...drift(E.rush, E.giving, at2(-0.095, 0.036, 0.018), [0.27, 0.24], [1, 3], [-52, -42]),
  ...pair(E.giving, E.captain, jetBox(), [24, 26], [-52, -44], { fill: 0.86 }),
  ...pair(E.captain, E.flying, jetBox(), [7, 8], [70, 62], { fill: 0.9 }),
  ...pair(E.flying, E.aimed, box3([0, JET_Y + 0.02, 0], [0.4, 0.14, 0.68], true), [17, 20], [38, 28], { fill: 0.95 }),
  ...drift(E.aimed, E.had, [0.45, JET_Y - 0.12, -0.12], [2.3, 2.15], [24, 23], [-76, -80]),
  ...drift(E.had, E.slip, [2.9, FIELD_Y - 1.42, 0], [2.1, 1.8], [30, 27], [38, 28]),
  ...drift(E.slip, E.lose, [0.35, JET_Y + 0.02, 0], [1.95, 1.8], [17, 19], [-84, -88]),
  ...pair(E.lose, E.racers, jetBox(JET_Y - 0.01), [8, 9], [60, 68], { fill: 0.7 }),
  ...drift(E.racers, E.land, [0.1, FIELD_Y + 0.13, 0], [1.3, 1.2], [6, 7], [87, 83]),
  ...pair(E.land, E.noseCut, jetBox(), [7, 8], [38, 30], { fill: 0.84 }),
  ...drift(E.noseCut, E.all, at2(0.16, 0.06, 0), [0.84, 0.9], [6, 9], [40, 30]),
  ...drift(E.all, E.end, [0, JET_Y + 0.08, 0.12], [1.72, 1.66], [16, 14], [4, 14]),
  ...pair(E.end, E.repaired, jetBox(), [14, 13], [52, 44], { fill: 0.86, band: "end" }),
  ...pair(E.repaired, T.total, jetBox(), [9, 11], [26, 12], { fill: 0.86, band: "end" }),
];
