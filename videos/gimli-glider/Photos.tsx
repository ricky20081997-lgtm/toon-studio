import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { STYLE } from "../../src/kit/style";
import { useFonts } from "../../src/kit/fonts";
import { ease, ramp } from "../../src/kit/timeline";
import { E, T } from "./story";

/** The real thing, after the story: real photos of the jet, each a printed card with its date and credit. */
const INK = STYLE.captions.strokeColor;
const CARDS = [
  { from: E.photos, file: "v/gimli-glider/assets/gimli-1983-side.jpg", w: 612, h: 501, title: "Gimli, July 1983", credit: "Photo: FAA, public domain", tilt: -2.2 },
  { from: E.photo2, file: "v/gimli-glider/assets/gimli-1983-front.jpg", w: 728, h: 505, title: "nose on the runway", credit: "Photo: Wikimedia Commons, CC BY-SA 3.0", tilt: 1.8 },
];

export const Photos: React.FC = () => {
  useFonts();
  const f = useCurrentFrame();
  const { width } = useVideoConfig();
  if (f < E.photos) return null;
  const k = width / 1080, font = `'${STYLE.captions.font}', sans-serif`;
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 42%, #d9a566 0%, #b9783f 70%, #9a6232 100%)" }}>
      <div style={{ position: "absolute", top: 220 * k, width: "100%", textAlign: "center", fontFamily: font, fontWeight: 900, fontSize: 96 * k, color: "#f6c91f", WebkitTextStroke: `${10 * k}px ${INK}`, paintOrder: "stroke fill" }}>THE REAL PHOTOS</div>
      {CARDS.map((c, i) => {
        if (f < c.from) return null;
        const a = ease(ramp(f, c.from, c.from + 12)), end = CARDS[i + 1]?.from ?? T.total;
        if (f > end + 14) return null; // covered by the next card
        const w = 940, h = (w - 60) * (c.h / c.w);
        return (
          <div key={i} style={{ position: "absolute", left: 70 * k, top: (930 - h / 2 - 60) * k, width: w * k, transform: `translateY(${(1 - a) * 1500 * k}px) rotate(${c.tilt + (1 - a) * 7}deg) scale(${1 + ramp(f, c.from, end) * 0.03})`, background: "#fbf7ee", border: `${6 * k}px solid ${INK}`, borderRadius: 14 * k, padding: 24 * k, boxSizing: "border-box", boxShadow: `0 ${18 * k}px ${40 * k}px rgba(42,29,22,0.4)` }}>
            <Img src={staticFile(c.file)} style={{ width: "100%", display: "block", border: `${4 * k}px solid ${INK}`, boxSizing: "border-box" }} />
            <div style={{ fontFamily: font, fontWeight: 900, fontSize: 60 * k, color: INK, textAlign: "center", marginTop: 20 * k }}>{c.title}</div>
            <div style={{ fontFamily: font, fontWeight: 900, fontSize: 30 * k, color: "#6b574a", textAlign: "center", marginTop: 4 * k }}>{c.credit}</div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
