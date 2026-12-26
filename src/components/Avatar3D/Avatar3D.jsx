import React, { useEffect, useRef } from 'react';
import * as THREE from 'three';
import './Avatar3D.css';

const Avatar3D = ({ emotion, isSpeaking, pointingLine }) => {
  const containerRef = useRef(null);
  const sceneRef = useRef(null);
  const cameraRef = useRef(null);
  const rendererRef = useRef(null);
  const vrmRef = useRef(null);
  const clockRef = useRef(new THREE.Clock());
  const animationIdRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current) return;

    // Setup Scene
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf0f0f0);
    sceneRef.current = scene;

    // Setup Camera
    const camera = new THREE.PerspectiveCamera(
      30,
      containerRef.current.clientWidth / containerRef.current.clientHeight,
      0.1,
      1000
    );
    camera.position.set(0, 1.4, 3.2);
    cameraRef.current = camera;

    // Setup Renderer
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(containerRef.current.clientWidth, containerRef.current.clientHeight);
    renderer.setPixelRatio(window.devicePixelRatio);
    containerRef.current.appendChild(renderer.domElement);
    rendererRef.current = renderer;

    // Lighting
    const light = new THREE.DirectionalLight(0xffffff, 1);
    light.position.set(1, 1, 1).normalize();
    scene.add(light);

    const ambientLight = new THREE.AmbientLight(0xffffff, 0.5);
    scene.add(ambientLight);

    // Load VRM Model or Create Simple Avatar
    createSimpleAvatar(scene);

    // Add gentle floating animation
    const floatAnimation = () => {
      if (vrmRef.current) {
        const time = Date.now() * 0.001;
        vrmRef.current.position.y = 0.0 + Math.sin(time) * 0.05;
        vrmRef.current.rotation.y = Math.sin(time * 0.5) * 0.05;
      }
    };

    // Animation Loop
    const animate = () => {
      animationIdRef.current = requestAnimationFrame(animate);
      const deltaTime = clockRef.current.getDelta();

      // Update VRM if exists and has update method (real VRM models only)
      if (vrmRef.current && typeof vrmRef.current.update === 'function') {
        vrmRef.current.update(deltaTime);
      }

      // Add floating animation
      floatAnimation();

      renderer.render(scene, camera);
    };
    animate();

    // Handle Resize
    const handleResize = () => {
      if (!containerRef.current) return;
      camera.aspect = containerRef.current.clientWidth / containerRef.current.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(containerRef.current.clientWidth, containerRef.current.clientHeight);
    };
    window.addEventListener('resize', handleResize);

    // Cleanup
    return () => {
      window.removeEventListener('resize', handleResize);
      if (animationIdRef.current) {
        cancelAnimationFrame(animationIdRef.current);
      }
      if (containerRef.current && renderer.domElement) {
        containerRef.current.removeChild(renderer.domElement);
      }
      renderer.dispose();
    };
  }, []);

  // Create Simple Avatar (alternative to VRM)
  const createSimpleAvatar = (scene) => {
    const avatarGroup = new THREE.Group();

    // === HEAD ASSEMBLY ===
    
    // White helmet/frame around visor
    const helmetGeometry = new THREE.BoxGeometry(0.7, 0.45, 0.4);
    const helmetMaterial = new THREE.MeshStandardMaterial({ 
      color: 0xe8e8e8,
      metalness: 0.1,
      roughness: 0.3
    });
    const helmet = new THREE.Mesh(helmetGeometry, helmetMaterial);
    helmet.position.y = 1.5;
    avatarGroup.add(helmet);

    // Top of helmet (rounded cap)
    const capGeometry = new THREE.CylinderGeometry(0.15, 0.2, 0.15, 32);
    const capMaterial = new THREE.MeshStandardMaterial({ 
      color: 0xd0d0d0,
      metalness: 0.1,
      roughness: 0.4
    });
    const cap = new THREE.Mesh(capGeometry, capMaterial);
    cap.position.y = 1.75;
    avatarGroup.add(cap);

    // Side "ears" (round pods)
    const earGeometry = new THREE.SphereGeometry(0.12, 32, 32);
    const earMaterial = new THREE.MeshStandardMaterial({ 
      color: 0xd0d0d0,
      metalness: 0.2,
      roughness: 0.3
    });
    
    const leftEar = new THREE.Mesh(earGeometry, earMaterial);
    leftEar.position.set(-0.42, 1.5, 0);
    leftEar.scale.set(0.8, 1, 0.8);
    avatarGroup.add(leftEar);

    const rightEar = new THREE.Mesh(earGeometry, earMaterial);
    rightEar.position.set(0.42, 1.5, 0);
    rightEar.scale.set(0.8, 1, 0.8);
    avatarGroup.add(rightEar);

    // Dark visor/screen (the face)
    const visorGeometry = new THREE.BoxGeometry(0.6, 0.35, 0.05);
    const visorMaterial = new THREE.MeshStandardMaterial({ 
      color: 0x1a2332,
      emissive: 0x0a1520,
      emissiveIntensity: 0.3,
      metalness: 0.8,
      roughness: 0.2
    });
    const visor = new THREE.Mesh(visorGeometry, visorMaterial);
    visor.position.set(0, 1.5, 0.18);
    avatarGroup.add(visor);

    // Rounded corners for visor effect
    visorGeometry.computeBoundingBox();
    
    // === FACE ELEMENTS (on the dark visor) ===
    
    // Eyes - simple glowing circles
    const eyeGeometry = new THREE.CircleGeometry(0.08, 32);
    const eyeMaterial = new THREE.MeshStandardMaterial({ 
      color: 0x00e5ff,
      emissive: 0x00e5ff,
      emissiveIntensity: 1,
      transparent: true,
      opacity: 0.9
    });
    
    const leftEye = new THREE.Mesh(eyeGeometry, eyeMaterial.clone());
    leftEye.position.set(-0.15, 1.55, 0.21);
    avatarGroup.add(leftEye);

    const rightEye = new THREE.Mesh(eyeGeometry, eyeMaterial.clone());
    rightEye.position.set(0.15, 1.55, 0.21);
    avatarGroup.add(rightEye);

    // Mouth - cute curved line
    const mouthCurve = new THREE.EllipseCurve(
      0, 0,
      0.12, 0.08,
      0, Math.PI,
      false,
      0
    );
    const mouthPoints = mouthCurve.getPoints(50);
    const mouthGeometry = new THREE.BufferGeometry().setFromPoints(mouthPoints);
    const mouthMaterial = new THREE.LineBasicMaterial({ 
      color: 0x00e5ff,
      linewidth: 3
    });
    const mouth = new THREE.Line(mouthGeometry, mouthMaterial);
    mouth.position.set(0, 1.42, 0.21);
    mouth.rotation.x = Math.PI;
    avatarGroup.add(mouth);

    // Also add a filled version for better visibility
    const mouthFillGeometry = new THREE.CircleGeometry(0.12, 32, 0, Math.PI);
    const mouthFillMaterial = new THREE.MeshStandardMaterial({ 
      color: 0x00e5ff,
      emissive: 0x00e5ff,
      emissiveIntensity: 0.6,
      transparent: true,
      opacity: 0.8
    });
    const mouthFill = new THREE.Mesh(mouthFillGeometry, mouthFillMaterial);
    mouthFill.position.set(0, 1.42, 0.21);
    mouthFill.scale.y = 0.6;
    avatarGroup.add(mouthFill);

    // === NECK (Optional - can remove if you want just floating head) ===
    const neckGeometry = new THREE.CylinderGeometry(0.15, 0.2, 0.15, 32);
    const neckMaterial = new THREE.MeshStandardMaterial({ 
      color: 0xf0f0f0,
      metalness: 0.1,
      roughness: 0.3
    });
    const neck = new THREE.Mesh(neckGeometry, neckMaterial);
    neck.position.y = 1.2;
    avatarGroup.add(neck);

    // === FLOATING EFFECT (shadow) ===
    const shadowGeometry = new THREE.PlaneGeometry(0.9, 0.5);
    const shadowMaterial = new THREE.MeshBasicMaterial({ 
      color: 0x000000,
      transparent: true,
      opacity: 0.15
    });
    const shadow = new THREE.Mesh(shadowGeometry, shadowMaterial);
    shadow.rotation.x = -Math.PI / 2;
    shadow.position.y = 0.65;
    avatarGroup.add(shadow);

    // Store references for animation
    avatarGroup.userData = { 
      helmet,
      visor,
      leftEye, 
      rightEye, 
      mouth,
      mouthFill,
      shadow,
      neck
    };
    
    // Position the floating head
    avatarGroup.position.y = 0.0;
    
    scene.add(avatarGroup);
    vrmRef.current = avatarGroup;
  };

  // Update avatar based on emotion
  useEffect(() => {
    if (!vrmRef.current || !vrmRef.current.userData) return;

    const { mouthFill, leftEye, rightEye, visor } = vrmRef.current.userData;

    switch (emotion) {
      case 'happy':
        if (mouthFill) {
          mouthFill.scale.y = 0.8; // Bigger smile
          mouthFill.material.color.setHex(0x00ff88);
          mouthFill.material.emissive.setHex(0x00ff88);
        }
        if (leftEye) leftEye.scale.set(1, 0.5, 1); // Happy eyes
        if (rightEye) rightEye.scale.set(1, 0.5, 1);
        break;
      case 'thinking':
        if (leftEye) {
          leftEye.material.emissiveIntensity = 0.5;
          leftEye.position.y = 1.56; // Look up
        }
        if (rightEye) {
          rightEye.material.emissiveIntensity = 0.5;
          rightEye.position.y = 1.56;
        }
        if (mouthFill) {
          mouthFill.scale.y = 0.4; // Small mouth
        }
        break;
      case 'explaining':
        if (visor) visor.material.emissiveIntensity = 0.5;
        if (mouthFill) {
          mouthFill.material.color.setHex(0x00e5ff);
          mouthFill.material.emissive.setHex(0x00e5ff);
        }
        break;
      default:
        if (mouthFill) {
          mouthFill.scale.y = 0.6;
          mouthFill.material.color.setHex(0x00e5ff);
          mouthFill.material.emissive.setHex(0x00e5ff);
        }
        if (leftEye) {
          leftEye.scale.set(1, 1, 1);
          leftEye.position.y = 1.55;
          leftEye.material.emissiveIntensity = 1;
        }
        if (rightEye) {
          rightEye.scale.set(1, 1, 1);
          rightEye.position.y = 1.55;
          rightEye.material.emissiveIntensity = 1;
        }
    }
  }, [emotion]);

  // Animate speaking
  useEffect(() => {
    if (!vrmRef.current || !vrmRef.current.userData) return;

    const { mouthFill, leftEye, rightEye } = vrmRef.current.userData;
    let speakInterval;

    if (isSpeaking && mouthFill) {
      let toggle = true;
      speakInterval = setInterval(() => {
        mouthFill.scale.y = toggle ? 0.9 : 0.5;
        // Blink eyes occasionally while speaking
        if (Math.random() > 0.8) {
          if (leftEye) leftEye.scale.y = 0.1;
          if (rightEye) rightEye.scale.y = 0.1;
          setTimeout(() => {
            if (leftEye) leftEye.scale.y = 1;
            if (rightEye) rightEye.scale.y = 1;
          }, 100);
        }
        toggle = !toggle;
      }, 150);
    } else if (mouthFill) {
      mouthFill.scale.y = 0.6;
    }

    return () => {
      if (speakInterval) clearInterval(speakInterval);
    };
  }, [isSpeaking]);

  // Point to line animation (removed - no arms)
  useEffect(() => {
    // No pointing animation since there are no arms
    // The face will just show emotion changes
  }, [pointingLine]);

  return (
    <div className="avatar-container">
      <div ref={containerRef} className="avatar-canvas" />
      <div className="avatar-status">
        <span className={`status-indicator ${emotion}`}></span>
        <span className="status-text">
          {emotion === 'thinking' && '• Analyzing code...'}
          {emotion === 'explaining' && '• Explaining error...'}
          {emotion === 'happy' && '• All set!'}
          {emotion === 'neutral' && '• Ready to help'}
        </span>
      </div>
    </div>
  );
};

export default Avatar3D;
