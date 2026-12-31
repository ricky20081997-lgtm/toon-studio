import words from "./audio/words.json";
import { timeline, type Word } from "../../src/kit/timeline";
import { shot, type Key, type V3 } from "../../src/kit/camera";
import { KitchenSet, COUNTER_Y } from "../../src/kit/sets/kitchen";

/** Every event is keyed to a spoken word: at("word"), at("word", { line: 3 }), T.lineStart(n), T.lineEnd(n). */
export const FPS = 30;
export const T = timeline(words as Word[], FPS);
const at = T.at;

export const E = {
  start: 0,
};

const HERO: V3 = [0, COUNTER_Y + 0.1, 0];

/** Shot list: low and close, slow drift between keys, { cut: true } on big jumps (a whoosh plays on each cut). */
export const SHOTS: Key[] = [
  shot(0, HERO, 1.0, 18, 30),
  shot(T.total, HERO, 0.9, 20, 20),
];
