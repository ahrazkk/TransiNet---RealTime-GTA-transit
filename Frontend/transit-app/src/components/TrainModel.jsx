import React, { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Float, Environment, MeshTransmissionMaterial } from '@react-three/drei';
import * as THREE from 'three';

function TrainBody() {
    const groupRef = useRef();

    useFrame((state) => {
        if (groupRef.current) {
            groupRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.3) * 0.15;
            groupRef.current.position.y = Math.sin(state.clock.elapsedTime * 0.5) * 0.05;
        }
    });

    const bodyColor = '#0066FF';
    const accentColor = '#00D4FF';
    const darkColor = '#0F172A';

    return (
        <group ref={groupRef} rotation={[0.1, -0.4, 0]} position={[0, -0.2, 0]} scale={0.85}>
            {/* Main body */}
            <mesh position={[0, 0.5, 0]}>
                <boxGeometry args={[4.5, 1.2, 1.4]} />
                <meshPhysicalMaterial
                    color={bodyColor}
                    metalness={0.3}
                    roughness={0.15}
                    clearcoat={1}
                    clearcoatRoughness={0.1}
                />
            </mesh>

            {/* Roof */}
            <mesh position={[0, 1.15, 0]}>
                <boxGeometry args={[4.3, 0.15, 1.3]} />
                <meshPhysicalMaterial color="#FFFFFF" metalness={0.5} roughness={0.1} clearcoat={1} />
            </mesh>

            {/* Front nose - aerodynamic */}
            <mesh position={[2.5, 0.5, 0]} rotation={[0, 0, Math.PI / 12]}>
                <boxGeometry args={[0.8, 1.1, 1.35]} />
                <meshPhysicalMaterial color={darkColor} metalness={0.6} roughness={0.1} clearcoat={1} />
            </mesh>

            {/* Front light strip */}
            <mesh position={[2.9, 0.6, 0]}>
                <boxGeometry args={[0.05, 0.3, 1.0]} />
                <meshStandardMaterial color={accentColor} emissive={accentColor} emissiveIntensity={2} />
            </mesh>

            {/* Rear light strip */}
            <mesh position={[-2.25, 0.6, 0]}>
                <boxGeometry args={[0.05, 0.2, 1.0]} />
                <meshStandardMaterial color="#FF3366" emissive="#FF3366" emissiveIntensity={1.5} />
            </mesh>

            {/* Windows */}
            {[-1.5, -0.5, 0.5, 1.5].map((x, i) => (
                <group key={i}>
                    <mesh position={[x, 0.7, 0.71]}>
                        <boxGeometry args={[0.7, 0.5, 0.02]} />
                        <meshPhysicalMaterial
                            color="#88CCFF"
                            metalness={0.9}
                            roughness={0}
                            transmission={0.6}
                            thickness={0.1}
                            opacity={0.7}
                            transparent
                        />
                    </mesh>
                    <mesh position={[x, 0.7, -0.71]}>
                        <boxGeometry args={[0.7, 0.5, 0.02]} />
                        <meshPhysicalMaterial
                            color="#88CCFF"
                            metalness={0.9}
                            roughness={0}
                            transmission={0.6}
                            thickness={0.1}
                            opacity={0.7}
                            transparent
                        />
                    </mesh>
                </group>
            ))}

            {/* Side accent stripe */}
            <mesh position={[0, 0.15, 0.71]}>
                <boxGeometry args={[4.5, 0.08, 0.01]} />
                <meshStandardMaterial color={accentColor} emissive={accentColor} emissiveIntensity={0.8} />
            </mesh>
            <mesh position={[0, 0.15, -0.71]}>
                <boxGeometry args={[4.5, 0.08, 0.01]} />
                <meshStandardMaterial color={accentColor} emissive={accentColor} emissiveIntensity={0.8} />
            </mesh>

            {/* Wheels/bogies */}
            {[-1.2, 1.2].map((x, i) => (
                <group key={`bogie-${i}`} position={[x, -0.15, 0]}>
                    <mesh>
                        <boxGeometry args={[1.0, 0.2, 1.5]} />
                        <meshStandardMaterial color={darkColor} metalness={0.8} roughness={0.3} />
                    </mesh>
                    {[-0.35, 0.35].map((wz, j) => (
                        <mesh key={j} position={[0.3, -0.1, wz]} rotation={[0, 0, Math.PI / 2]}>
                            <cylinderGeometry args={[0.15, 0.15, 0.08, 16]} />
                            <meshStandardMaterial color="#555" metalness={0.9} roughness={0.2} />
                        </mesh>
                    ))}
                    {[-0.35, 0.35].map((wz, j) => (
                        <mesh key={`w2-${j}`} position={[-0.3, -0.1, wz]} rotation={[0, 0, Math.PI / 2]}>
                            <cylinderGeometry args={[0.15, 0.15, 0.08, 16]} />
                            <meshStandardMaterial color="#555" metalness={0.9} roughness={0.2} />
                        </mesh>
                    ))}
                </group>
            ))}

            {/* Track rails */}
            <mesh position={[0, -0.35, 0.55]}>
                <boxGeometry args={[8, 0.04, 0.08]} />
                <meshStandardMaterial color="#94A3B8" metalness={0.9} roughness={0.3} />
            </mesh>
            <mesh position={[0, -0.35, -0.55]}>
                <boxGeometry args={[8, 0.04, 0.08]} />
                <meshStandardMaterial color="#94A3B8" metalness={0.9} roughness={0.3} />
            </mesh>
        </group>
    );
}

function FloatingParticles() {
    const particlesRef = useRef();
    const count = 40;

    const positions = useMemo(() => {
        const pos = new Float32Array(count * 3);
        for (let i = 0; i < count; i++) {
            pos[i * 3] = (Math.random() - 0.5) * 8;
            pos[i * 3 + 1] = (Math.random() - 0.5) * 5;
            pos[i * 3 + 2] = (Math.random() - 0.5) * 5;
        }
        return pos;
    }, []);

    useFrame((state) => {
        if (particlesRef.current) {
            particlesRef.current.rotation.y = state.clock.elapsedTime * 0.02;
        }
    });

    return (
        <points ref={particlesRef}>
            <bufferGeometry>
                <bufferAttribute
                    attach="attributes-position"
                    args={[positions, 3]}
                />
            </bufferGeometry>
            <pointsMaterial size={0.03} color="#0066FF" transparent opacity={0.6} sizeAttenuation />
        </points>
    );
}

export function TrainScene() {
    return (
        <Canvas
            camera={{ position: [3, 2, 5], fov: 35 }}
            style={{ width: '100%', height: '100%' }}
            gl={{ antialias: true, alpha: true }}
        >
            <color attach="background" args={['transparent']} />
            <ambientLight intensity={0.4} />
            <directionalLight position={[5, 5, 5]} intensity={1.2} castShadow />
            <directionalLight position={[-3, 3, -3]} intensity={0.4} color="#00D4FF" />
            <pointLight position={[3, 0, 0]} intensity={0.5} color="#0066FF" />

            <Float speed={1.5} rotationIntensity={0.1} floatIntensity={0.3}>
                <TrainBody />
            </Float>
            <FloatingParticles />

            <Environment preset="city" />
        </Canvas>
    );
}
