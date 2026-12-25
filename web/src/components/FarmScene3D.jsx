import React, { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";

function hasWebGL() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") || canvas.getContext("webgl"))
    );
  } catch {
    return false;
  }
}

class SceneErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}

/* -------------------------------------------------------------------------- */
/*  High-Detail Cracked Dry Clay & Natural Soil PBR Maps + Pollen Soft Dot    */
/* -------------------------------------------------------------------------- */

function createCrackedSoilMaps() {
  const size = 512;
  const albedoCanvas = document.createElement("canvas");
  albedoCanvas.width = size;
  albedoCanvas.height = size;
  const ctxA = albedoCanvas.getContext("2d");

  const bumpCanvas = document.createElement("canvas");
  bumpCanvas.width = size;
  bumpCanvas.height = size;
  const ctxB = bumpCanvas.getContext("2d");

  // Warm dry sun-baked earth base (appears pale warm brown where vertex-tint is bright,
  // darkening naturally into fertile dark loam where radial moisture passes)
  ctxA.fillStyle = "#9b7e5d";
  ctxA.fillRect(0, 0, size, size);

  ctxB.fillStyle = "#a2a2a2";
  ctxB.fillRect(0, 0, size, size);

  // Subtle macro tonal variation + gentle plow line
  for (let y = 0; y < size; y += 2) {
    const furrow = Math.sin((y / size) * Math.PI * 10) * 0.5 + 0.5;
    ctxA.fillStyle = `rgba(68, 49, 31, ${(1 - furrow) * 0.16})`;
    ctxA.fillRect(0, y, size, 2);
    const bVal = Math.round(135 + furrow * 34);
    ctxB.fillStyle = `rgba(${bVal},${bVal},${bVal},0.35)`;
    ctxB.fillRect(0, y, size, 2);
  }

  let seed = 4391;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };

  // Seamless Voronoi cracked-clay network using squared distance in inner loop (fast <25ms mount)
  const gridN = 8;
  const cellSize = size / gridN;
  const sites = [];
  for (let gy = 0; gy < gridN; gy += 1) {
    for (let gx = 0; gx < gridN; gx += 1) {
      sites.push({
        x: (gx + 0.18 + rand() * 0.64) * cellSize,
        y: (gy + 0.18 + rand() * 0.64) * cellSize,
      });
    }
  }

  const imgA = ctxA.getImageData(0, 0, size, size);
  const imgB = ctxB.getImageData(0, 0, size, size);
  const dataA = imgA.data;
  const dataB = imgB.data;

  for (let py = 0; py < size; py += 1) {
    const gy = Math.floor(py / cellSize);
    for (let px = 0; px < size; px += 1) {
      const gx = Math.floor(px / cellSize);
      let dSq1 = 1e12;
      let dSq2 = 1e12;

      for (let oy = -1; oy <= 1; oy += 1) {
        const ny = (gy + oy + gridN) % gridN;
        const wrapY = gy + oy < 0 ? -size : gy + oy >= gridN ? size : 0;
        for (let ox = -1; ox <= 1; ox += 1) {
          const nx = (gx + ox + gridN) % gridN;
          const wrapX = gx + ox < 0 ? -size : gx + ox >= gridN ? size : 0;
          const s = sites[ny * gridN + nx];
          const dx = px - (s.x + wrapX);
          const dy = py - (s.y + wrapY);
          const dSq = dx * dx + dy * dy;
          if (dSq < dSq1) {
            dSq2 = dSq1;
            dSq1 = dSq;
          } else if (dSq < dSq2) {
            dSq2 = dSq;
          }
        }
      }

      const wobble =
        Math.sin(px * 0.12 + py * 0.09) * 1.1 + Math.cos(py * 0.16 - px * 0.08) * 0.8;
      const edge = Math.sqrt(dSq2) - Math.sqrt(dSq1) + wobble * 0.5;
      if (edge < 3.1) {
        const idx = (py * size + px) * 4;
        const crackStrength = 1 - Math.max(0, edge) / 3.1;
        const dark = 1 - crackStrength * 0.72;
        dataA[idx] = Math.round(dataA[idx] * dark);
        dataA[idx + 1] = Math.round(dataA[idx + 1] * dark);
        dataA[idx + 2] = Math.round(dataA[idx + 2] * dark);

        const bumpVal = Math.max(12, Math.round(dataB[idx] * (1 - crackStrength * 0.88)));
        dataB[idx] = bumpVal;
        dataB[idx + 1] = bumpVal;
        dataB[idx + 2] = bumpVal;
      }
    }
  }
  ctxA.putImageData(imgA, 0, 0);
  ctxB.putImageData(imgB, 0, 0);

  // Fine mineral soil grit, dry clay flakes, and pebbles for macro realism
  for (let i = 0; i < 6500; i += 1) {
    const x = rand() * size;
    const y = rand() * size;
    const r = 0.5 + rand() * 1.6;
    const roll = rand();
    if (roll < 0.38) {
      ctxA.fillStyle = "rgba(44, 30, 18, 0.38)";
      ctxB.fillStyle = "rgba(65, 65, 65, 0.3)";
    } else if (roll < 0.75) {
      ctxA.fillStyle = "rgba(184, 154, 118, 0.32)";
      ctxB.fillStyle = "rgba(235, 235, 235, 0.28)";
    } else {
      ctxA.fillStyle = "rgba(130, 102, 70, 0.32)";
      ctxB.fillStyle = "rgba(190, 190, 190, 0.22)";
    }
    ctxA.beginPath();
    ctxA.arc(x, y, r, 0, Math.PI * 2);
    ctxA.fill();

    ctxB.beginPath();
    ctxB.arc(x, y, r * 0.9, 0, Math.PI * 2);
    ctxB.fill();
  }

  const map = new THREE.CanvasTexture(albedoCanvas);
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(18, 18);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;

  const bumpMap = new THREE.CanvasTexture(bumpCanvas);
  bumpMap.wrapS = THREE.RepeatWrapping;
  bumpMap.wrapT = THREE.RepeatWrapping;
  bumpMap.repeat.set(18, 18);
  bumpMap.anisotropy = 8;

  return { map, bumpMap };
}

function createSoftGlowTexture() {
  const size = 128;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  const grad = ctx.createRadialGradient(64, 64, 2, 64, 64, 64);
  grad.addColorStop(0, "rgba(255,252,232,1)");
  grad.addColorStop(0.35, "rgba(255,244,194,0.45)");
  grad.addColorStop(1, "rgba(255,240,180,0)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, size, size);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/* -------------------------------------------------------------------------- */
/*  Natural Plant Blade Geometries                                            */
/* -------------------------------------------------------------------------- */

function createArchedCropBladeGeo() {
  const segsY = 12;
  const segsX = 4;
  const positions = [];
  const colors = [];
  const indices = [];
  const sheath = new THREE.Color("#26481c");
  const mid = new THREE.Color("#3f6f2b");
  const tip = new THREE.Color("#69933c");

  for (let iy = 0; iy <= segsY; iy += 1) {
    const t = iy / segsY;
    const width = Math.sin(Math.pow(t, 0.65) * Math.PI) * 0.11 + (1 - t) * 0.018;
    const outZ = Math.pow(t, 1.38) * 1.05;
    const upY = t * 0.96 - Math.pow(t, 2.25) * 0.54;
    const c = new THREE.Color().lerpColors(
      t < 0.5 ? sheath : mid,
      t < 0.5 ? mid : tip,
      t < 0.5 ? t * 2 : (t - 0.5) * 2
    );
    for (let ix = 0; ix <= segsX; ix += 1) {
      const u = (ix / segsX - 0.5) * 2;
      positions.push(u * width, upY + Math.abs(u) * 0.018, outZ);
      colors.push(c.r, c.g, c.b);
    }
  }
  const row = segsX + 1;
  for (let iy = 0; iy < segsY; iy += 1) {
    for (let ix = 0; ix < segsX; ix += 1) {
      const a = iy * row + ix;
      const b = a + 1;
      const d = (iy + 1) * row + ix;
      const e = d + 1;
      indices.push(a, d, b, b, d, e);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function createSeedlingLeafGeo() {
  const segsY = 10;
  const segsX = 4;
  const positions = [];
  const colors = [];
  const indices = [];
  const base = new THREE.Color("#2a541e");
  const blade = new THREE.Color("#4b8432");
  const tip = new THREE.Color("#73a241");

  for (let iy = 0; iy <= segsY; iy += 1) {
    const t = iy / segsY;
    const width = Math.sin(Math.pow(t, 0.72) * Math.PI) * 0.22 + (1 - t) * 0.02;
    const outZ = Math.pow(t, 1.2) * 0.9;
    const upY = t * 0.65 - Math.pow(t, 2.05) * 0.36;
    const c = new THREE.Color().lerpColors(
      t < 0.55 ? base : blade,
      t < 0.55 ? blade : tip,
      t < 0.55 ? t / 0.55 : (t - 0.55) / 0.45
    );
    for (let ix = 0; ix <= segsX; ix += 1) {
      const u = (ix / segsX - 0.5) * 2;
      positions.push(u * width, upY + Math.abs(u) * 0.03, outZ);
      colors.push(c.r, c.g, c.b);
    }
  }
  const row = segsX + 1;
  for (let iy = 0; iy < segsY; iy += 1) {
    for (let ix = 0; ix < segsX; ix += 1) {
      const a = iy * row + ix;
      const b = a + 1;
      const d = (iy + 1) * row + ix;
      const e = d + 1;
      indices.push(a, d, b, b, d, e);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function fieldElevation(x, z) {
  const distFromHero = Math.sqrt(x * x + z * z);
  const heroFlatBlend = THREE.MathUtils.smoothstep(distFromHero, 0.8, 3.2);
  const rollingHills =
    z < -16
      ? (Math.sin(x * 0.11) * Math.cos(z * 0.09) * 1.4 + (-z - 16) * 0.13) * heroFlatBlend
      : 0;
  const microUndulation = Math.sin(x * 0.16) * Math.cos(z * 0.14) * 0.22 * heroFlatBlend;
  const plowFurrow = z > -18 && z < 16 ? Math.sin(z * 2.0) * 0.045 * heroFlatBlend : 0;
  return rollingHills + microUndulation + plowFurrow;
}

/* -------------------------------------------------------------------------- */
/*  Consistent Golden-Daylight Sky Dome                                       */
/* -------------------------------------------------------------------------- */

const DAYLIGHT_SKY_VERT = `
  varying vec3 vWorldDir;
  void main() {
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vWorldDir = normalize(position);
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const DAYLIGHT_SKY_FRAG = `
  uniform vec3 uTopColor;
  uniform vec3 uMidColor;
  uniform vec3 uHorizonColor;
  uniform vec3 uSunDir;
  uniform vec3 uSunColor;
  uniform float uOvercast;
  varying vec3 vWorldDir;
  void main() {
    vec3 dir = normalize(vWorldDir);
    float h = clamp(dir.y, 0.0, 1.0);
    vec3 clearSky = mix(uHorizonColor, uMidColor, smoothstep(0.0, 0.24, h));
    clearSky = mix(clearSky, uTopColor, smoothstep(0.2, 0.88, h));
    vec3 overcastSky = mix(vec3(0.45, 0.50, 0.55), vec3(0.24, 0.29, 0.35), smoothstep(0.0, 0.78, h));
    vec3 sky = mix(clearSky, overcastSky, uOvercast);
    float sunDot = max(dot(dir, normalize(uSunDir)), 0.0);
    float sunVis = 1.0 - uOvercast * 0.92;
    float mie = pow(sunDot, 12.0) * 0.36 * sunVis;
    float disc = smoothstep(0.9975, 0.9994, sunDot) * 1.25 * sunVis;
    vec3 col = sky + uSunColor * (mie + disc);
    gl_FragColor = vec4(col, 1.0);
  }
`;

function computeRainFactor(p) {
  // Smooth bell curve unmistakably visible throughout Stage 2 (0.25 -> 0.55)
  const rise = THREE.MathUtils.smoothstep(p, 0.22, 0.3);
  const fall = 1.0 - THREE.MathUtils.smoothstep(p, 0.5, 0.59);
  return THREE.MathUtils.clamp(rise * fall, 0, 1);
}

function GoldenDaylightSky({ dampedScrollRef }) {
  const uniforms = useMemo(
    () => ({
      uTopColor: { value: new THREE.Color("#3c73ad") },
      uMidColor: { value: new THREE.Color("#88b4da") },
      uHorizonColor: { value: new THREE.Color("#e8d9bc") },
      uSunDir: { value: new THREE.Vector3(14, 10.5, -24).normalize() },
      uSunColor: { value: new THREE.Color("#ffe5ad") },
      uOvercast: { value: 0.0 },
    }),
    []
  );

  useFrame(() => {
    const p = THREE.MathUtils.clamp(dampedScrollRef.current, 0, 1);
    uniforms.uOvercast.value = computeRainFactor(p) * 0.9;
  });

  return (
    <mesh scale={[110, 110, 110]}>
      <sphereGeometry args={[1, 32, 24]} />
      <shaderMaterial
        vertexShader={DAYLIGHT_SKY_VERT}
        fragmentShader={DAYLIGHT_SKY_FRAG}
        uniforms={uniforms}
        side={THREE.BackSide}
        depthWrite={false}
      />
    </mesh>
  );
}

/* -------------------------------------------------------------------------- */
/*  Camera-Relative Falling Rain (Dense Streaks + 3D Ribbons for HiDPI)       */
/* -------------------------------------------------------------------------- */

function MidScrollRainStreaks({ dampedScrollRef }) {
  const { camera } = useThree();
  const rainRef = useRef(null);
  const matRef = useRef(null);
  const ribbonRef = useRef(null);
  const ribbonMatRef = useRef(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);

  const lineCount = 1600;
  const ribbonCount = 380;

  const lineSeeds = useMemo(() => {
    const arr = [];
    let seed = 319;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let i = 0; i < lineCount; i += 1) {
      arr.push({
        ox: (rand() - 0.5) * 11,
        oy: (rand() - 0.5) * 8,
        oz: (rand() - 0.5) * 11,
        speed: 9.5 + rand() * 5.0,
        len: 0.36 + rand() * 0.28,
      });
    }
    return arr;
  }, []);

  const ribbonSeeds = useMemo(() => {
    const arr = [];
    let seed = 521;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let i = 0; i < ribbonCount; i += 1) {
      arr.push({
        ox: (rand() - 0.5) * 9.5,
        oy: (rand() - 0.5) * 7.0,
        oz: (rand() - 0.5) * 9.5,
        speed: 10.5 + rand() * 4.5,
        len: 0.34 + rand() * 0.26,
        thick: 0.006 + rand() * 0.006,
      });
    }
    return arr;
  }, []);

  const positions = useMemo(() => new Float32Array(lineCount * 6), []);

  useFrame((_, delta) => {
    const p = THREE.MathUtils.clamp(dampedScrollRef.current, 0, 1);
    const rainAmt = computeRainFactor(p);

    const visible = rainAmt > 0.02;
    if (rainRef.current && matRef.current) {
      rainRef.current.visible = visible;
      matRef.current.opacity = rainAmt * 0.72;
    }
    if (ribbonRef.current && ribbonMatRef.current) {
      ribbonRef.current.visible = visible;
      ribbonMatRef.current.opacity = rainAmt * 0.65;
    }
    if (!visible) return;

    const cx = camera.position.x * 0.72;
    const cy = Math.max(1.8, camera.position.y * 0.85 + 1.1);
    const cz = camera.position.z * 0.68 - 1.2;

    if (rainRef.current) {
      const attr = rainRef.current.geometry.attributes.position;
      for (let i = 0; i < lineCount; i += 1) {
        const d = lineSeeds[i];
        d.oy -= d.speed * delta;
        d.ox -= 1.8 * delta;
        if (d.oy < -4.0) d.oy += 8.0;
        if (d.ox < -5.5) d.ox += 11.0;

        const wx = cx + d.ox;
        const wy = cy + d.oy;
        const wz = cz + d.oz;
        const idx = i * 6;
        attr.array[idx] = wx;
        attr.array[idx + 1] = wy;
        attr.array[idx + 2] = wz;
        attr.array[idx + 3] = wx - 0.11;
        attr.array[idx + 4] = wy - d.len;
        attr.array[idx + 5] = wz;
      }
      attr.needsUpdate = true;
    }

    if (ribbonRef.current) {
      for (let i = 0; i < ribbonCount; i += 1) {
        const r = ribbonSeeds[i];
        r.oy -= r.speed * delta;
        r.ox -= 1.9 * delta;
        if (r.oy < -3.5) r.oy += 7.0;
        if (r.ox < -4.75) r.ox += 9.5;

        dummy.position.set(cx + r.ox, cy + r.oy, cz + r.oz);
        dummy.rotation.set(0, 0, -0.19);
        dummy.scale.set(r.thick, r.len, r.thick);
        dummy.updateMatrix();
        ribbonRef.current.setMatrixAt(i, dummy.matrix);
      }
      ribbonRef.current.instanceMatrix.needsUpdate = true;
    }
  });

  return (
    <group>
      <lineSegments ref={rainRef} visible={false}>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            count={lineCount * 2}
            array={positions}
            itemSize={3}
          />
        </bufferGeometry>
        <lineBasicMaterial
          ref={matRef}
          color="#e2f0ff"
          transparent
          opacity={0}
          depthWrite={false}
        />
      </lineSegments>

      <instancedMesh ref={ribbonRef} args={[null, null, ribbonCount]} visible={false}>
        <cylinderGeometry args={[1, 0.35, 1, 4]} />
        <meshBasicMaterial
          ref={ribbonMatRef}
          color="#eef6ff"
          transparent
          opacity={0}
          depthWrite={false}
        />
      </instancedMesh>
    </group>
  );
}

/* -------------------------------------------------------------------------- */
/*  Cracked Dry Terrain Darkening Smoothly in a Radial Wave Around the Sprout */
/* -------------------------------------------------------------------------- */

function DryToMoistFarmTerrain({ dampedScrollRef }) {
  const matRef = useRef(null);
  const lastSpreadRef = useRef(-1);
  const { map, bumpMap } = useMemo(() => createCrackedSoilMaps(), []);

  const { geometry, radialDistances } = useMemo(() => {
    const geo = new THREE.PlaneGeometry(92, 86, 120, 110);
    geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position;
    const colors = new Float32Array(pos.count * 3);
    const dists = new Float32Array(pos.count);

    for (let i = 0; i < pos.count; i += 1) {
      const x = pos.getX(i);
      const z = pos.getZ(i);
      pos.setY(i, fieldElevation(x, z));

      // Precompute organic-edged distance from center seedling (0,0)
      const angle = Math.atan2(z, x);
      const edgeNoise = Math.sin(angle * 5.0) * 0.45 + Math.cos(x * 0.45 + z * 0.35) * 0.55;
      dists[i] = Math.sqrt(x * x + z * z) + edgeNoise;

      // Initialize bright dry earth vertex tint
      colors[i * 3] = 0.96;
      colors[i * 3 + 1] = 0.9;
      colors[i * 3 + 2] = 0.8;
    }

    geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
    geo.computeVertexNormals();
    return { geometry: geo, radialDistances: dists };
  }, []);

  useFrame(() => {
    const p = THREE.MathUtils.clamp(dampedScrollRef.current, 0, 1);

    // Stage 1 (0..0.22): Dry sun-baked cracked land
    // Stage 2 (0.22..0.55): Soil darkens visibly across the field as rain falls
    // Stage 3..4 (0.55..0.90): Deep fertile damp loam spans the full horizon
    const moistProgress = THREE.MathUtils.smoothstep(p, 0.2, 0.72);
    const moistureRadius = moistProgress <= 0.001 ? -2.0 : THREE.MathUtils.lerp(0.35, 38.0, Math.pow(moistProgress, 1.1));
    const rainAmt = computeRainFactor(p);

    if (Math.abs(moistureRadius - lastSpreadRef.current) > 0.04 || rainAmt > 0.02) {
      lastSpreadRef.current = moistureRadius;
      const colorAttr = geometry.attributes.color;
      const arr = colorAttr.array;

      for (let i = 0; i < radialDistances.length; i += 1) {
        const d = radialDistances[i];
        const wet = THREE.MathUtils.clamp(1.0 - (d - moistureRadius) / 2.2, 0.0, 1.0);
        const wetSmooth = Math.max(wet * wet * (3 - 2 * wet), rainAmt * 0.45);

        const horizonBlend = THREE.MathUtils.clamp((d - 22.0) / 14.0, 0.0, 0.7);
        const dryR = THREE.MathUtils.lerp(0.96, 0.52, horizonBlend);
        const dryG = THREE.MathUtils.lerp(0.9, 0.56, horizonBlend);
        const dryB = THREE.MathUtils.lerp(0.8, 0.36, horizonBlend);

        // Dark moist rain-soaked loam
        arr[i * 3] = THREE.MathUtils.lerp(dryR, 0.28, wetSmooth);
        arr[i * 3 + 1] = THREE.MathUtils.lerp(dryG, 0.22, wetSmooth);
        arr[i * 3 + 2] = THREE.MathUtils.lerp(dryB, 0.16, wetSmooth);
      }
      colorAttr.needsUpdate = true;
    }

    if (matRef.current) {
      const baseRough = THREE.MathUtils.lerp(0.96, 0.62, THREE.MathUtils.smoothstep(p, 0.22, 0.6));
      matRef.current.roughness = THREE.MathUtils.lerp(baseRough, 0.28, rainAmt * 0.9);
      matRef.current.metalness = THREE.MathUtils.lerp(0.03, 0.15, rainAmt);
    }
  });

  return (
    <mesh geometry={geometry} receiveShadow>
      <meshStandardMaterial
        ref={matRef}
        map={map}
        bumpMap={bumpMap}
        bumpScale={0.28}
        vertexColors
        roughness={0.96}
        metalness={0.03}
      />
    </mesh>
  );
}

/* -------------------------------------------------------------------------- */
/*  Hero Close-Up Seedling + Radial Expanding Wave of Farm Crops              */
/* -------------------------------------------------------------------------- */

function HeroSeedling({ dampedScrollRef }) {
  const leafGeo = useMemo(() => createSeedlingLeafGeo(), []);
  const groupRef = useRef(null);
  const stemRef = useRef(null);
  const leavesRef = useRef([]);

  const leafConfigs = useMemo(
    () => [
      { yaw: 0.4, pitch: 0.48, hFrac: 0.42, baseScale: 0.22, startP: 0.0, windPhase: 0.1 },
      { yaw: Math.PI + 0.45, pitch: 0.5, hFrac: 0.44, baseScale: 0.22, startP: 0.0, windPhase: 1.4 },
      { yaw: 1.9, pitch: 0.42, hFrac: 0.62, baseScale: 0.36, startP: 0.14, windPhase: 2.3 },
      { yaw: 4.9, pitch: 0.44, hFrac: 0.68, baseScale: 0.38, startP: 0.18, windPhase: 3.1 },
      { yaw: 0.95, pitch: 0.36, hFrac: 0.84, baseScale: 0.44, startP: 0.25, windPhase: 4.2 },
      { yaw: 3.9, pitch: 0.38, hFrac: 0.9, baseScale: 0.46, startP: 0.3, windPhase: 5.0 },
    ],
    []
  );

  useFrame(({ clock }) => {
    const p = THREE.MathUtils.clamp(dampedScrollRef.current, 0, 1);
    const t = clock.getElapsedTime();

    // Hero seedling starts as a small delicate green sprout at p=0 and grows tall across stages 1-4
    const grow = THREE.MathUtils.smoothstep(p, 0.0, 0.65);
    const height = THREE.MathUtils.lerp(0.11, 1.15, Math.pow(grow, 0.82));
    const windAmp = 0.025 + THREE.MathUtils.smoothstep(p, 0.45, 0.95) * 0.07;
    const swayX = Math.sin(t * 1.8) * windAmp;

    if (groupRef.current) {
      groupRef.current.rotation.z = swayX * 0.5;
    }

    if (stemRef.current) {
      stemRef.current.position.y = height * 0.5;
      stemRef.current.scale.set(
        THREE.MathUtils.lerp(0.45, 1.1, grow),
        height,
        THREE.MathUtils.lerp(0.45, 1.1, grow)
      );
    }

    leafConfigs.forEach((cfg, idx) => {
      const leaf = leavesRef.current[idx];
      if (!leaf) return;
      const open = THREE.MathUtils.smoothstep(p, cfg.startP, cfg.startP + 0.36);
      const s = THREE.MathUtils.lerp(cfg.startP === 0 ? 0.14 : 0.001, cfg.baseScale, open);
      leaf.visible = s > 0.005;
      leaf.position.y = height * cfg.hFrac;
      leaf.rotation.x =
        THREE.MathUtils.lerp(0.18, cfg.pitch, open) +
        Math.sin(t * 2.1 + cfg.windPhase) * windAmp * 1.3;
      leaf.rotation.y = cfg.yaw;
      leaf.scale.setScalar(s);
    });
  });

  return (
    <group ref={groupRef} position={[0, 0, 0]}>
      <mesh ref={stemRef} castShadow receiveShadow>
        <cylinderGeometry args={[0.013, 0.024, 1, 8]} />
        <meshStandardMaterial color="#3b6e28" roughness={0.62} />
      </mesh>
      {leafConfigs.map((cfg, idx) => (
        <mesh
          key={`hero-leaf-${idx}`}
          ref={(el) => {
            leavesRef.current[idx] = el;
          }}
          geometry={leafGeo}
          rotation={[cfg.pitch, cfg.yaw, 0, "YXZ"]}
          castShadow
          receiveShadow
        >
          <meshStandardMaterial vertexColors side={THREE.DoubleSide} roughness={0.55} />
        </mesh>
      ))}
    </group>
  );
}

function SpreadingFarmCanopy({ dampedScrollRef }) {
  const bladeGeo = useMemo(() => createArchedCropBladeGeo(), []);
  const stalkMeshRef = useRef(null);
  const bladeMeshRef = useRef(null);
  const headMeshRef = useRef(null);

  const dummy = useMemo(() => new THREE.Object3D(), []);
  const tmpColor = useMemo(() => new THREE.Color(), []);

  const fieldData = useMemo(() => {
    const stalks = [];
    const blades = [];
    const heads = [];

    let seed = 883;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };

    // Dense farmland rows surrounding the center hero sprout (skipping r < 0.7m so macro sprout stands solo)
    for (let rowZ = -18.5; rowZ <= 12.5; rowZ += 1.45) {
      for (let colX = -19.5; colX <= 19.5; colX += 1.25) {
        const x = colX + (rand() - 0.5) * 0.48;
        const z = rowZ + (rand() - 0.5) * 0.44;
        const dist = Math.sqrt(x * x + z * z);
        if (dist < 0.78 || dist > 25.0) continue;

        const y = fieldElevation(x, z);
        const phase = rand() * Math.PI * 2;
        const maxH = 1.05 + rand() * 0.58;

        // Concentric wave trigger: inner ring starts sprouting at p=0.22, far perimeter at p=0.62
        const distNorm = THREE.MathUtils.clamp((dist - 0.78) / 23.0, 0, 1);
        const startP = 0.21 + distNorm * 0.41 + rand() * 0.04;

        stalks.push({ x, y, z, maxH, phase, startP });
        heads.push({ x, y, z, maxH, phase, startP });

        const bCount = 4;
        for (let b = 0; b < bCount; b += 1) {
          blades.push({
            x,
            y,
            z,
            maxH,
            hFrac: 0.24 + (b / bCount) * 0.64,
            yaw: b * 2.3999 + rand() * 0.5,
            pitch: 0.4 + (1 - b / bCount) * 0.42,
            scale: 0.68 + rand() * 0.38,
            phase: phase + b * 0.5,
            startP: startP + (b / bCount) * 0.08,
          });
        }
      }
    }

    return { stalks, blades, heads };
  }, []);

  useFrame(({ clock }) => {
    const p = THREE.MathUtils.clamp(dampedScrollRef.current, 0, 1);
    const t = clock.getElapsedTime();

    const showSurrounding = p >= 0.19;
    const windAmp = 0.03 + THREE.MathUtils.smoothstep(p, 0.5, 1.0) * 0.11;
    const horizonGold = THREE.MathUtils.smoothstep(p, 0.78, 1.0);

    const lushLeaf = new THREE.Color("#3b6b28");
    const harvestLeaf = new THREE.Color("#6b832d");
    const leafTint = tmpColor.lerpColors(lushLeaf, harvestLeaf, horizonGold);

    if (stalkMeshRef.current) {
      stalkMeshRef.current.visible = showSurrounding;
      if (showSurrounding) {
        const { stalks } = fieldData;
        const stalkTint = new THREE.Color("#2e5520").lerp(new THREE.Color("#566b27"), horizonGold);
        for (let i = 0; i < stalks.length; i += 1) {
          const st = stalks[i];
          const lg = THREE.MathUtils.smoothstep(p, st.startP, st.startP + 0.32);
          if (lg <= 0.005) {
            dummy.scale.set(0.001, 0.001, 0.001);
            dummy.position.set(st.x, st.y - 1, st.z);
          } else {
            const h = THREE.MathUtils.lerp(0.08, st.maxH, Math.pow(lg, 0.85));
            const gust = Math.sin(t * 1.9 - st.x * 0.26 - st.z * 0.2 + st.phase * 0.3);
            const swayX = gust * windAmp * lg;
            const swayZ = Math.cos(t * 1.3 - st.z * 0.24) * windAmp * 0.55 * lg;
            const rad = THREE.MathUtils.lerp(0.35, 0.85, lg);

            dummy.position.set(st.x, st.y + h * 0.5, st.z);
            dummy.rotation.set(swayZ, st.phase, swayX);
            dummy.scale.set(rad, h, rad);
          }
          dummy.updateMatrix();
          stalkMeshRef.current.setMatrixAt(i, dummy.matrix);
          stalkMeshRef.current.setColorAt(i, stalkTint);
        }
        stalkMeshRef.current.instanceMatrix.needsUpdate = true;
        if (stalkMeshRef.current.instanceColor) stalkMeshRef.current.instanceColor.needsUpdate = true;
      }
    }

    if (bladeMeshRef.current) {
      bladeMeshRef.current.visible = showSurrounding;
      if (showSurrounding) {
        const { blades } = fieldData;
        for (let i = 0; i < blades.length; i += 1) {
          const b = blades[i];
          const lg = THREE.MathUtils.smoothstep(p, b.startP, b.startP + 0.28);
          if (lg <= 0.01) {
            dummy.scale.set(0.001, 0.001, 0.001);
            dummy.position.set(b.x, b.y - 1, b.z);
          } else {
            const curH = THREE.MathUtils.lerp(0.08, b.maxH, Math.pow(lg, 0.85));
            const sc = THREE.MathUtils.lerp(0.15, b.scale, lg);
            const flutter = Math.sin(t * 2.15 - b.x * 0.26 + b.phase) * windAmp * 0.9 * lg;

            dummy.position.set(b.x, b.y + curH * b.hFrac, b.z);
            dummy.rotation.set(
              THREE.MathUtils.lerp(0.18, b.pitch, lg) + flutter,
              b.yaw,
              0,
              "YXZ"
            );
            dummy.scale.set(sc, sc, sc);
          }
          dummy.updateMatrix();
          bladeMeshRef.current.setMatrixAt(i, dummy.matrix);
          bladeMeshRef.current.setColorAt(i, leafTint);
        }
        bladeMeshRef.current.instanceMatrix.needsUpdate = true;
        if (bladeMeshRef.current.instanceColor) bladeMeshRef.current.instanceColor.needsUpdate = true;
      }
    }

    if (headMeshRef.current) {
      const headVis = horizonGold > 0.02;
      headMeshRef.current.visible = headVis;
      if (headVis) {
        const { heads } = fieldData;
        const headColor = new THREE.Color("#b4a442").lerp(new THREE.Color("#d4a438"), horizonGold);
        for (let i = 0; i < heads.length; i += 1) {
          const hd = heads[i];
          const lg = THREE.MathUtils.smoothstep(p, hd.startP, hd.startP + 0.32);
          const hs = lg * horizonGold;
          if (hs <= 0.02) {
            dummy.scale.set(0.001, 0.001, 0.001);
            dummy.position.set(hd.x, hd.y - 1, hd.z);
          } else {
            const curH = THREE.MathUtils.lerp(0.08, hd.maxH, Math.pow(lg, 0.85));
            const gust = Math.sin(t * 1.9 - hd.x * 0.26 - hd.z * 0.2 + hd.phase * 0.3);
            const sway = gust * windAmp * 1.15;
            dummy.position.set(hd.x, hd.y + curH + 0.07 * hs, hd.z);
            dummy.rotation.set(sway * 0.4, hd.phase, sway);
            dummy.scale.set(0.62 * hs, 1.1 * hs, 0.62 * hs);
          }
          dummy.updateMatrix();
          headMeshRef.current.setMatrixAt(i, dummy.matrix);
          headMeshRef.current.setColorAt(i, headColor);
        }
        headMeshRef.current.instanceMatrix.needsUpdate = true;
        if (headMeshRef.current.instanceColor) headMeshRef.current.instanceColor.needsUpdate = true;
      }
    }
  });

  return (
    <group>
      <instancedMesh ref={stalkMeshRef} args={[null, null, fieldData.stalks.length]} visible={false} castShadow>
        <cylinderGeometry args={[0.022, 0.042, 1, 7]} />
        <meshStandardMaterial roughness={0.76} />
      </instancedMesh>

      <instancedMesh
        ref={bladeMeshRef}
        args={[bladeGeo, null, fieldData.blades.length]}
        visible={false}
        castShadow
        receiveShadow
      >
        <meshStandardMaterial vertexColors side={THREE.DoubleSide} roughness={0.6} />
      </instancedMesh>

      <instancedMesh ref={headMeshRef} args={[null, null, fieldData.heads.length]} visible={false} castShadow>
        <capsuleGeometry args={[0.048, 0.22, 5, 8]} />
        <meshStandardMaterial roughness={0.58} />
      </instancedMesh>
    </group>
  );
}

/* -------------------------------------------------------------------------- */
/*  Subtle Floating Sunlit Pollen Dust Motes Across Field                      */
/* -------------------------------------------------------------------------- */

function PollenDustParticles({ dampedScrollRef, glowTex }) {
  const pointsRef = useRef(null);
  const matRef = useRef(null);
  const count = 240;

  const basePos = useMemo(() => {
    const arr = new Float32Array(count * 3);
    let seed = 617;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let i = 0; i < count; i += 1) {
      arr[i * 3] = (rand() - 0.5) * 32;
      arr[i * 3 + 1] = 0.2 + rand() * 5.2;
      arr[i * 3 + 2] = (rand() - 0.5) * 28 - 2;
    }
    return arr;
  }, []);

  useFrame(({ clock }) => {
    const p = THREE.MathUtils.clamp(dampedScrollRef.current, 0, 1);
    const t = clock.getElapsedTime();

    if (matRef.current) {
      matRef.current.opacity = THREE.MathUtils.lerp(0.14, 0.65, THREE.MathUtils.smoothstep(p, 0.35, 0.85));
    }
    if (pointsRef.current) {
      const posAttr = pointsRef.current.geometry.attributes.position;
      const breezeSpeed = 0.4 + p * 0.9;
      for (let i = 0; i < count; i += 1) {
        const bx = basePos[i * 3];
        const by = basePos[i * 3 + 1];
        const bz = basePos[i * 3 + 2];
        const driftX = ((bx + t * breezeSpeed + 16) % 32) - 16;
        const bobY = by + Math.sin(t * 0.95 + i * 0.6) * 0.25;
        posAttr.setXYZ(i, driftX, bobY, bz);
      }
      posAttr.needsUpdate = true;
    }
  });

  return (
    <points ref={pointsRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={count}
          array={new Float32Array(basePos)}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        ref={matRef}
        map={glowTex}
        color="#fff2bd"
        size={0.14}
        transparent
        opacity={0.2}
        blending={THREE.AdditiveBlending}
        depthWrite={false}
        sizeAttenuation
      />
    </points>
  );
}

/* -------------------------------------------------------------------------- */
/*  Cinema Camera Rig: Macro Seedling Close-Up -> Wide Panoramic Horizon      */
/* -------------------------------------------------------------------------- */

const CAM_KEYFRAMES = [
  // Stage 1 (0.0–0.25): Tight close-up on dry cracked earth + small green sprout
  { p: 0.0, pos: new THREE.Vector3(0.28, 0.24, 1.05), look: new THREE.Vector3(-0.06, 0.03, 0.0) },
  { p: 0.25, pos: new THREE.Vector3(0.75, 0.56, 2.05), look: new THREE.Vector3(0.0, 0.24, -0.3) },
  // Stage 2 (0.25–0.55): Modest pull-back so rain falling on sprouting crops & darkening soil is unmistakable
  { p: 0.55, pos: new THREE.Vector3(1.85, 1.4, 4.6), look: new THREE.Vector3(0.0, 0.45, -1.4) },
  // Stage 3 (0.55–0.85): Rain eases off, warm sun returns, smooth zoom-out as full field spreads outward
  { p: 0.85, pos: new THREE.Vector3(6.4, 5.7, 16.5), look: new THREE.Vector3(0.0, 0.85, -6.2) },
  // Stage 4 (0.85–1.0): Grand panoramic view of lush swaying farmland
  { p: 1.0, pos: new THREE.Vector3(8.6, 7.6, 23.5), look: new THREE.Vector3(0.0, 1.2, -12.5) },
];

function sampleCameraKeyframe(p, outPos, outLook) {
  const c = THREE.MathUtils.clamp(p, 0, 1);
  let k0 = CAM_KEYFRAMES[0];
  let k1 = CAM_KEYFRAMES[CAM_KEYFRAMES.length - 1];
  for (let i = 0; i < CAM_KEYFRAMES.length - 1; i += 1) {
    if (c >= CAM_KEYFRAMES[i].p && c <= CAM_KEYFRAMES[i + 1].p) {
      k0 = CAM_KEYFRAMES[i];
      k1 = CAM_KEYFRAMES[i + 1];
      break;
    }
  }
  const span = Math.max(0.0001, k1.p - k0.p);
  const t = THREE.MathUtils.smoothstep((c - k0.p) / span, 0, 1);
  outPos.lerpVectors(k0.pos, k1.pos, t);
  outLook.lerpVectors(k0.look, k1.look, t);
}

function CinemaFarmDirector({ scrollProgressRef, dampedScrollRef }) {
  const { camera, scene } = useThree();
  const dirLightRef = useRef(null);
  const hemiLightRef = useRef(null);
  const fogRef = useRef(null);

  const desiredPos = useMemo(() => new THREE.Vector3(0.28, 0.24, 1.05), []);
  const desiredLook = useMemo(() => new THREE.Vector3(-0.06, 0.03, 0.0), []);
  const currentLook = useMemo(() => new THREE.Vector3(-0.06, 0.03, 0.0), []);

  const clearFog = useMemo(() => new THREE.Color("#d8cdb8"), []);
  const rainFog = useMemo(() => new THREE.Color("#5f6c78"), []);
  const clearSun = useMemo(() => new THREE.Color("#ffe8b8"), []);
  const rainSun = useMemo(() => new THREE.Color("#a8bacb"), []);
  const clearHemi = useMemo(() => new THREE.Color("#f5f7fa"), []);
  const rainHemi = useMemo(() => new THREE.Color("#8896a6"), []);

  useFrame((_, delta) => {
    const targetP = THREE.MathUtils.clamp(scrollProgressRef.current || 0, 0, 1);
    const lerpAlpha = 1 - Math.exp(-delta * 4.5);
    dampedScrollRef.current = THREE.MathUtils.lerp(dampedScrollRef.current, targetP, lerpAlpha);

    const rainAmt = computeRainFactor(dampedScrollRef.current);

    if (fogRef.current) {
      fogRef.current.color.lerpColors(clearFog, rainFog, rainAmt);
      fogRef.current.near = THREE.MathUtils.lerp(16, 7.5, rainAmt);
      fogRef.current.far = THREE.MathUtils.lerp(68, 34, rainAmt);
      scene.background = fogRef.current.color;
    }
    if (dirLightRef.current) {
      dirLightRef.current.color.lerpColors(clearSun, rainSun, rainAmt);
      dirLightRef.current.intensity = THREE.MathUtils.lerp(2.65, 0.85, rainAmt);
    }
    if (hemiLightRef.current) {
      hemiLightRef.current.color.lerpColors(clearHemi, rainHemi, rainAmt);
      hemiLightRef.current.intensity = THREE.MathUtils.lerp(0.98, 0.85, rainAmt);
    }

    sampleCameraKeyframe(dampedScrollRef.current, desiredPos, desiredLook);
    camera.position.lerp(desiredPos, lerpAlpha);
    currentLook.lerp(desiredLook, lerpAlpha);
    camera.lookAt(currentLook);
  });

  return (
    <>
      <fog ref={fogRef} attach="fog" args={["#d8cdb8", 16, 68]} />
      <hemisphereLight ref={hemiLightRef} args={["#f5f7fa", "#5c4a33", 0.98]} />
      <directionalLight
        ref={dirLightRef}
        position={[14, 10.5, -24]}
        intensity={2.6}
        color="#ffe8b8"
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
        shadow-camera-left={-22}
        shadow-camera-right={22}
        shadow-camera-top={22}
        shadow-camera-bottom={-22}
        shadow-bias={-0.0004}
      />
      <directionalLight position={[-12, 6, 12]} intensity={0.48} color="#fff7ed" />
    </>
  );
}

function GoldenDaylightFarmContent({ scrollProgressRef }) {
  const dampedScrollRef = useRef(0);
  const glowTex = useMemo(() => createSoftGlowTexture(), []);

  return (
    <>
      <CinemaFarmDirector
        scrollProgressRef={scrollProgressRef}
        dampedScrollRef={dampedScrollRef}
      />
      <GoldenDaylightSky dampedScrollRef={dampedScrollRef} />
      <MidScrollRainStreaks dampedScrollRef={dampedScrollRef} />
      <DryToMoistFarmTerrain dampedScrollRef={dampedScrollRef} />
      <HeroSeedling dampedScrollRef={dampedScrollRef} />
      <SpreadingFarmCanopy dampedScrollRef={dampedScrollRef} />
      <PollenDustParticles dampedScrollRef={dampedScrollRef} glowTex={glowTex} />
    </>
  );
}

function StaticFarmFallback() {
  return (
    <div className="farm-3d-fallback fallback-day" aria-hidden="true">
      <div className="fallback-sun" />
      <div className="fallback-hill hill-back" />
      <div className="fallback-hill hill-mid" />
      <div className="fallback-hill hill-front" />
    </div>
  );
}

export default function FarmScene3D({ scrollProgressRef }) {
  const [webglOk, setWebglOk] = useState(true);

  useEffect(() => {
    setWebglOk(hasWebGL());
  }, []);

  if (!webglOk) {
    return <StaticFarmFallback />;
  }

  return (
    <div className="farm-3d-wrap" aria-hidden="true">
      <SceneErrorBoundary fallback={<StaticFarmFallback />}>
        <Canvas
          shadows
          dpr={[1, 1.75]}
          camera={{ position: [0.28, 0.24, 1.05], fov: 44, near: 0.05, far: 160 }}
          gl={{
            antialias: true,
            powerPreference: "high-performance",
            toneMapping: THREE.ACESFilmicToneMapping,
            toneMappingExposure: 1.04,
          }}
        >
          <GoldenDaylightFarmContent scrollProgressRef={scrollProgressRef} />
        </Canvas>
      </SceneErrorBoundary>
    </div>
  );
}
