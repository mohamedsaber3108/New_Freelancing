import { Canvas, useFrame } from "@react-three/fiber";
import { Float, Line, OrbitControls } from "@react-three/drei";
import { useMemo, useRef } from "react";
import * as THREE from "three";

export type SceneVariant =
  | "work-graph"
  | "talent-network"
  | "solution-graph"
  | "outcome-graph"
  | "floating-cards"
  | "ai-orb";

type Props = {
  variant: SceneVariant;
  /** Fewer nodes / no controls on small screens. */
  simplified?: boolean;
  /** Freeze all animation for reduced-motion users. */
  still?: boolean;
};

/** Resolves a CSS custom property (oklch etc.) to an RGB colour three can read. */
function readToken(name: string, fallback: string) {
  if (typeof document === "undefined") return new THREE.Color(fallback);
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
  try {
    const canvas = document.createElement("canvas");
    canvas.width = 1;
    canvas.height = 1;
    const ctx = canvas.getContext("2d");
    if (!ctx) return new THREE.Color(fallback);
    ctx.fillStyle = value;
    ctx.fillRect(0, 0, 1, 1);
    const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
    return new THREE.Color((r ?? 0) / 255, (g ?? 0) / 255, (b ?? 0) / 255);
  } catch {
    return new THREE.Color(fallback);
  }
}

function usePalette() {
  return useMemo(
    () => ({
      primary: readToken("--primary", "#6d5efc"),
      cyan: readToken("--cyan", "#35d0e0"),
      muted: readToken("--muted-foreground", "#8a8fa3"),
    }),
    [],
  );
}

function ringPositions(count: number, radius: number, y = 0) {
  return Array.from({ length: count }, (_, i) => {
    const angle = (i / count) * Math.PI * 2;
    return new THREE.Vector3(Math.cos(angle) * radius, y + Math.sin(angle * 2) * 0.25, Math.sin(angle) * radius);
  });
}

function Core({ color, still }: { color: THREE.Color; still: boolean }) {
  const ref = useRef<THREE.Mesh>(null);
  useFrame((state) => {
    if (!ref.current || still) return;
    const t = state.clock.elapsedTime;
    ref.current.rotation.y = t * 0.25;
    ref.current.scale.setScalar(1 + Math.sin(t * 1.4) * 0.02);
  });
  return (
    <mesh ref={ref}>
      <icosahedronGeometry args={[0.85, 2]} />
      <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.45} roughness={0.25} metalness={0.15} />
    </mesh>
  );
}

function Nodes({
  positions,
  color,
  still,
  shape = "sphere",
}: {
  positions: THREE.Vector3[];
  color: THREE.Color;
  still: boolean;
  shape?: "sphere" | "box";
}) {
  const group = useRef<THREE.Group>(null);
  useFrame((state) => {
    if (!group.current || still) return;
    group.current.rotation.y = state.clock.elapsedTime * 0.08;
  });
  return (
    <group ref={group}>
      {positions.map((p, i) => (
        <Float key={i} speed={still ? 0 : 1.2} floatIntensity={still ? 0 : 0.5} rotationIntensity={still ? 0 : 0.3}>
          <mesh position={p}>
            {shape === "sphere" ? (
              <sphereGeometry args={[0.16, 24, 24]} />
            ) : (
              <boxGeometry args={[0.34, 0.22, 0.03]} />
            )}
            <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.3} roughness={0.3} />
          </mesh>
        </Float>
      ))}
      {positions.map((p, i) => (
        <Line key={`l-${i}`} points={[[0, 0, 0], [p.x, p.y, p.z]]} color={color.getStyle()} lineWidth={1} transparent opacity={0.32} />
      ))}
    </group>
  );
}

function Pipeline({ color, still, steps }: { color: THREE.Color; still: boolean; steps: number }) {
  const points = useMemo(
    () => Array.from({ length: steps }, (_, i) => new THREE.Vector3(-2 + (i * 4) / (steps - 1), Math.sin(i) * 0.3, 0)),
    [steps],
  );
  const marker = useRef<THREE.Mesh>(null);
  useFrame((state) => {
    if (!marker.current || still) return;
    const t = (state.clock.elapsedTime * 0.25) % 1;
    const idx = t * (points.length - 1);
    const a = points[Math.floor(idx)]!;
    const b = points[Math.min(points.length - 1, Math.floor(idx) + 1)]!;
    marker.current.position.lerpVectors(a, b, idx % 1);
  });
  return (
    <group>
      <Line points={points.map((p) => [p.x, p.y, p.z] as [number, number, number])} color={color.getStyle()} lineWidth={1.5} transparent opacity={0.4} />
      {points.map((p, i) => (
        <mesh key={i} position={p}>
          <sphereGeometry args={[0.12, 20, 20]} />
          <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.25} />
        </mesh>
      ))}
      <mesh ref={marker}>
        <sphereGeometry args={[0.19, 24, 24]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={1.1} />
      </mesh>
    </group>
  );
}

function Variant({ variant, simplified, still }: Required<Props>) {
  const palette = usePalette();
  const density = simplified ? 5 : 9;

  switch (variant) {
    case "talent-network":
      return (
        <>
          <Core color={palette.primary} still={still} />
          <Nodes positions={ringPositions(density, 2.1)} color={palette.cyan} still={still} />
          <Nodes positions={ringPositions(Math.max(3, density - 3), 1.4, 0.9)} color={palette.primary} still={still} />
        </>
      );
    case "solution-graph":
      return <Pipeline color={palette.primary} still={still} steps={simplified ? 4 : 6} />;
    case "outcome-graph":
      return (
        <>
          <Pipeline color={palette.cyan} still={still} steps={simplified ? 4 : 7} />
          <Core color={palette.primary} still={still} />
        </>
      );
    case "floating-cards":
      return <Nodes positions={ringPositions(density, 1.9)} color={palette.primary} still={still} shape="box" />;
    case "ai-orb":
      return <Core color={palette.primary} still={still} />;
    case "work-graph":
    default:
      return (
        <>
          <Core color={palette.primary} still={still} />
          <Nodes positions={ringPositions(simplified ? 4 : 6, 2)} color={palette.cyan} still={still} />
        </>
      );
  }
}

/** R3F scene. Always mounted lazily and client-side via `Scene3D`. */
export default function Scene({ variant, simplified = false, still = false }: Props) {
  return (
    <Canvas
      dpr={[1, simplified ? 1.5 : 2]}
      camera={{ position: [0, 1.2, 5.4], fov: 45 }}
      gl={{ antialias: !simplified, alpha: true }}
      frameloop={still ? "demand" : "always"}
    >
      <ambientLight intensity={0.9} />
      <directionalLight position={[3, 4, 5]} intensity={1.1} />
      <Variant variant={variant} simplified={simplified} still={still} />
      {!simplified && !still ? (
        <OrbitControls enablePan={false} enableZoom={false} autoRotate autoRotateSpeed={0.4} />
      ) : null}
    </Canvas>
  );
}
