import React, { useRef, useEffect } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

export default function Orb({ mood = "calm" }) {
  const ref = useRef();

  // color mapping by mood
  const colorByMood = {
    calm: new THREE.Color("#00f0ff"),
    thinking: new THREE.Color("#ffd700"),
    spikey: new THREE.Color("#ff0055"),
  };
  useEffect(() => {
    if (ref.current) {
      ref.current.material.color = colorByMood[mood] || colorByMood.calm;
    }
  }, [mood]);

  useFrame((state, delta) => {
    if (ref.current) {
      ref.current.rotation.y += 0.2 * delta;
      ref.current.rotation.x += 0.12 * delta;
      ref.current.scale.x = 1 + Math.sin(state.clock.elapsedTime * 0.6) * 0.03;
      ref.current.scale.y = ref.current.scale.x;
      ref.current.scale.z = ref.current.scale.x;
    }
  });

  return (
    <mesh ref={ref} position={[0, 0, 0]}>
      <icosahedronGeometry args={[1.6, 5]} />
      <meshStandardMaterial emissiveIntensity={0.8} roughness={0.35} metalness={0.2} emissive={"#001f26"} />
    </mesh>
  );
}
