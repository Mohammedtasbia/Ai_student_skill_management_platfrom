/**
 * Real-time neural-network Face Detection, Head-Turn, Movement & Occlusion Detector.
 * Uses @vladmandic/face-api (TinyFaceDetector + 68-point tiny landmarks) served locally from /models,
 * with stream liveness and lens-occlusion checks.
 */

let faceapiModule = null;
let modelsLoadPromise = null;
let modelsReady = false;
let modelsFailed = false;

/**
 * Lazy-load browser ESM face-api and local TinyFaceDetector + 68-point tiny landmark weights (~278 KB total).
 */
export async function ensureFaceModelsLoaded() {
  if (modelsReady && faceapiModule) return true;
  if (modelsFailed) return false;
  if (!modelsLoadPromise) {
    modelsLoadPromise = import("@vladmandic/face-api/dist/face-api.esm.js")
      .then(async (mod) => {
        faceapiModule = mod;
        await Promise.all([
          mod.nets.tinyFaceDetector.loadFromUri("/models"),
          mod.nets.faceLandmark68TinyNet.loadFromUri("/models"),
        ]);
        modelsReady = true;
        return true;
      })
      .catch(() => {
        modelsFailed = true;
        return false;
      });
  }
  return modelsLoadPromise;
}

/**
 * Pixel-level lens occlusion and empty-frame pre-check.
 */
export function analyzeImageDataForFacePresence(data, width, height) {
  if (!data || !width || !height) {
    return { ok: false, code: "face_not_detected", reason: "Camera frame unavailable." };
  }

  let totalLuma = 0;
  let totalLumaSq = 0;
  let totalEdge = 0;
  let sampleCount = 0;
  let overallSkinPixels = 0;

  let centerSamples = 0;
  let centerSkinPixels = 0;
  let centerEdge = 0;

  const xMin = Math.floor(width * 0.25);
  const xMax = Math.ceil(width * 0.75);
  const yMin = Math.floor(height * 0.15);
  const yMax = Math.ceil(height * 0.85);

  const lumaAt = (x, y) => {
    const idx = (y * width + x) * 4;
    return 0.299 * data[idx] + 0.587 * data[idx + 1] + 0.114 * data[idx + 2];
  };

  for (let y = 0; y < height - 2; y += 2) {
    for (let x = 0; x < width - 2; x += 2) {
      const idx = (y * width + x) * 4;
      const r = data[idx];
      const g = data[idx + 1];
      const b = data[idx + 2];

      const luma = 0.299 * r + 0.587 * g + 0.114 * b;
      const dx = Math.abs(luma - lumaAt(x + 2, y));
      const dy = Math.abs(luma - lumaAt(x, y + 2));
      const edge = dx + dy;

      totalLuma += luma;
      totalLumaSq += luma * luma;
      totalEdge += edge;
      sampleCount += 1;

      const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b;
      const cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;
      // Stricter skin chroma to reject grey/beige ceilings
      const isSkin = luma > 35 && r > g + 8 && cb >= 77 && cb <= 128 && cr >= 135 && cr <= 178;
      if (isSkin) {
        overallSkinPixels += 1;
      }

      if (x >= xMin && x <= xMax && y >= yMin && y <= yMax) {
        centerSamples += 1;
        centerEdge += edge;
        if (isSkin) {
          centerSkinPixels += 1;
        }
      }
    }
  }

  if (sampleCount === 0) {
    return { ok: false, code: "face_not_detected", reason: "Empty camera frame." };
  }

  const avgLuma = totalLuma / sampleCount;
  const variance = Math.max(0, totalLumaSq / sampleCount - avgLuma * avgLuma);
  const stdDev = Math.sqrt(variance);
  const avgEdge = totalEdge / sampleCount;
  const overallSkinRatio = overallSkinPixels / sampleCount;

  if (avgLuma < 28 || stdDev < 9 || avgEdge < 4.2) {
    return {
      ok: false,
      code: "camera_covered",
      reason: "Camera is covered, blocked, or too dark — uncover your camera so your face is visible.",
    };
  }

  if (overallSkinRatio > 0.72 && avgEdge < 10.0) {
    return {
      ok: false,
      code: "camera_covered",
      reason: "Camera lens appears blocked by a hand or object — keep your face clearly visible.",
    };
  }

  const centerSkinRatio = centerSamples > 0 ? centerSkinPixels / centerSamples : 0;
  const avgCenterEdge = centerSamples > 0 ? centerEdge / centerSamples : 0;
  if (centerSkinRatio < 0.06 || avgCenterEdge < 4.0) {
    return {
      ok: false,
      code: "face_not_detected",
      reason: "Face not detected clearly in camera frame — position your face in the center.",
    };
  }

  return { ok: true, code: "face_verified", reason: "Face verified" };
}

function avgPoint(points) {
  if (!points || !points.length) return null;
  let sx = 0;
  let sy = 0;
  for (const p of points) {
    sx += p.x;
    sy += p.y;
  }
  return { x: sx / points.length, y: sy / points.length };
}

/**
 * Evaluate face count, centered alignment, head rotation (yaw/pitch), and movement from baseline.
 */
export function evaluateFaceDetection(boxes, videoWidth, videoHeight, baseline = null, landmarks = null) {
  if (!boxes || boxes.length === 0) {
    return {
      ok: false,
      code: "face_not_detected",
      reason: "No face detected — keep your face centered inside the oval guide.",
    };
  }
  if (boxes.length > 1) {
    return {
      ok: false,
      code: "multiple_faces",
      reason: `Multiple faces detected (${boxes.length}) — only the candidate may appear.`,
    };
  }

  const box = boxes[0];
  const cx = (box.x + box.width / 2) / videoWidth;
  const cy = (box.y + box.height / 2) / videoHeight;
  const wRatio = box.width / videoWidth;
  const hRatio = box.height / videoHeight;

  if (wRatio < 0.12 || hRatio < 0.15) {
    return {
      ok: false,
      code: "face_too_far",
      reason: "Face is too far or partly out of view — move closer and center.",
    };
  }

  if (cx < 0.30 || cx > 0.70 || cy < 0.22 || cy > 0.78) {
    return {
      ok: false,
      code: "face_misaligned",
      reason: "Face moved outside center frame — stay centered inside the oval guide.",
    };
  }

  // Check sideways head turn / vertical head tilt via 68 facial landmarks
  if (landmarks && typeof landmarks.getLeftEye === "function") {
    const leftEye = avgPoint(landmarks.getLeftEye());
    const rightEye = avgPoint(landmarks.getRightEye());
    const nosePts = landmarks.getNose?.() || [];
    const noseTip = nosePts[3] || nosePts[Math.floor(nosePts.length / 2)];
    if (leftEye && rightEye && noseTip) {
      const interEye = Math.hypot(rightEye.x - leftEye.x, rightEye.y - leftEye.y);
      const eyeMidX = (leftEye.x + rightEye.x) / 2;
      const eyeMidY = (leftEye.y + rightEye.y) / 2;
      if (interEye > 4) {
        const yawRatio = Math.abs(noseTip.x - eyeMidX) / interEye;
        const pitchRatio = (noseTip.y - eyeMidY) / interEye;
        if (yawRatio > 0.34) {
          return {
            ok: false,
            code: "head_turned",
            reason: "Head turned sideways — look straight ahead at the screen!",
          };
        }
        if (pitchRatio < 0.16 || pitchRatio > 1.3) {
          return {
            ok: false,
            code: "head_tilted",
            reason: "Head tilted up or down — face the camera directly!",
          };
        }
      }
    }
  }

  // Check movement relative to locked baseline face position
  if (baseline) {
    const dx = Math.abs(cx - baseline.cx);
    const dy = Math.abs(cy - baseline.cy);
    const scaleDiff = Math.abs(wRatio - baseline.wRatio) / Math.max(baseline.wRatio, 0.01);
    if (dx > 0.11 || dy > 0.11 || scaleDiff > 0.28) {
      return {
        ok: false,
        code: "face_moved",
        reason: "Face movement detected — keep your head steady and stay in position!",
      };
    }
  }

  return {
    ok: true,
    code: "face_verified",
    reason: "Face centered & steady",
    metrics: { cx, cy, wRatio },
  };
}

/**
 * Inspect the current <video> frame for stream health, occlusion, real face presence, and movement.
 */
export async function detectFaceInVideo(videoEl, canvasEl, baseline = null) {
  const stream = videoEl?.srcObject;
  if (stream && typeof stream.getVideoTracks === "function") {
    const track = stream.getVideoTracks()[0];
    if (!track || track.readyState === "ended" || track.muted || !track.enabled) {
      return {
        ok: false,
        code: "camera_blocked",
        reason: "Camera video stream is muted, disabled, or hidden — restore camera access.",
      };
    }
  }

  if (!videoEl || videoEl.readyState < 2 || !videoEl.videoWidth || !videoEl.videoHeight) {
    return { ok: true, code: "initializing", reason: "Initializing camera..." };
  }

  // Quick occlusion/darkness pre-check via offscreen canvas
  if (canvasEl) {
    const w = 160;
    const h = 120;
    canvasEl.width = w;
    canvasEl.height = h;
    const ctx = canvasEl.getContext("2d", { willReadFrequently: true });
    if (ctx) {
      ctx.drawImage(videoEl, 0, 0, w, h);
      const frame = ctx.getImageData(0, 0, w, h);
      const occlusionCheck = analyzeImageDataForFacePresence(frame.data, w, h);
      if (occlusionCheck.code === "camera_covered") {
        return occlusionCheck;
      }
    }
  }

  // Primary: Local neural-network TinyFaceDetector + 68-landmark head pose & movement tracking
  const loaded = await ensureFaceModelsLoaded();
  if (loaded && faceapiModule) {
    try {
      const results = await faceapiModule
        .detectAllFaces(
          videoEl,
          new faceapiModule.TinyFaceDetectorOptions({ inputSize: 224, scoreThreshold: 0.45 })
        )
        .withFaceLandmarks(true);

      const boxes = results.map((r) => r.detection.box);
      const landmarks = results.length === 1 ? results[0].landmarks : null;
      return evaluateFaceDetection(
        boxes,
        videoEl.videoWidth,
        videoEl.videoHeight,
        baseline,
        landmarks
      );
    } catch {
      // Fall through to native / canvas fallback on unexpected WebGL glitch
    }
  }

  // Secondary: Native Shape Detection FaceDetector (if enabled in browser)
  if (typeof window !== "undefined" && typeof window.FaceDetector === "function") {
    try {
      const nativeDetector = new window.FaceDetector({ fastMode: true, maxDetectedFaces: 3 });
      const faces = await nativeDetector.detect(videoEl);
      const boxes = (faces || []).map((f) => f.boundingBox);
      return evaluateFaceDetection(boxes, videoEl.videoWidth, videoEl.videoHeight, baseline, null);
    } catch {
      // Fall through
    }
  }

  // Last-resort pixel fallback if neural models couldn't load
  if (canvasEl) {
    const ctx = canvasEl.getContext("2d", { willReadFrequently: true });
    if (ctx) {
      const frame = ctx.getImageData(0, 0, canvasEl.width, canvasEl.height);
      return analyzeImageDataForFacePresence(frame.data, canvasEl.width, canvasEl.height);
    }
  }

  return { ok: true, code: "initializing", reason: "Camera active" };
}
