import React, { useEffect, useRef } from 'react';
import * as THREE from 'three';
import './Avatar3D.css';

const VALID_STATES = new Set(['idle', 'thinking', 'pointing_error', 'explaining', 'success']);

const normalizeState = (value) => {
  if (!value) return 'idle';
  if (VALID_STATES.has(value)) return value;
  if (value === 'happy') return 'success';
  if (value === 'concerned' || value === 'error') return 'pointing_error';
  if (value === 'neutral') return 'idle';
  return 'idle';
};

const resolveState = (state, emotion) => {
  if (state) return normalizeState(state);
  return normalizeState(emotion);
};

const damp = (current, target, lambda, dt) => THREE.MathUtils.damp(current, target, lambda, dt);

const createMaterial = (color, options = {}) =>
  new THREE.MeshStandardMaterial({
    color,
    roughness: 0.62,
    metalness: 0.05,
    ...options,
  });

const addMesh = (parent, geometry, material, position = [0, 0, 0], options = {}) => {
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(position[0], position[1], position[2]);
  if (options.scale) mesh.scale.set(options.scale[0], options.scale[1], options.scale[2]);
  if (options.rotation) {
    mesh.rotation.set(options.rotation[0], options.rotation[1], options.rotation[2]);
  }
  mesh.castShadow = options.castShadow !== false;
  mesh.receiveShadow = Boolean(options.receiveShadow);
  parent.add(mesh);
  return mesh;
};

/**
 * Procedural articulated 3D mentor (Three.js).
 * Behavioural states: idle, thinking, pointing_error, explaining, success.
 * Lip-sync is driven by the real TTS callbacks through speechActivityRef.
 */
const Avatar3D = ({ state, emotion, isSpeaking = false, speechActivityRef, pointingLine }) => {
  const containerRef = useRef(null);
  const stateRef = useRef(resolveState(state, emotion));
  const speakingRef = useRef(Boolean(isSpeaking));
  const fallbackActivityRef = useRef({ speaking: false, boundaryTick: 0 });
  const rigRef = useRef(null);

  useEffect(() => {
    stateRef.current = resolveState(state, emotion);
  }, [state, emotion]);

  useEffect(() => {
    speakingRef.current = Boolean(isSpeaking);
  }, [isSpeaking]);

  useEffect(() => {
    if (!pointingLine) return;
    // Reserved for future gaze targeting; the pointing_error state already
    // turns the mentor toward the highlighted code panel.
  }, [pointingLine]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return undefined;

    const width = container.clientWidth || 440;
    const height = container.clientHeight || 560;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(30, width / height, 0.1, 100);
    camera.position.set(0, 1.62, 5.7);
    camera.lookAt(0, 1.45, 0);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.domElement.className = 'avatar-webgl';
    container.appendChild(renderer.domElement);

    // ---------- Lighting ----------
    scene.add(new THREE.HemisphereLight(0xdbeafe, 0x16213d, 1.25));

    const keyLight = new THREE.DirectionalLight(0xffffff, 2.35);
    keyLight.position.set(2.4, 4.4, 4.4);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.near = 1;
    keyLight.shadow.camera.far = 14;
    keyLight.shadow.camera.left = -3;
    keyLight.shadow.camera.right = 3;
    keyLight.shadow.camera.top = 4;
    keyLight.shadow.camera.bottom = -1;
    keyLight.shadow.bias = -0.0006;
    scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight(0x7c9cff, 1.5);
    rimLight.position.set(-3.2, 2.8, 2.2);
    scene.add(rimLight);

    const fillLight = new THREE.DirectionalLight(0x38bdf8, 0.7);
    fillLight.position.set(0, 1.0, 3.5);
    scene.add(fillLight);

    // ---------- Materials ----------
    const materials = {
      skin: createMaterial(0xf0c4a0, { roughness: 0.6 }),
      skinDark: createMaterial(0xdda87f, { roughness: 0.65 }),
      cheek: new THREE.MeshBasicMaterial({ color: 0xf59e9e, transparent: true, opacity: 0.28 }),
      hair: createMaterial(0x2b1e18, { roughness: 0.74 }),
      blazer: createMaterial(0x2f4a82, { roughness: 0.68 }),
      blazerDark: createMaterial(0x22365f, { roughness: 0.7 }),
      shirt: createMaterial(0xf1f5ff, { roughness: 0.5 }),
      tie: createMaterial(0xf59e0b, { roughness: 0.48 }),
      button: createMaterial(0xdbeafe, { metalness: 0.5, roughness: 0.35 }),
      eyeWhite: new THREE.MeshBasicMaterial({ color: 0xf8fafc }),
      iris: new THREE.MeshBasicMaterial({ color: 0x3b6ea8 }),
      pupil: new THREE.MeshBasicMaterial({ color: 0x0a1222 }),
      eyeShine: new THREE.MeshBasicMaterial({ color: 0xffffff }),
      brow: createMaterial(0x2b1e18, { roughness: 0.8 }),
      glasses: new THREE.MeshStandardMaterial({ color: 0x121a2c, metalness: 0.7, roughness: 0.28 }),
      mouthInside: new THREE.MeshBasicMaterial({ color: 0x5f1d1d }),
      lip: new THREE.MeshBasicMaterial({ color: 0x9c4747 }),
      pedestal: createMaterial(0x1a2a4c, { roughness: 0.42, metalness: 0.35 }),
      pedestalRing: new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.55 }),
    };

    // ---------- Pedestal ----------
    const pedestal = addMesh(
      scene,
      new THREE.CylinderGeometry(0.46, 0.53, 0.16, 48),
      materials.pedestal,
      [0, 0.50, 0],
      { receiveShadow: true }
    );
    pedestal.castShadow = true;

    const glowRing = addMesh(
      scene,
      new THREE.TorusGeometry(0.50, 0.016, 10, 72),
      materials.pedestalRing,
      [0, 0.585, 0],
      { rotation: [Math.PI / 2, 0, 0], castShadow: false }
    );

    const innerRing = addMesh(
      scene,
      new THREE.TorusGeometry(0.36, 0.008, 8, 64),
      new THREE.MeshBasicMaterial({ color: 0x7c9cff, transparent: true, opacity: 0.4 }),
      [0, 0.587, 0],
      { rotation: [Math.PI / 2, 0, 0], castShadow: false }
    );

    // ---------- Character ----------
    const character = new THREE.Group();
    scene.add(character);

    const BASE_TORSO_Y = 1.10;
    const torsoGroup = new THREE.Group();
    torsoGroup.position.set(0, BASE_TORSO_Y, 0);
    character.add(torsoGroup);

    // Torso / blazer
    addMesh(
      torsoGroup,
      new THREE.CapsuleGeometry(0.34, 0.34, 10, 28),
      materials.blazer,
      [0, 0, 0]
    );

    // Shirt V
    const shirtShape = new THREE.Shape();
    shirtShape.moveTo(-0.115, 0.285);
    shirtShape.lineTo(0.115, 0.285);
    shirtShape.lineTo(0, -0.02);
    shirtShape.closePath();
    addMesh(torsoGroup, new THREE.ShapeGeometry(shirtShape), materials.shirt, [0, 0.03, 0.342], {
      castShadow: false,
    });

    // Tie
    const tieShape = new THREE.Shape();
    tieShape.moveTo(-0.034, 0.21);
    tieShape.lineTo(0.034, 0.21);
    tieShape.lineTo(0.022, -0.02);
    tieShape.lineTo(0, -0.075);
    tieShape.lineTo(-0.022, -0.02);
    tieShape.closePath();
    addMesh(torsoGroup, new THREE.ShapeGeometry(tieShape), materials.tie, [0, 0.06, 0.348], {
      castShadow: false,
    });

    // Lapels
    addMesh(torsoGroup, new THREE.BoxGeometry(0.05, 0.30, 0.018), materials.blazerDark, [-0.105, 0.155, 0.335], {
      rotation: [0, 0, -0.32],
      castShadow: false,
    });
    addMesh(torsoGroup, new THREE.BoxGeometry(0.05, 0.30, 0.018), materials.blazerDark, [0.105, 0.155, 0.335], {
      rotation: [0, 0, 0.32],
      castShadow: false,
    });

    // Buttons
    [-0.12, -0.22].forEach((y) => {
      addMesh(torsoGroup, new THREE.SphereGeometry(0.018, 12, 10), materials.button, [0, y, 0.328], {
        castShadow: false,
      });
    });

    // Neck
    addMesh(
      torsoGroup,
      new THREE.CylinderGeometry(0.085, 0.098, 0.16, 20),
      materials.skinDark,
      [0, 0.545, 0]
    );

    // ---------- Head ----------
    const headGroup = new THREE.Group();
    headGroup.position.set(0, 0.60, 0);
    torsoGroup.add(headGroup);

    addMesh(
      headGroup,
      new THREE.SphereGeometry(0.30, 40, 32),
      materials.skin,
      [0, 0.24, 0],
      { scale: [0.95, 1.08, 0.92] }
    );

    // Ears
    addMesh(headGroup, new THREE.SphereGeometry(0.075, 18, 14), materials.skinDark, [-0.295, 0.25, 0], {
      scale: [0.45, 0.8, 0.55],
    });
    addMesh(headGroup, new THREE.SphereGeometry(0.075, 18, 14), materials.skinDark, [0.295, 0.25, 0], {
      scale: [0.45, 0.8, 0.55],
    });

    // Hair cap + fringe + sides
    addMesh(
      headGroup,
      new THREE.SphereGeometry(0.312, 40, 24, 0, Math.PI * 2, 0, Math.PI * 0.31),
      materials.hair,
      [0, 0.25, -0.01],
      { scale: [1.0, 1.06, 0.97], rotation: [-0.14, 0, 0] }
    );
    addMesh(headGroup, new THREE.SphereGeometry(0.18, 24, 16), materials.hair, [0.045, 0.475, 0.165], {
      scale: [1.22, 0.4, 0.6],
      rotation: [0.28, 0, -0.15],
      castShadow: false,
    });
    addMesh(headGroup, new THREE.SphereGeometry(0.16, 24, 16), materials.hair, [-0.12, 0.46, 0.155], {
      scale: [0.9, 0.38, 0.56],
      rotation: [0.25, 0, 0.28],
      castShadow: false,
    });
    addMesh(headGroup, new THREE.SphereGeometry(0.12, 20, 14), materials.hair, [-0.255, 0.335, 0.035], {
      scale: [0.55, 0.85, 0.72],
      castShadow: false,
    });
    addMesh(headGroup, new THREE.SphereGeometry(0.12, 20, 14), materials.hair, [0.255, 0.335, 0.035], {
      scale: [0.55, 0.85, 0.72],
      castShadow: false,
    });

    // Cheeks
    [-0.172, 0.172].forEach((x) => {
      addMesh(headGroup, new THREE.CircleGeometry(0.043, 20), materials.cheek, [x, 0.205, 0.231], {
        castShadow: false,
      });
    });

    // Eyes
    const eyes = [-0.108, 0.108].map((x) => {
      const eyeGroup = new THREE.Group();
      eyeGroup.position.set(x, 0.30, 0.272);
      headGroup.add(eyeGroup);

      addMesh(eyeGroup, new THREE.CircleGeometry(0.078, 32), materials.eyeWhite, [0, 0, 0], {
        scale: [0.9, 1.05, 1],
        castShadow: false,
      });

      const pupilGroup = new THREE.Group();
      pupilGroup.position.set(0, 0, 0.004);
      eyeGroup.add(pupilGroup);

      addMesh(pupilGroup, new THREE.CircleGeometry(0.042, 24), materials.iris, [0, 0, 0], {
        castShadow: false,
      });
      addMesh(pupilGroup, new THREE.CircleGeometry(0.023, 20), materials.pupil, [0, 0, 0.002], {
        castShadow: false,
      });
      addMesh(pupilGroup, new THREE.CircleGeometry(0.010, 14), materials.eyeShine, [0.015, 0.018, 0.004], {
        castShadow: false,
      });

      return { eyeGroup, pupilGroup };
    });

    // Eyebrows (capsules rotated horizontally; animated tilt)
    const browGeometry = new THREE.CapsuleGeometry(0.012, 0.085, 4, 10);
    const leftBrow = addMesh(headGroup, browGeometry, materials.brow, [0.108, 0.405, 0.262], {
      rotation: [0, 0, Math.PI / 2],
      castShadow: false,
    });
    const rightBrow = addMesh(headGroup, browGeometry, materials.brow, [-0.108, 0.405, 0.262], {
      rotation: [0, 0, Math.PI / 2],
      castShadow: false,
    });

    // Glasses
    [-0.108, 0.108].forEach((x) => {
      const ring = addMesh(
        headGroup,
        new THREE.TorusGeometry(0.086, 0.008, 8, 28),
        materials.glasses,
        [x, 0.30, 0.284],
        { scale: [1, 1.08, 1], castShadow: false }
      );
      ring.userData.isGlasses = true;
      const side = Math.sign(x);
      addMesh(
        headGroup,
        new THREE.BoxGeometry(0.012, 0.010, 0.165),
        materials.glasses,
        [x + side * 0.078, 0.305, 0.205],
        { castShadow: false }
      );
    });
    addMesh(headGroup, new THREE.BoxGeometry(0.058, 0.012, 0.012), materials.glasses, [0, 0.31, 0.284], {
      castShadow: false,
    });

    // Nose
    addMesh(headGroup, new THREE.SphereGeometry(0.03, 16, 12), materials.skinDark, [0, 0.235, 0.283], {
      scale: [0.82, 1.1, 1],
      castShadow: false,
    });

    // Mouth (animated by lip-sync)
    const mouthGroup = new THREE.Group();
    mouthGroup.position.set(0, 0.138, 0.268);
    headGroup.add(mouthGroup);

    const mouthFill = addMesh(
      mouthGroup,
      new THREE.CircleGeometry(0.055, 24),
      materials.mouthInside,
      [0, 0, 0],
      { scale: [1.25, 0.3, 1], castShadow: false }
    );

    const smileCurve = addMesh(
      mouthGroup,
      new THREE.TorusGeometry(0.062, 0.009, 8, 24, Math.PI),
      materials.lip,
      [0, 0.012, 0.004],
      { rotation: [0, 0, Math.PI], scale: [1, 0.8, 1], castShadow: false }
    );

    // ---------- Arms ----------
    const createArm = (side) => {
      const arm = new THREE.Group();
      arm.position.set(side * 0.405, 0.345, 0);
      torsoGroup.add(arm);

      addMesh(arm, new THREE.SphereGeometry(0.105, 20, 16), materials.blazer, [0, 0, 0]);

      const upperGeometry = new THREE.CapsuleGeometry(0.072, 0.27, 6, 14);
      upperGeometry.translate(0, -0.20, 0);
      addMesh(arm, upperGeometry, materials.blazer, [0, 0, 0]);

      const forearm = new THREE.Group();
      forearm.position.set(0, -0.40, 0);
      arm.add(forearm);

      const foreGeometry = new THREE.CapsuleGeometry(0.062, 0.24, 6, 14);
      foreGeometry.translate(0, -0.18, 0);
      addMesh(forearm, foreGeometry, materials.blazer, [0, 0, 0]);

      // Shirt cuff
      addMesh(
        forearm,
        new THREE.CylinderGeometry(0.064, 0.064, 0.035, 16),
        materials.shirt,
        [0, -0.355, 0],
        { castShadow: false }
      );

      // Hand
      const hand = new THREE.Group();
      hand.position.set(0, -0.39, 0);
      forearm.add(hand);

      addMesh(hand, new THREE.SphereGeometry(0.078, 18, 14), materials.skin, [0, -0.028, 0], {
        scale: [0.85, 1.0, 0.68],
      });

      // Extended index finger (points along the arm direction)
      const fingerGeometry = new THREE.CapsuleGeometry(0.021, 0.10, 4, 10);
      fingerGeometry.translate(0, -0.05, 0);
      addMesh(hand, fingerGeometry, materials.skin, [side * -0.034, -0.072, 0.012]);

      // Thumb
      addMesh(hand, new THREE.SphereGeometry(0.028, 12, 10), materials.skin, [side * 0.06, -0.03, 0.03], {
        scale: [0.9, 1.25, 0.9],
      });

      // Curled fingers
      [-0.012, 0.014, 0.04].forEach((x) => {
        addMesh(hand, new THREE.SphereGeometry(0.024, 10, 8), materials.skin, [x * side, -0.052, 0.006], {
          scale: [0.9, 1.0, 0.85],
        });
      });

      return { arm, forearm, hand };
    };

    const leftArm = createArm(1);   // character's left = viewer's right (+x)
    const rightArm = createArm(-1); // character's right = viewer's left (-x)

    // Initial neutral pose
    leftArm.arm.rotation.set(-0.06, 0, 0.14);
    leftArm.forearm.rotation.set(-0.18, 0, 0);
    rightArm.arm.rotation.set(-0.06, 0, -0.14);
    rightArm.forearm.rotation.set(-0.18, 0, 0);
    leftBrow.rotation.z = Math.PI / 2;
    rightBrow.rotation.z = Math.PI / 2;

    const rig = {
      pose: {
        rootRotY: 0,
        rootX: 0,
        rootY: 0,
        headX: 0.02,
        headY: 0,
        headZ: 0,
        browY: 0.405,
        browTilt: 0,
        pupilX: 0,
        pupilY: 0,
        eyeOpen: 1,
        smileX: 1,
        smileY: 0.8,
        lArmX: -0.06,
        lArmY: 0,
        lArmZ: 0.14,
        lForeX: -0.18,
        lForeZ: 0,
        rArmX: -0.06,
        rArmY: 0,
        rArmZ: -0.14,
        rForeX: -0.18,
        rForeZ: 0,
      },
    };
    rigRef.current = rig;

    // ---------- Animation loop ----------
    const clock = new THREE.Clock();
    let rafId = 0;
    let blinkAt = 2.2 + Math.random() * 2.5;
    let blinkStart = -1;
    let pulse = 0;
    let mouthOpen = 0.06;
    let lastBoundary = 0;

    const getFallbackTarget = (t, stateName) => {
      const target = {
        rootRotY: 0,
        rootX: 0,
        rootY: 0,
        headX: 0.02 + Math.sin(t * 0.7) * 0.02,
        headY: Math.sin(t * 0.45) * 0.055,
        headZ: Math.sin(t * 0.5) * 0.012,
        browY: 0.407 + Math.sin(t * 0.8) * 0.003,
        browTilt: 0.02 * Math.sin(t * 0.6),
        pupilX: Math.sin(t * 0.55) * 0.012,
        pupilY: Math.cos(t * 0.4) * 0.004,
        eyeOpen: 1,
        smileX: 1.0,
        smileY: 0.8,
        lArmX: -0.06 + Math.sin(t * 1.1) * 0.015,
        lArmY: 0,
        lArmZ: 0.14 + Math.sin(t * 1.2) * 0.01,
        lForeX: -0.18 + Math.sin(t * 1.3) * 0.015,
        lForeZ: 0,
        rArmX: -0.06 - Math.sin(t * 1.1) * 0.015,
        rArmY: 0,
        rArmZ: -0.14 - Math.sin(t * 1.2) * 0.01,
        rForeX: -0.18 - Math.sin(t * 1.3) * 0.015,
        rForeZ: 0,
      };

      if (stateName === 'thinking') {
        target.rootRotY = -0.03;
        target.headX = -0.13 + Math.sin(t * 0.9) * 0.02;
        target.headY = -0.24 + Math.sin(t * 0.7) * 0.035;
        target.headZ = 0.07;
        target.browY = 0.424 + Math.sin(t * 1.4) * 0.004;
        target.browTilt = -0.14;
        target.pupilX = -0.014 + Math.sin(t * 1.2) * 0.004;
        target.pupilY = 0.017;
        target.eyeOpen = 0.92;
        target.smileX = 0.82;
        target.smileY = 0.55;
        target.rArmX = -0.72;
        target.rArmY = 0.15;
        target.rArmZ = 0.38;
        target.rForeX = -1.85;
        target.rForeZ = 0.35;
        target.lArmX = -0.10;
        target.lArmZ = 0.20;
        target.lForeX = -0.55;
        target.lForeZ = 0.10;
      } else if (stateName === 'pointing_error') {
        target.rootRotY = 0.15 + Math.sin(t * 1.5) * 0.01;
        target.rootX = -0.2;
        target.headX = 0.04;
        target.headY = 0.27 + Math.sin(t * 1.2) * 0.02;
        target.headZ = 0.035;
        target.browY = 0.394;
        target.browTilt = 0.2;
        target.pupilX = 0.017;
        target.pupilY = -0.006;
        target.eyeOpen = 0.95;
        target.smileX = 0.95;
        target.smileY = 0.55;
        target.lArmX = -0.26;
        target.lArmY = 0;
        target.lArmZ = 1.08 + Math.sin(t * 2.4) * 0.02;
        target.lForeX = 0;
        target.lForeZ = 0.04;
        target.rArmX = -0.15;
        target.rArmY = 0;
        target.rArmZ = -0.30;
        target.rForeX = -0.55;
        target.rForeZ = -0.18;
      } else if (stateName === 'explaining') {
        target.headX = 0.03 + Math.sin(t * 1.9) * 0.035;
        target.headY = Math.sin(t * 0.95) * 0.09;
        target.headZ = Math.sin(t * 1.4) * 0.025;
        target.browY = 0.419 + Math.sin(t * 2.1) * 0.006;
        target.browTilt = -0.06 + Math.sin(t * 1.6) * 0.06;
        target.pupilX = Math.sin(t * 0.9) * 0.011;
        target.pupilY = 0.002;
        target.smileX = 1.06;
        target.smileY = 0.95;
        target.lArmX = -0.52 + Math.sin(t * 2.2) * 0.07;
        target.lArmY = 0.12;
        target.lArmZ = 0.52 + Math.sin(t * 2.2 + 1.0) * 0.10;
        target.lForeX = -1.02 + Math.sin(t * 2.5) * 0.10;
        target.lForeZ = 0.18;
        target.rArmX = -0.48 - Math.sin(t * 2.2) * 0.07;
        target.rArmY = -0.12;
        target.rArmZ = -0.50 + Math.sin(t * 2.2) * 0.10;
        target.rForeX = -0.98 - Math.sin(t * 2.5) * 0.10;
        target.rForeZ = -0.16;
      } else if (stateName === 'success') {
        const bounce = Math.abs(Math.sin(t * 3.0));
        target.rootY = bounce * 0.032;
        target.headX = -0.05 + Math.sin(t * 3) * 0.02;
        target.headY = 0;
        target.headZ = Math.sin(t * 3.1) * 0.035;
        target.browY = 0.432;
        target.browTilt = -0.1;
        target.pupilX = 0;
        target.pupilY = -0.004;
        target.eyeOpen = 0.5;
        target.smileX = 1.22;
        target.smileY = 1.25;
        target.lArmX = -0.3;
        target.lArmY = 0.15;
        target.lArmZ = 2.26 + Math.sin(t * 4) * 0.05;
        target.lForeX = -0.25;
        target.lForeZ = 0.12;
        target.rArmX = -0.3;
        target.rArmY = -0.15;
        target.rArmZ = -2.26 - Math.sin(t * 4) * 0.05;
        target.rForeX = -0.25;
        target.rForeZ = -0.12;
      }

      return target;
    };

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);
      const t = clock.elapsedTime;

      const currentState = stateRef.current;
      const activity = (speechActivityRef && speechActivityRef.current) || fallbackActivityRef.current;
      const speakingNow = Boolean((activity && activity.speaking) || speakingRef.current);

      if (activity && activity.boundaryTick !== lastBoundary) {
        const delta = activity.boundaryTick - lastBoundary;
        lastBoundary = activity.boundaryTick;
        pulse = Math.min(1.2, pulse + 0.55 + Math.min(delta, 3) * 0.1);
      }
      pulse = Math.max(0, pulse - dt * 5.5);

      // Gentle breathing on the bust
      const breath = Math.sin(t * 1.5);
      torsoGroup.position.y = BASE_TORSO_Y + breath * 0.009;
      torsoGroup.scale.set(1 + breath * 0.004, 1 + breath * 0.009, 1 + breath * 0.004);
      materials.pedestalRing.opacity = 0.45 + 0.16 * Math.sin(t * 2);
      innerRing.material.opacity = 0.32 + 0.12 * Math.sin(t * 2 + 1);

      const target = getFallbackTarget(t, currentState);
      const p = rig.pose;

      // Root / head
      p.rootRotY = damp(p.rootRotY, target.rootRotY, 6, dt);
      p.rootX = damp(p.rootX, target.rootX, 6, dt);
      p.rootY = damp(p.rootY, target.rootY, 10, dt);
      character.rotation.y = p.rootRotY;
      character.position.x = p.rootX;
      character.position.y = p.rootY;

      p.headX = damp(p.headX, target.headX, 7, dt);
      p.headY = damp(p.headY, target.headY, 7, dt);
      p.headZ = damp(p.headZ, target.headZ, 7, dt);
      headGroup.rotation.set(p.headX, p.headY, p.headZ);

      // Eyes: state openness + natural blinking + pupil direction
      if (blinkStart < 0 && t > blinkAt) {
        blinkStart = t;
      }
      let blink = 0;
      if (blinkStart >= 0) {
        const phase = (t - blinkStart) / 0.16;
        if (phase >= 1) {
          blinkStart = -1;
          blinkAt = t + 2.1 + Math.random() * 3.1;
        } else {
          blink = Math.sin(Math.max(0, Math.min(1, phase)) * Math.PI);
        }
      }
      p.eyeOpen = damp(p.eyeOpen, target.eyeOpen, 10, dt);
      p.pupilX = damp(p.pupilX, target.pupilX, 9, dt);
      p.pupilY = damp(p.pupilY, target.pupilY, 9, dt);
      const eyeScaleY = Math.max(0.06, p.eyeOpen * (1 - 0.92 * blink));
      eyes.forEach(({ eyeGroup, pupilGroup }) => {
        eyeGroup.scale.set(1, eyeScaleY, 1);
        pupilGroup.position.x = p.pupilX;
        pupilGroup.position.y = p.pupilY;
      });

      // Eyebrows
      p.browY = damp(p.browY, target.browY, 10, dt);
      p.browTilt = damp(p.browTilt, target.browTilt, 10, dt);
      leftBrow.position.y = p.browY;
      rightBrow.position.y = p.browY;
      leftBrow.rotation.z = Math.PI / 2 + p.browTilt;
      rightBrow.rotation.z = Math.PI / 2 - p.browTilt;

      // Mouth: speech lip-sync driven by onstart/onboundary/onend activity
      const lipTarget = speakingNow
        ? Math.min(
            1.3,
            Math.max(
              0.16,
              0.38 +
                0.24 * Math.sin(t * 15.5) +
                0.16 * Math.sin(t * 23.0 + 1.1) +
                0.42 * pulse
            )
          )
        : 0.05;
      mouthOpen = damp(mouthOpen, lipTarget, 18, dt);
      p.smileX = damp(p.smileX, target.smileX, 9, dt);
      p.smileY = damp(p.smileY, target.smileY, 9, dt);
      mouthFill.scale.set(
        (1 + mouthOpen * 0.1) * Math.min(1.18, p.smileX),
        0.24 + mouthOpen * 0.74,
        1
      );
      mouthFill.position.y = -mouthOpen * 0.008;
      smileCurve.scale.set(p.smileX, p.smileY, 1);

      // Arms (articulated shoulders + forearms)
      p.lArmX = damp(p.lArmX, target.lArmX, 7, dt);
      p.lArmY = damp(p.lArmY, target.lArmY, 7, dt);
      p.lArmZ = damp(p.lArmZ, target.lArmZ, 7, dt);
      p.lForeX = damp(p.lForeX, target.lForeX, 7, dt);
      p.lForeZ = damp(p.lForeZ, target.lForeZ, 7, dt);
      p.rArmX = damp(p.rArmX, target.rArmX, 7, dt);
      p.rArmY = damp(p.rArmY, target.rArmY, 7, dt);
      p.rArmZ = damp(p.rArmZ, target.rArmZ, 7, dt);
      p.rForeX = damp(p.rForeX, target.rForeX, 7, dt);
      p.rForeZ = damp(p.rForeZ, target.rForeZ, 7, dt);

      leftArm.arm.rotation.set(p.lArmX, p.lArmY, p.lArmZ);
      leftArm.forearm.rotation.set(p.lForeX, 0, p.lForeZ);
      rightArm.arm.rotation.set(p.rArmX, p.rArmY, p.rArmZ);
      rightArm.forearm.rotation.set(p.rForeX, 0, p.rForeZ);

      // Keep the pedestal fixed while the character bounces on success.
      pedestal.position.y = 0.50;
      glowRing.position.y = 0.585;

      renderer.render(scene, camera);
    };

    animate();

    // Resize handling
    const handleResize = () => {
      const w = container.clientWidth;
      const h = container.clientHeight;
      if (!w || !h) return;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    const observer = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(handleResize) : null;
    if (observer) observer.observe(container);
    window.addEventListener('resize', handleResize);

    return () => {
      cancelAnimationFrame(rafId);
      if (observer) observer.disconnect();
      window.removeEventListener('resize', handleResize);
      scene.traverse((object) => {
        if (object.isMesh) {
          object.geometry?.dispose();
          if (Array.isArray(object.material)) {
            object.material.forEach((material) => material.dispose?.());
          } else {
            object.material?.dispose?.();
          }
        }
      });
      renderer.dispose();
      if (renderer.domElement.parentNode === container) {
        container.removeChild(renderer.domElement);
      }
      rigRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="avatar-container">
      <div ref={containerRef} className="avatar-canvas" />
    </div>
  );
};

export default Avatar3D;
