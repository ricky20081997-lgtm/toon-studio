import React from "react";
import * as THREE from "three";
import { Assembly, Part, ball, box, cyl, geo } from "../../src/kit/toon";
import { lathe, torus } from "../../src/kit/parts";
import { paintTex, woodTex } from "../../src/kit/paint";
import { BENCH_Y } from "../../src/kit/sets/workshop";

type V3 = [number, number, number];
const INK = "#2a1d16";
const plane = (w: number, h: number) => geo(`pl${w},${h}`, () => new THREE.PlaneGeometry(w, h));
const words = (key: string, w: number, h: number, bg: string, lines: { t: string; x: number; y: number; px: number; color?: string }[]) =>
  paintTex(`gg:${key}`, w, h, (g) => {
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    g.textAlign = "center"; g.textBaseline = "middle";
    for (const l of lines) { g.font = `900 ${l.px}px sans-serif`; g.fillStyle = l.color ?? INK; g.fillText(l.t, l.x, l.y); }
  });

/** A round shop weight with its unit on the front; k scales it (a pound is 0.77 the width of a kilogram). */
export const Weight: React.FC<{ unit: "kg" | "lb"; position?: V3; k?: number; id: string; rest?: string }> = ({ unit, position = [0, 0, 0], k = 1, id, rest }) => (
  <group position={position} scale={k * (unit === "kg" ? 1 : 0.77)}>
    <Part geom={lathe("weight", [[0, 0], [0.04, 0], [0.042, 0.004], [0.042, 0.05], [0.036, 0.057], [0.013, 0.06], [0.012, 0.07], [0.02, 0.078], [0.018, 0.09], [0, 0.093]], 32)} color={unit === "kg" ? "blue" : "orange"} tag={{ id, restOn: rest }} />
    <Part geom={geo("wface", () => new THREE.CylinderGeometry(0.0427, 0.0427, 0.034, 20, 1, true, -0.62, 1.24))} color="#ffffff" map={words(unit, 256, 160, "#f6f1e4", [{ t: `1 ${unit}`, x: 128, y: 84, px: 104 }])} position={[0, 0.027, 0]} cast={false} />
  </group>
);

/** A shop balance: tilt > 0 tips the right pan (+X) down. Pans hang level and carry their children. */
const ARM = 0.15, POST = 0.24;
export const Balance: React.FC<{ tilt: number; left?: React.ReactNode; right?: React.ReactNode }> = ({ tilt, left, right }) => {
  const pan = (s: 1 | -1, kids: React.ReactNode) => (
    <group position={[s * ARM * Math.cos(tilt), POST - s * ARM * Math.sin(tilt), 0]}>
      {[-1, 1].map((q) => <Part key={q} geom={cyl(0.0018, 0.0018, 0.136, 6)} color={INK} position={[q * 0.035, -0.066, 0]} rotation={[0, 0, q * 0.54]} cast={false} />)}
      <Part geom={lathe("pan", [[0, 0], [0.06, 0], [0.07, 0.01], [0.066, 0.011], [0.058, 0.005], [0, 0.005]], 32)} color="copper" position={[0, -0.135, 0]} cast />
      <group position={[0, -0.13, 0]}>{kids}</group>
    </group>
  );
  return (
    <group position={[0, BENCH_Y, 0]}>
      <Part geom={cyl(0.06, 0.07, 0.018, 32)} color="woodDark" position={[0, 0.009, -0.0]} />
      <Part geom={cyl(0.007, 0.009, POST, 16)} color="copper" position={[0, POST / 2, 0]} />
      <Part geom={box(ARM * 2 + 0.02, 0.012, 0.012)} color="copper" position={[0, POST, 0.0]} rotation={[0, 0, -tilt]} />
      <Part geom={ball(0.014)} color="yellow" position={[0, POST, 0.006]} />
      {pan(-1, left)}{pan(1, right)}
    </group>
  );
};

/** The fuel sum on a clipboard. ring 0..1 draws a red ring round the wrong number. */
export const Clipboard: React.FC<{ ring?: number; sum?: number }> = ({ ring = 0, sum = 1 }) => (
  <group position={[0, BENCH_Y, 0]}>
    <Part geom={box(0.3, 0.012, 0.38)} color="#ffffff" map={woodTex("#a8713c", 9, false)} position={[0, 0.006, 0]} />
    <Part geom={box(0.26, 0.003, 0.32)} color="#f7f2e6" position={[0, 0.0145, 0.015]} />
    <Part geom={box(0.11, 0.014, 0.035)} color="steel" position={[0, 0.021, -0.155]} />
    <Part geom={plane(0.25, 0.3)} color="#ffffff" rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.0168, 0.018]} cast={false}
      map={words("sheet", 500, 600, "#f7f2e6", [{ t: "FUEL CHECK", x: 250, y: 96, px: 54 }, { t: "liters in tank", x: 250, y: 200, px: 46 }, { t: "× 1.77", x: 250, y: 330, px: 118 }])} />
    {sum > 0 ? <group position={[0, 0.0172, 0.1]} scale={[sum, 1, 1]}>
      <Part geom={plane(0.23, 0.05)} color="#ffffff" rotation={[-Math.PI / 2, 0, 0]} cast={false} map={words("sum", 460, 100, "#f7f2e6", [{ t: "= fuel on board", x: 230, y: 50, px: 48 }])} />
    </group> : null}
    {ring > 0 ? <group position={[0, 0.02, 0.033]} scale={[1.55 * ring, 1, 0.72 * ring]}><Part geom={torus(0.062, 0.0032)} color="red" cast={false} /></group> : null}
    <group position={[0.185, 0.0065, 0.05]} rotation={[Math.PI / 2, 0, 0.12]}>
      <Part geom={cyl(0.006, 0.006, 0.17, 6)} color="yellow" /><Part geom={cyl(0.006, 0.0008, 0.02, 6)} color="#e8c79a" position={[0, -0.095, 0]} />
    </group>
  </group>
);

/** An open-fronted fuel tank with level 0..1 of fuel in it, base at its origin. */
export const Tank: React.FC<{ level: number; position: V3; id: string }> = ({ level, position, id }) => (
  <group position={position}>
    <Part geom={box(0.15, 0.012, 0.09)} color="steel" position={[0, 0.006, 0]} tag={{ id: `${id}.base`, restOn: "bench" }} />
    <Part geom={box(0.15, 0.2, 0.01)} color="steel" position={[0, 0.112, -0.04]} />
    {[-1, 1].map((s) => <Part key={s} geom={box(0.01, 0.2, 0.09)} color="steel" position={[s * 0.07, 0.112, 0]} />)}
    {level > 0.01 ? <group position={[0, 0.0125, 0.003]} scale={[1, level, 1]}><Part geom={geo("fuel", () => new THREE.BoxGeometry(0.128, 0.18, 0.074).translate(0, 0.09, 0))} color="#f0a62e" /></group> : null}
  </group>
);

const screenTex = (kind: string) => paintTex(`gg:scr${kind}`, 256, 220, (g) => {
  g.fillStyle = "#24303a"; g.fillRect(0, 0, 256, 220);
  if (kind === "sky") {
    g.fillStyle = "#4d9fdc"; g.fillRect(28, 24, 200, 88); g.fillStyle = "#b9824a"; g.fillRect(28, 112, 200, 84);
    g.fillStyle = "#ffffff"; g.fillRect(28, 109, 200, 6); g.fillStyle = "#f2c230"; g.fillRect(74, 106, 40, 11); g.fillRect(142, 106, 40, 11);
  } else if (kind === "map") {
    g.strokeStyle = "#7ed07a"; g.lineWidth = 7; g.beginPath(); g.arc(128, 200, 130, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
    g.strokeStyle = "#e58be0"; g.beginPath(); g.moveTo(128, 196); g.lineTo(140, 110); g.lineTo(178, 40); g.stroke();
    g.fillStyle = "#ffffff"; g.beginPath(); g.moveTo(128, 160); g.lineTo(108, 200); g.lineTo(148, 200); g.fill();
  } else for (let k = 0; k < 4; k++) { g.fillStyle = "#4a5866"; g.fillRect(34 + k * 50, 34, 32, 152); g.fillStyle = k % 2 ? "#f2c230" : "#7ed07a"; g.fillRect(34 + k * 50, 86 - k * 9, 32, 100 + k * 9); }
});

/** The flight deck panel: four screens (on 0/1 each), three fuel gauges, one small backup dial that stays lit. */
export const Panel: React.FC<{ on: number[]; fuel: boolean; base: number }> = ({ on, fuel, base }) => (
  <group position={[0, base, 0]}>
    <Assembly id="panel">
      <Part geom={box(0.38, 0.44, 0.04)} color="#8f9aa3" position={[0, 0.22, 0]} />
      <Part geom={box(0.42, 0.025, 0.1)} color="#5b5f68" position={[0, 0.452, 0.02]} />
      {[[-0.085, "sky", 0.37], [0.085, "map", 0.37], [-0.085, "bars", 0.24], [0.085, "map2", 0.24]].map(([x, kind, y], k) => (
        <group key={k} position={[x as number, y as number, 0.02]}>
          <Part geom={box(0.152, 0.116, 0.012)} color="#5b5f68" cast={false} />
          <Part geom={plane(0.132, 0.096)} color={on[k] ? "#ffffff" : "#3d4148"} map={on[k] ? screenTex((kind as string).replace("2", "")) : undefined} position={[0, 0, 0.0068]} cast={false} />
        </group>
      ))}
      {[-0.125, -0.025, 0.075].map((x, k) => (
        <group key={k} position={[x, 0.125, 0.02]}>
          <Part geom={box(0.096, 0.058, 0.012)} color="#5b5f68" cast={false} />
          <Part geom={plane(0.082, 0.042)} color={fuel ? "#ffffff" : "#3d4148"} map={fuel ? words(`fuel${k}`, 200, 104, "#24303a", [{ t: "KG", x: 100, y: 56, px: 78, color: "#8fe08a" }]) : undefined} position={[0, 0, 0.0068]} cast={false} />
        </group>
      ))}
      <Part geom={plane(0.2, 0.026)} color="#ffffff" map={words("fuelq", 400, 52, "#8f9aa3", [{ t: "FUEL", x: 200, y: 28, px: 44 }])} position={[-0.025, 0.068, 0.0206]} cast={false} />
      <group position={[0.15, 0.125, 0.02]} rotation={[Math.PI / 2, 0, 0]}>
        <Part geom={cyl(0.029, 0.029, 0.012, 28)} color="#5b5f68" cast={false} /><Part geom={cyl(0.023, 0.023, 0.014, 28)} color="#f6f1e4" cast={false} />
        <Part geom={box(0.004, 0.017, 0.02)} color="red" position={[0, 0, -0.008]} cast={false} />
      </group>
    </Assembly>
  </group>
);
