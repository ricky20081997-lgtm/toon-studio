import React from "react";
import { World } from "../../src/kit/World";
import { CameraRig } from "../../src/kit/camera";
import { WorkshopSet, BENCH_Y } from "../../src/kit/sets/workshop";
import { Captions } from "../../src/kit/Captions";
import { EndCard } from "../../src/kit/Overlays";
import { cutWhooshes, type Cue } from "../../src/kit/sound";
import type { VideoSpec } from "../../src/kit/video";
import { E, FPS, SHOTS, T } from "./story";

const Scene: React.FC = () => (
  <World shadowBox={1.2} overlay={<>
    <EndCard from={T.lineStart(T.lines - 1)} title="TITLE" />
    <Captions words={T.captions} />
  </>}>
    <CameraRig keys={SHOTS} />
    <WorkshopSet />
  </World>
);

const SOUNDS: Cue[] = [...cutWhooshes(SHOTS)];

export const video: VideoSpec = { id: "gimli-glider", component: Scene, durationInFrames: T.total, fps: FPS, sounds: SOUNDS, music: { mood: "bright" } };
