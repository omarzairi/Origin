"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { orbFragment, orbVertex } from "./orb-shaders";

const COLOR_A = new THREE.Color("#ffe3b0"); // luminous cream-gold highlight
const COLOR_B = new THREE.Color("#ff7a1f"); // vibrant solar base

function OrbMesh({ intensity }: { intensity: "idle" | "active" }) {
  const mat = useRef<THREE.ShaderMaterial>(null);
  const speed = intensity === "active" ? 1.8 : 0.7;
  const amp = intensity === "active" ? 0.34 : 0.22;

  const uniforms = useMemo(
    () => ({
      uTime: { value: 0 },
      uAmp: { value: amp },
      uColorA: { value: COLOR_A },
      uColorB: { value: COLOR_B },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );

  useEffect(() => {
    if (mat.current) mat.current.uniforms.uAmp.value = amp;
  }, [amp]);

  const speedRef = useRef(speed);
  speedRef.current = speed;

  useFrame((_, delta) => {
    if (mat.current) mat.current.uniforms.uTime.value += delta * speedRef.current;
  });

  return (
    <mesh>
      <icosahedronGeometry args={[1.1, 24]} />
      <shaderMaterial
        ref={mat}
        vertexShader={orbVertex}
        fragmentShader={orbFragment}
        uniforms={uniforms}
      />
    </mesh>
  );
}

export function OrbScene({ intensity = "idle" }: { intensity?: "idle" | "active" }) {
  // Pause rendering when the tab is hidden.
  const [active, setActive] = useState(true);
  useEffect(() => {
    const onVis = () => setActive(!document.hidden);
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, []);

  return (
    <Canvas
      className="!absolute inset-0"
      dpr={[1, 1.5]}
      frameloop={active ? "always" : "never"}
      camera={{ position: [0, 0, 3], fov: 45 }}
      gl={{ antialias: true, alpha: true }}
    >
      <ambientLight intensity={0.6} />
      <OrbMesh intensity={intensity} />
    </Canvas>
  );
}

export default OrbScene;
