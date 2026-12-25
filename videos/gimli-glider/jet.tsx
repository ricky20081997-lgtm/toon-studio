import React from "react";
import * as THREE from "three";
import { Assembly, Part, ball, box, cyl } from "../../src/kit/toon";
import { blade, lathe } from "../../src/kit/parts";

/**
 * The hero: an unbranded twin-engine passenger jet, toy scale (0.56 m long). It flies toward +X; its wheels stand at
 * y = 0. Fuel ran out, so the fans (fan: angle) can stop, and the wind turbine (rat 0..1) can swing out of the belly.
 */
export const C = { body: "#f6f1e4", trim: "#ef6a3c", wing: "#c3c9d0", dark: "#4a4a52", tyre: "#4a4442" };
export const BODY_Y = 0.095;
const R = 0.036;
const HULL: [number, number][] = [[0, -0.28], [0.007, -0.277], [0.014, -0.24], [0.026, -0.17], [R, -0.09], [R, 0.19], [0.033, 0.225], [0.025, 0.253], [0.014, 0.272], [0, 0.28]];
const COWL: [number, number][] = [[0.014, -0.035], [0.021, -0.008], [0.021, 0.025], [0.019, 0.032], [0.0165, 0.028], [0.0165, 0.002]];
const wingOut = (s: 1 | -1): [number, number][] => [[0.055, 0], [-0.075, 0], [-0.1, 0.09 * s], [-0.135, 0.265 * s], [-0.105, 0.265 * s]];
const stabOut = (s: 1 | -1): [number, number][] => [[-0.195, 0], [-0.255, 0], [-0.268, 0.095 * s], [-0.245, 0.095 * s]];
const FIN: [number, number][] = [[-0.15, 0.115], [-0.23, 0.225], [-0.258, 0.225], [-0.258, 0.105]];
const RUDDER: [number, number][] = [[0, 0.118], [0, 0.222], [-0.026, 0.222], [-0.022, 0.118]];

export const ENGINE = { x: 0.045, y: 0.05, z: 0.095 };
export const RAT = { x: -0.1, y: 0.064, z: 0.018, len: 0.032, r: 0.02 };
export const MAIN_X = -0.03;

const Engine: React.FC<{ s: 1 | -1; fan: number; warm: number }> = ({ s, fan, warm }) => (
  <group position={[ENGINE.x, ENGINE.y, ENGINE.z * s]}>
    <Part geom={lathe("cowl", COWL, 28)} color={C.trim} rotation={[0, 0, -Math.PI / 2]} side={THREE.DoubleSide} />
    <Part geom={cyl(0.0162, 0.0162, 0.002, 24)} color={C.dark} rotation={[0, 0, -Math.PI / 2]} position={[0.004, 0, 0]} cast={false} />
    <Part geom={cyl(0.004, 0.012, 0.022, 20)} color={warm > 0.3 ? "#d98a4a" : C.dark} rotation={[0, 0, Math.PI / 2]} position={[-0.042, 0, 0]} cast={false} />
    <group rotation={[fan, 0, 0]} position={[0.014, 0, 0]}>
      {Array.from({ length: 8 }, (_, k) => (
        <group key={k} rotation={[(k * Math.PI) / 4, 0, 0]}>
          <Part geom={box(0.003, 0.0115, 0.006)} color="steel" position={[0, 0.0085, 0]} rotation={[0, 0.5, 0]} cast={false} />
        </group>
      ))}
      <Part geom={ball(0.0045, 14)} color={C.body} position={[0.002, 0, 0]} cast={false} />
      <Part geom={box(0.002, 0.004, 0.0015)} color={C.trim} position={[0.006, 0.002, 0]} cast={false} />
    </group>
    <Part geom={box(0.045, 0.024, 0.006)} color={C.wing} position={[-0.022, 0.028, 0]} />
  </group>
);

const Leg: React.FC<{ x: number; z: number; top: number; k: number }> = ({ x, z, top, k }) => k <= 0.02 ? null : (
  <group position={[x, top, z]} scale={[1, k, 1]}>
    <Part geom={cyl(0.003, 0.003, top - 0.01, 10)} color="steel" position={[0, -(top - 0.01) / 2, 0]} cast={false} />
    {[-1, 1].map((s) => <Part key={s} geom={cyl(0.011, 0.011, 0.007, 20)} color={C.tyre} rotation={[Math.PI / 2, 0, 0]} position={[0, -top + 0.011, s * 0.007]} cast={false} />)}
  </group>
);

export type JetProps = {
  fans?: [number, number]; warm?: [number, number]; gear?: number; noseGear?: number; rat?: number; ratSpin?: number; ratColor?: string;
  rudder?: number; steer?: number; steerColor?: string;
};

export const Jet: React.FC<JetProps> = ({ fans = [0, 0], warm = [0, 0], gear = 1, noseGear = 1, rat = 0, ratSpin = 0, ratColor = "yellow", rudder = 0, steer = 0, steerColor = C.trim }) => (
  <Assembly id="jet">
    <Part geom={lathe("hull", HULL, 36)} color={C.body} rotation={[0, 0, -Math.PI / 2]} position={[0, BODY_Y, 0]} tag={{ id: "jet.hull", hero: true }} />
    {([1, -1] as const).map((s) => (
      <group key={s}>
        {/* cabin windows, a stripe under them and the cockpit glass, laid on the hull's side */}
        {Array.from({ length: 17 }, (_, k) => <Part key={k} geom={box(0.0062, 0.0085, 0.004)} color="#4f6f8c" position={[0.17 - k * 0.0155, BODY_Y + 0.011, s * (R - 0.0022)]} cast={false} />)}
        <Part geom={box(0.275, 0.0065, 0.004)} color={C.trim} position={[0.05, BODY_Y - 0.002, s * (R - 0.0012)]} cast={false} />
        <Part geom={box(0.021, 0.012, 0.015)} color="#3f5a74" position={[0.241, BODY_Y + 0.0195, s * 0.0135]} rotation={[s * 0.62, -s * 0.35, -0.42]} cast={false} />
        <group position={[0, 0.078, 0]} rotation={[-s * 0.07, 0, 0]}>
          <Part geom={blade(`wing${s}`, wingOut(s), 0.007)} color={C.wing} rotation={[Math.PI / 2, 0, 0]} />
          <Part geom={blade(`tip${s}`, [[-0.098, 0.262 * s], [-0.134, 0.262 * s], [-0.146, 0.276 * s], [-0.122, 0.276 * s]], 0.0085)} color={C.trim} rotation={[Math.PI / 2, 0, 0]} cast={false} />
          <group position={[-0.118, 0, s * 0.18]} rotation={[0, s * 0.198, 0]}>
            <group rotation={[0, 0, s * steer * 0.5]}>
              <Part geom={box(0.022, 0.005, 0.08)} color={steerColor} position={[-0.013, 0, 0]} cast={false} />
            </group>
          </group>
        </group>
        <Part geom={blade(`stab${s}`, stabOut(s), 0.005)} color={C.wing} rotation={[Math.PI / 2, 0, 0]} position={[0, 0.1, 0]} />
        <Engine s={s} fan={fans[s === 1 ? 1 : 0]} warm={warm[s === 1 ? 1 : 0]} />
        <Leg x={MAIN_X} z={s * 0.045} top={0.074} k={gear} />
      </group>
    ))}
    <Part geom={blade("fin", FIN, 0.006)} color={C.trim} />
    <group position={[-0.262, 0, 0]} rotation={[0, rudder, 0]}>
      <Part geom={blade("rudder", RUDDER, 0.005)} color={rudder ? steerColor : C.body} cast={false} />
    </group>
    <Leg x={0.2} z={0} top={0.062} k={noseGear} />
    {rat > 0.02 ? (
      <group position={[RAT.x, RAT.y, RAT.z]} rotation={[0, 0, (1 - rat) * -1.45]}>
        <Part geom={cyl(0.003, 0.004, RAT.len, 12)} color="steel" position={[0, -RAT.len / 2, 0]} tag={{ id: "jet.ratleg", touch: ["jet.hull"] }} />
        <group position={[0.006, -RAT.len, 0]} scale={Math.min(1, rat * 1.2)}>
          <Part geom={cyl(0.005, 0.005, 0.016, 14)} color="steel" rotation={[0, 0, Math.PI / 2]} position={[-0.006, 0, 0]} cast={false} />
          <group rotation={[ratSpin, 0, 0]} position={[0.004, 0, 0]}>
            {[0, Math.PI].map((a) => (
              <group key={a} rotation={[a, 0, 0]}><Part geom={box(0.0028, RAT.r - 0.003, 0.0065)} color={ratColor} position={[0, RAT.r / 2 + 0.001, 0]} rotation={[0, 0.55, 0]} cast={false} /></group>
            ))}
            <Part geom={ball(0.005, 14)} color="red" cast={false} />
          </group>
        </group>
      </group>
    ) : null}
  </Assembly>
);

/** The captain's hobby: a slim sailplane with very long wings and no engine at all. Centre at its body. */
export const Glider: React.FC = () => (
  <Assembly id="glider">
    <Part geom={lathe("glHull", [[0, -0.2], [0.004, -0.198], [0.006, -0.1], [0.017, 0], [0.02, 0.06], [0.016, 0.1], [0.007, 0.122], [0, 0.127]], 24)} color={C.body} rotation={[0, 0, -Math.PI / 2]} />
    <Part geom={ball(0.017, 18)} color="#7fb2d6" position={[0.067, 0.008, 0]} scale={[1.9, 0.95, 0.8]} cast={false} />
    {([1, -1] as const).map((s) => (
      <group key={s}>
        <Part geom={blade(`glw${s}`, [[0.035, 0], [-0.012, 0], [-0.004, 0.33 * s], [0.016, 0.33 * s]], 0.004)} color={C.body} rotation={[Math.PI / 2 - s * 0.05, 0, 0]} position={[0, 0.012, 0]} />
        <Part geom={box(0.021, 0.0055, 0.045)} color="red" position={[0.006, 0.028, s * 0.311]} rotation={[-s * 0.05, 0, 0]} cast={false} />
      </group>
    ))}
    <Part geom={blade("glfin", [[-0.15, 0], [-0.178, 0.055], [-0.2, 0.055], [-0.196, 0]], 0.004)} color="red" />
    <Part geom={box(0.022, 0.004, 0.11)} color={C.body} position={[-0.189, 0.057, 0]} />
  </Assembly>
);
