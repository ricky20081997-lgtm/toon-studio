// Effects and music for the edit, made in code: node sfx.mjs -> out/sfx.wav, out/music.wav
import fs from "node:fs";
import { SR, effect, music, wav } from "../../tools/synth.mjs";
const T = 59.6, out = new URL("./out/", import.meta.url).pathname;
const mix = () => new Float32Array(Math.ceil(T * SR));
const put = (b, x, at, g) => { const s = Math.round(at * SR); for (let i = 0; i < x.length && s + i < b.length; i++) b[s + i] += x[i] * g; };
const fx = mix();
for (const [at, kind, g, o] of [
  [0.05, "thud", .7], [4.2, "swish", .5], [6.55, "pop", .6], [7.3, "swish", .5], [8.75, "click", .7], [10.3, "whoosh", .5],
  [13.0, "swish", .5], [15.1, "riser", .35, { dur: 1.8 }], [17.75, "whoosh", .6], [21.3, "thud", .8], [21.45, "click", .8], [25.5, "swish", .4],
  [29.4, "swish", .3], [36.3, "riser", .4, { dur: .5 }], [36.8, "thud", 1], [36.85, "whoosh", .9], [40.0, "swish", .4], [44.0, "swish", .4], [47.2, "ding", .4],
  [48.35, "whoosh", .5], [50.2, "thud", .5], [53.8, "swish", .3], [55.0, "sparkle", .6], [56.4, "swish", .3],
]) put(fx, effect(kind, { seed: Math.round(at * 100) + 11, ...o }), at, g);
const bed = mix();
for (const [a, b, m] of [[0, 26, { mood: "curious", bpm: 100 }], [25.2, 36.9, { mood: "calm", bpm: 74, gain: .9 }], [40, 49, { mood: "bright", bpm: 104 }], [48.4, T, { mood: "calm", bpm: 78, gain: 1.05 }]]) put(bed, music(b - a, m), a, 1);
fs.writeFileSync(out + "sfx.wav", wav(fx)); fs.writeFileSync(out + "music.wav", wav(bed));
