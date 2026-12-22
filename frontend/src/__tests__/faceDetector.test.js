import { describe, expect, it } from "vitest";
import {
  analyzeImageDataForFacePresence,
  detectFaceInVideo,
  evaluateFaceDetection,
} from "../utils/faceDetector";

function makeFrame(width, height, fillFn) {
  const data = new Uint8ClampedArray(width * height * 4);
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const [r, g, b] = fillFn(x, y);
      const idx = (y * width + x) * 4;
      data[idx] = r;
      data[idx + 1] = g;
      data[idx + 2] = b;
      data[idx + 3] = 255;
    }
  }
  return data;
}

describe("faceDetector", () => {
  it("warns when camera is covered or completely dark", () => {
    const dark = makeFrame(80, 60, () => [4, 4, 4]);
    const res = analyzeImageDataForFacePresence(dark, 80, 60);
    expect(res.ok).toBe(false);
    expect(res.code).toBe("camera_covered");
  });

  it("warns when a finger or hand blocks the webcam lens with smooth skin tint", () => {
    const fingerGlow = makeFrame(80, 60, (x, y) => [
      150 + Math.floor((x + y) % 12),
      72,
      54,
    ]);
    const res = analyzeImageDataForFacePresence(fingerGlow, 80, 60);
    expect(res.ok).toBe(false);
    expect(res.code).toBe("camera_covered");
  });

  it("rejects warm beige acoustic ceiling tiles (no false positive)", () => {
    const ceilingTiles = makeFrame(80, 60, (x, y) =>
      x % 20 === 0 || y % 15 === 0 ? [130, 124, 114] : [175, 166, 154]
    );
    const res = analyzeImageDataForFacePresence(ceilingTiles, 80, 60);
    expect(res.ok).toBe(false);
  });

  it("warns when no face appears in an empty bright frame", () => {
    const emptyRoom = makeFrame(80, 60, (x, y) =>
      (x + y) % 10 < 5 ? [70, 120, 185] : [130, 175, 225]
    );
    const res = analyzeImageDataForFacePresence(emptyRoom, 80, 60);
    expect(res.ok).toBe(false);
    expect(res.code).toBe("face_not_detected");
  });

  it("detects centered steady face vs sideways movement, off-center, and head turn", () => {
    const centerBox = [{ x: 240, y: 140, width: 160, height: 200 }];
    const steady = evaluateFaceDetection(centerBox, 640, 480, null, null);
    expect(steady.ok).toBe(true);
    expect(steady.code).toBe("face_verified");

    // Moving sideways beyond baseline threshold
    const shiftedRight = [{ x: 330, y: 140, width: 160, height: 200 }];
    const movedRes = evaluateFaceDetection(shiftedRight, 640, 480, steady.metrics, null);
    expect(movedRes.ok).toBe(false);
    expect(movedRes.code).toBe("face_moved");

    // Moving completely outside center oval
    const farEdge = [{ x: 460, y: 140, width: 150, height: 190 }];
    const edgeRes = evaluateFaceDetection(farEdge, 640, 480, null, null);
    expect(edgeRes.ok).toBe(false);
    expect(edgeRes.code).toBe("face_misaligned");

    // Head turned sideways via facial landmarks (nose offset far from eye midpoint)
    const turnedLandmarks = {
      getLeftEye: () => [{ x: 280, y: 210 }],
      getRightEye: () => [{ x: 360, y: 210 }],
      getNose: () => [
        { x: 355, y: 225 },
        { x: 355, y: 235 },
        { x: 355, y: 245 },
        { x: 355, y: 250 },
      ],
    };
    const turnRes = evaluateFaceDetection(centerBox, 640, 480, steady.metrics, turnedLandmarks);
    expect(turnRes.ok).toBe(false);
    expect(turnRes.code).toBe("head_turned");
  });

  it("warns immediately when camera track is muted", async () => {
    const mutedVideo = {
      readyState: 2,
      videoWidth: 640,
      videoHeight: 480,
      srcObject: { getVideoTracks: () => [{ readyState: "live", muted: true, enabled: true }] },
    };
    const mutedRes = await detectFaceInVideo(mutedVideo, null);
    expect(mutedRes.ok).toBe(false);
    expect(mutedRes.code).toBe("camera_blocked");
  });
});
