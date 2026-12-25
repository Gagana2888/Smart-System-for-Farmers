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

function createSoilTexture() {
  const size = 512;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");

  ctx.fillStyle = "#5a4028";
  ctx.fillRect(0, 0, size, size);

  // Subtle tilled soil furrow bands
  for (let y = 0; y < size; y += 24) {
    ctx.fillStyle = y % 48 === 0 ? "rgba(38, 25, 14, 0.28)" : "rgba(118, 86, 54, 0.22)";
    ctx.fillRect(0, y, size, 12);
  }

  // Deterministic organic loam speckles
  let seed = 1337;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
  for (let i = 0; i < 6500; i += 1) {
    const x = rand() * size;
    const y = rand() * size;
    const r = 0.8 + rand() * 2.4;
    const pick = rand();
    ctx.fillStyle =
      pick < 0.35
        ? "rgba(42, 28, 16, 0.45)"
        : pick < 0.72
        ? "rgba(110, 81, 52, 0.42)"
        : "rgba(62, 84, 44, 0.32)";
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(7, 7);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * Build a realistic arched botanical leaf blade geometry:
 * starts narrow at stem sheath, widens mid-blade, tapers to a fine tip,
 * arches gracefully outward, and has a subtle V-fold along the mid-rib.
 */
function createCurvedLeafGeometry() {
  const segsY = 14;
  const segsX = 4;
  const positions = [];
  const colors = [];
  const indices = [];

  const baseGreen = new THREE.Color("#1e6b34");
  const midGreen = new THREE.Color("#36a14c");
  const tipGreen = new THREE.Color("#84cc16");

  for (let iy = 0; iy <= segsY; iy += 1) {
    const t = iy / segsY; // 0 (base) -> 1 (tip)
    const width = Math.sin(Math.pow(t, 0.72) * Math.PI) * 0.28 + (1 - t) * 0.03;
    const archOut = Math.pow(t, 1.35) * 1.45;
    const rise = t * 1.15 - Math.pow(t, 2.3) * 0.72;

    const c = new THREE.Color();
    if (t < 0.55) {
      c.lerpColors(baseGreen, midGreen, t / 0.55);
    } else {
      c.lerpColors(midGreen, tipGreen, (t - 0.55) / 0.45);
    }

    for (let ix = 0; ix <= segsX; ix += 1) {
      const u = (ix / segsX - 0.5) * 2; // -1 .. 1
      const x = u * width;
      const vFold = Math.abs(u) * 0.035 * (1 - t * 0.5);
      const y = rise + vFold;
      const z = archOut;

      positions.push(x, y, z);
      colors.push(c.r, c.g, c.b);
    }
  }

  const rowVerts = segsX + 1;
  for (let iy = 0; iy < segsY; iy += 1) {
    for (let ix = 0; ix < segsX; ix += 1) {
      const a = iy * rowVerts + ix;
      const b = a + 1;
      const d = (iy + 1) * rowVerts + ix;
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

function groundHeight(x, z) {
  const dist = Math.hypot(x, z);
  const mound = Math.exp(-(dist * dist) / 10) * 0.48;
  const roll = Math.sin(x * 0.16) * Math.cos(z * 0.14) * 0.55;
  const furrow = Math.sin(x * 1.9) * 0.035;
  return mound + roll + furrow - 0.75;
}

function GroundTerrain({ theme }) {
  const soilTex = useMemo(() => createSoilTexture(), []);
  const geometry = useMemo(() => {
    const geo = new THREE.PlaneGeometry(52, 46, 84, 72);
    geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position;
    const colors = [];
    const richLoam = new THREE.Color("#7b5c3e");
    const grassyEdge = new THREE.Color("#3b6e3c");

    for (let i = 0; i < pos.count; i += 1) {
      const x = pos.getX(i);
      const z = pos.getZ(i);
      pos.setY(i, groundHeight(x, z));

      const dist = Math.hypot(x, z);
      const blend = THREE.MathUtils.clamp((dist - 2.8) / 8.0, 0, 1);
      const c = new THREE.Color().lerpColors(richLoam, grassyEdge, blend);
      colors.push(c.r, c.g, c.b);
    }
    geo.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    geo.computeVertexNormals();
    return geo;
  }, []);

  return (
    <mesh geometry={geometry} receiveShadow>
      <meshStandardMaterial
        map={soilTex}
        vertexColors
        roughness={0.94}
        metalness={0.02}
        color={theme === "dark" ? "#9ca3af" : "#ffffff"}
      />
    </mesh>
  );
}

/**
 * Hero scroll-driven crop plant:
 * scroll=0 -> tiny young seedling emerging from soil
 * scroll=1 -> tall, multi-branched mature crop with layered curved blades & grain heads
 */
function HeroGrowingCrop({ growthRef }) {
  const leafGeo = useMemo(() => createCurvedLeafGeometry(), []);

  const mainGroupRef = useRef(null);
  const mainStemRef = useRef(null);
  const mainHeadRef = useRef(null);
  const leafRefs = useRef([]);
  const branchRefs = useRef([]);
  const branchLeafRefs = useRef([]);
  const branchHeadRefs = useRef([]);

  // 14 main-stem leaves arranged using golden-angle phyllotaxis
  const mainLeaves = useMemo(() => {
    const goldenAngle = 2.399963;
    return Array.from({ length: 14 }, (_, idx) => {
      const frac = idx / 13;
      return {
        idx,
        threshold: idx < 2 ? 0.0 : 0.06 + frac * 0.62,
        heightFrac: 0.14 + frac * 0.82,
        azimuth: idx * goldenAngle,
        basePitch: 0.55 + (1 - frac) * 0.35,
        size: 0.52 + Math.sin(frac * Math.PI * 0.85) * 0.62,
      };
    });
  }, []);

  // 4 side tillers / branches emerging as the crop grows mid-to-late scroll
  const branches = useMemo(
    () => [
      { id: 0, threshold: 0.28, azimuth: 0.35, lean: 0.24, maxH: 2.35 },
      { id: 1, threshold: 0.38, azimuth: 1.95, lean: 0.27, maxH: 2.15 },
      { id: 2, threshold: 0.48, azimuth: 3.55, lean: 0.25, maxH: 2.25 },
      { id: 3, threshold: 0.58, azimuth: 5.1, lean: 0.28, maxH: 1.95 },
    ],
    []
  );

  useFrame(({ clock }) => {
    const g = THREE.MathUtils.clamp(growthRef.current, 0, 1);
    const t = clock.getElapsedTime();

    const breeze = Math.sin(t * 1.35) * 0.035 + Math.sin(t * 2.4) * 0.014;
    if (mainGroupRef.current) {
      mainGroupRef.current.rotation.z = breeze * (0.35 + g * 0.85);
      mainGroupRef.current.rotation.x = Math.cos(t * 1.05) * 0.02 * (0.3 + g);
    }

    // Stem grows from 0.22 tiny sprout -> 3.45 tall mature culm
    const stemHeight = THREE.MathUtils.lerp(0.24, 3.45, Math.pow(g, 0.86));
    const stemRadius = THREE.MathUtils.lerp(0.032, 0.095, g);
    if (mainStemRef.current) {
      mainStemRef.current.scale.set(stemRadius / 0.08, stemHeight, stemRadius / 0.08);
      mainStemRef.current.position.y = stemHeight * 0.5;
    }

    // Main golden-green grain panicle emerges after 65% growth
    if (mainHeadRef.current) {
      const headProgress = THREE.MathUtils.smoothstep(g, 0.65, 0.98);
      mainHeadRef.current.visible = headProgress > 0.01;
      mainHeadRef.current.position.y = stemHeight + 0.22 * headProgress;
      mainHeadRef.current.scale.set(
        0.4 + headProgress * 0.65,
        0.15 + headProgress * 1.05,
        0.4 + headProgress * 0.65
      );
      mainHeadRef.current.rotation.z = Math.sin(t * 1.8) * 0.08;
    }

    // Layered leaf blades unfurl smoothly past their threshold
    mainLeaves.forEach((leaf, idx) => {
      const mesh = leafRefs.current[idx];
      if (!mesh) return;
      const localG = THREE.MathUtils.smoothstep(g, leaf.threshold, leaf.threshold + 0.28);
      if (localG <= 0.005) {
        mesh.visible = false;
        return;
      }
      mesh.visible = true;
      const minSeedScale = idx < 2 ? 0.34 : 0.06;
      const leafScale = THREE.MathUtils.lerp(minSeedScale, leaf.size, localG);
      const yPos = stemHeight * leaf.heightFrac;
      const unfold = THREE.MathUtils.lerp(0.18, leaf.basePitch, localG);
      const leafFlutter = Math.sin(t * 1.7 + idx * 0.9) * 0.055 * localG;

      mesh.position.set(0, yPos, 0);
      mesh.rotation.set(unfold + leafFlutter, leaf.azimuth, 0, "YXZ");
      mesh.scale.set(leafScale * 0.95, leafScale, leafScale);
    });

    // Side branches + branch leaves + side grain heads
    branches.forEach((br, bIdx) => {
      const brGroup = branchRefs.current[bIdx];
      if (!brGroup) return;
      const bg = THREE.MathUtils.smoothstep(g, br.threshold, br.threshold + 0.38);
      if (bg <= 0.01) {
        brGroup.visible = false;
        return;
      }
      brGroup.visible = true;
      const brH = br.maxH * bg;
      const lean = br.lean * (0.4 + bg * 0.6) + Math.sin(t * 1.4 + bIdx) * 0.03;
      brGroup.rotation.set(lean, br.azimuth, 0, "YXZ");

      const stemMesh = brGroup.children[0];
      if (stemMesh) {
        stemMesh.scale.set(0.55 + bg * 0.45, brH, 0.55 + bg * 0.45);
        stemMesh.position.y = brH * 0.5;
      }

      for (let l = 0; l < 4; l += 1) {
        const blMesh = branchLeafRefs.current[bIdx * 4 + l];
        if (!blMesh) continue;
        const blg = THREE.MathUtils.smoothstep(bg, l * 0.16, l * 0.16 + 0.45);
        blMesh.visible = blg > 0.01;
        if (blg > 0.01) {
          blMesh.position.y = brH * (0.24 + l * 0.21);
          blMesh.rotation.set(
            THREE.MathUtils.lerp(0.2, 0.72, blg) + Math.sin(t * 1.8 + l) * 0.04,
            l * 2.2,
            0,
            "YXZ"
          );
          const s = (0.42 + l * 0.12) * blg;
          blMesh.scale.set(s, s, s);
        }
      }

      const bHead = branchHeadRefs.current[bIdx];
      if (bHead) {
        const bh = THREE.MathUtils.smoothstep(g, 0.72, 1.0);
        bHead.visible = bh > 0.01;
        bHead.position.y = brH + 0.16 * bh;
        bHead.scale.set(0.35 + bh * 0.45, 0.15 + bh * 0.75, 0.35 + bh * 0.45);
      }
    });
  });

  const baseGroundY = groundHeight(0, 0);

  return (
    <group ref={mainGroupRef} position={[0, baseGroundY, 0]}>
      {/* Central segmented culm / stem */}
      <mesh ref={mainStemRef} castShadow>
        <cylinderGeometry args={[0.045, 0.085, 1, 10]} />
        <meshStandardMaterial color="#3c8d40" roughness={0.72} />
      </mesh>

      {/* Crown grain panicle cluster */}
      <group ref={mainHeadRef} visible={false}>
        <mesh castShadow>
          <capsuleGeometry args={[0.11, 0.42, 6, 10]} />
          <meshStandardMaterial color="#eab308" roughness={0.62} />
        </mesh>
        <mesh position={[0.08, -0.08, 0.05]} rotation={[0.25, 0, -0.25]} castShadow>
          <capsuleGeometry args={[0.065, 0.28, 5, 8]} />
          <meshStandardMaterial color="#ca8a04" roughness={0.65} />
        </mesh>
        <mesh position={[-0.08, -0.1, -0.05]} rotation={[-0.2, 0, 0.25]} castShadow>
          <capsuleGeometry args={[0.065, 0.26, 5, 8]} />
          <meshStandardMaterial color="#facc15" roughness={0.62} />
        </mesh>
      </group>

      {/* 14 layered curved leaf blades */}
      {mainLeaves.map((leaf, idx) => (
        <mesh
          key={leaf.idx}
          ref={(el) => {
            leafRefs.current[idx] = el;
          }}
          geometry={leafGeo}
          castShadow
          receiveShadow
        >
          <meshStandardMaterial
            vertexColors
            side={THREE.DoubleSide}
            roughness={0.58}
            metalness={0.04}
          />
        </mesh>
      ))}

      {/* 4 secondary branches */}
      {branches.map((br, bIdx) => (
        <group
          key={br.id}
          ref={(el) => {
            branchRefs.current[bIdx] = el;
          }}
          visible={false}
        >
          <mesh castShadow>
            <cylinderGeometry args={[0.03, 0.055, 1, 8]} />
            <meshStandardMaterial color="#357a38" roughness={0.75} />
          </mesh>

          {[0, 1, 2, 3].map((lIdx) => (
            <mesh
              key={lIdx}
              ref={(el) => {
                branchLeafRefs.current[bIdx * 4 + lIdx] = el;
              }}
              geometry={leafGeo}
              castShadow
            >
              <meshStandardMaterial
                vertexColors
                side={THREE.DoubleSide}
                roughness={0.6}
                metalness={0.04}
              />
            </mesh>
          ))}

          <mesh
            ref={(el) => {
              branchHeadRefs.current[bIdx] = el;
            }}
            visible={false}
            castShadow
          >
            <capsuleGeometry args={[0.075, 0.3, 5, 8]} />
            <meshStandardMaterial color="#eab308" roughness={0.65} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

/** Surrounding field leaf tufts growing alongside the hero crop */
function CompanionFieldCrops({ growthRef }) {
  const leafGeo = useMemo(() => createCurvedLeafGeometry(), []);
  const meshRef = useRef(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);

  const blades = useMemo(() => {
    const list = [];
    let seed = 77;
    const rand = () => {
      seed = (seed * 48271) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let clump = 0; clump < 32; clump += 1) {
      const ang = rand() * Math.PI * 2;
      const dist = 2.5 + rand() * 9.5;
      const cx = Math.cos(ang) * dist;
      const cz = Math.sin(ang) * dist - 1.5;
      const cy = groundHeight(cx, cz);
      const baseScale = 0.45 + rand() * 0.55;
      for (let b = 0; b < 5; b += 1) {
        list.push({
          cx,
          cy,
          cz,
          yaw: b * 1.25 + rand() * 0.5,
          pitch: 0.45 + rand() * 0.45,
          scale: baseScale * (0.75 + rand() * 0.4),
          phase: rand() * Math.PI * 2,
        });
      }
    }
    return list;
  }, []);

  useFrame(({ clock }) => {
    if (!meshRef.current) return;
    const g = THREE.MathUtils.clamp(growthRef.current, 0, 1);
    const t = clock.getElapsedTime();
    const fieldScale = THREE.MathUtils.lerp(0.16, 1.05, Math.pow(g, 0.85));

    for (let i = 0; i < blades.length; i += 1) {
      const b = blades[i];
      const sway = Math.sin(t * 1.35 + b.phase) * 0.08 * (0.3 + g);
      dummy.position.set(b.cx, b.cy, b.cz);
      dummy.rotation.set(b.pitch * (0.35 + g * 0.65) + sway, b.yaw, 0, "YXZ");
      const s = b.scale * fieldScale;
      dummy.scale.set(s, s, s);
      dummy.updateMatrix();
      meshRef.current.setMatrixAt(i, dummy.matrix);
    }
    meshRef.current.instanceMatrix.needsUpdate = true;
  });

  return (
    <instancedMesh ref={meshRef} args={[leafGeo, null, blades.length]} castShadow>
      <meshStandardMaterial
        vertexColors
        side={THREE.DoubleSide}
        roughness={0.62}
        metalness={0.03}
      />
    </instancedMesh>
  );
}

function AtmosphereParticles({ theme }) {
  const pointsRef = useRef(null);
  const count = 200;

  const positions = useMemo(() => {
    const arr = new Float32Array(count * 3);
    let seed = 314;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let i = 0; i < count; i += 1) {
      arr[i * 3] = (rand() - 0.5) * 24;
      arr[i * 3 + 1] = rand() * 6.5 - 0.4;
      arr[i * 3 + 2] = (rand() - 0.5) * 20;
    }
    return arr;
  }, []);

  useFrame(({ clock }) => {
    if (!pointsRef.current) return;
    const t = clock.getElapsedTime();
    pointsRef.current.rotation.y = t * 0.022;
    pointsRef.current.position.y = Math.sin(t * 0.5) * 0.22;
  });

  return (
    <points ref={pointsRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={count}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={theme === "dark" ? 0.12 : 0.095}
        color={theme === "dark" ? "#fef08a" : "#ecfccb"}
        transparent
        opacity={theme === "dark" ? 0.85 : 0.68}
        sizeAttenuation
      />
    </points>
  );
}

function SceneRig({ scrollProgressRef, growthRef }) {
  const { camera } = useThree();
  const desiredPos = useMemo(() => new THREE.Vector3(), []);
  const desiredLook = useMemo(() => new THREE.Vector3(), []);
  const currentLook = useMemo(() => new THREE.Vector3(0, 0.2, 0), []);

  useFrame((_, delta) => {
    const targetP = THREE.MathUtils.clamp(scrollProgressRef.current || 0, 0, 1);
    growthRef.current = THREE.MathUtils.damp(growthRef.current, targetP, 4.2, delta);
    const g = growthRef.current;

    // Camera starts close & low to frame the tiny sprout, pulls back & sweeps as the crop grows tall
    const angle = THREE.MathUtils.lerp(-0.28, 0.48, g);
    const dist = THREE.MathUtils.lerp(4.4, 7.6, g);
    const camY = THREE.MathUtils.lerp(1.4, 3.15, g);

    desiredPos.set(Math.sin(angle) * dist, camY, Math.cos(angle) * dist);
    desiredLook.set(0, THREE.MathUtils.lerp(-0.15, 1.35, g), 0);

    const smooth = 1 - Math.exp(-delta * 4.5);
    camera.position.lerp(desiredPos, smooth);
    currentLook.lerp(desiredLook, smooth);
    camera.lookAt(currentLook);
  });

  return null;
}

function StaticFarmFallback({ theme }) {
  return (
    <div
      className={`farm-3d-fallback ${theme === "light" ? "fallback-day" : ""}`}
      aria-hidden="true"
    >
      <div className="fallback-sun" />
      <div className="fallback-hill hill-back" />
      <div className="fallback-hill hill-mid" />
      <div className="fallback-hill hill-front" />
    </div>
  );
}

export default function FarmScene3D({ scrollProgressRef, theme = "dark" }) {
  const [webglOk, setWebglOk] = useState(true);
  const growthRef = useRef(0);

  useEffect(() => {
    setWebglOk(hasWebGL());
  }, []);

  if (!webglOk) {
    return <StaticFarmFallback theme={theme} />;
  }

  const isDay = theme === "light";
  const skyColor = isDay ? "#ccead5" : "#07140d";
  const fogColor = isDay ? "#d8f0df" : "#0d2618";

  return (
    <div className="farm-3d-wrap" aria-hidden="true">
      <SceneErrorBoundary fallback={<StaticFarmFallback theme={theme} />}>
        <Canvas
          shadows
          dpr={[1, 1.75]}
          camera={{ position: [-1.2, 1.4, 4.4], fov: 46, near: 0.1, far: 120 }}
          gl={{ antialias: true, powerPreference: "high-performance" }}
        >
          <color attach="background" args={[skyColor]} />
          <fog attach="fog" args={[fogColor, 11, 34]} />

          <hemisphereLight
            args={[
              isDay ? "#fffbeb" : "#cbd5e1",
              isDay ? "#356639" : "#0b2416",
              isDay ? 1.25 : 0.72,
            ]}
          />
          <directionalLight
            position={isDay ? [10, 14, 7] : [-8, 12, -9]}
            intensity={isDay ? 2.4 : 1.35}
            color={isDay ? "#fef3c7" : "#bae6fd"}
            castShadow
            shadow-mapSize-width={1024}
            shadow-mapSize-height={1024}
            shadow-camera-left={-14}
            shadow-camera-right={14}
            shadow-camera-top={14}
            shadow-camera-bottom={-14}
          />
          <directionalLight
            position={isDay ? [-8, 5, -6] : [8, 5, 6]}
            intensity={isDay ? 0.6 : 0.5}
            color={isDay ? "#bbf7d0" : "#86efac"}
          />

          {/* Sun in Day mode, soft glowing Moon in Night mode */}
          <mesh position={isDay ? [11, 9.5, -20] : [-10, 9.5, -20]}>
            <sphereGeometry args={[isDay ? 2.5 : 1.95, 24, 24]} />
            <meshBasicMaterial color={isDay ? "#fde047" : "#e2e8f0"} />
          </mesh>

          <GroundTerrain theme={theme} />
          <HeroGrowingCrop growthRef={growthRef} />
          <CompanionFieldCrops growthRef={growthRef} />
          <AtmosphereParticles theme={theme} />
          <SceneRig scrollProgressRef={scrollProgressRef} growthRef={growthRef} />
        </Canvas>
      </SceneErrorBoundary>
    </div>
  );
}
