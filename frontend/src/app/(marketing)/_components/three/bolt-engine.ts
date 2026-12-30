/**
 * Three.js engine for the interactive Bolt character.
 * Loaded on demand (dynamic import) so three.js stays out of the initial bundle.
 * One compact GLB holds the rigged mesh + 15 animation clips (meshopt + WebP).
 */

import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

import type {
  BoltEngine,
  BoltEngineOptions,
  BoltPlayOptions,
  BoltVariant,
} from './bolt-types';

const DEFAULT_MODEL_URL = '/characters/bolt.glb';
const MODEL_HEIGHT = 2;
const FADE_ONE_SHOT = 0.22;
const FADE_IDLE = 0.4;

type VariantProfile = {
  cameraPos: [number, number, number];
  cameraTarget: [number, number, number];
  envIntensity: number;
  envMapIntensity: number;
  keyIntensity: number;
  fillIntensity: number;
  rimIntensity: number;
  shadows: boolean;
  groundShadow: boolean;
  /** Device-pixel-ratio cap for the canvas backbuffer. */
  maxDpr: number;
  /** Optional render cap for decorative / small figures. */
  maxFps?: number;
};

const PROFILES: Record<BoltVariant, VariantProfile> = {
  studio: {
    cameraPos: [0, 1.12, 5.62],
    cameraTarget: [0, 1.0, 0],
    envIntensity: 0.65,
    envMapIntensity: 0.85,
    keyIntensity: 2.1,
    fillIntensity: 0.75,
    rimIntensity: 1.25,
    shadows: true,
    groundShadow: true,
    maxDpr: 2,
  },
  hero: {
    cameraPos: [0, 1.06, 4.95],
    cameraTarget: [0, 0.96, 0],
    envIntensity: 0.65,
    envMapIntensity: 0.85,
    keyIntensity: 2.1,
    fillIntensity: 0.8,
    rimIntensity: 1.35,
    shadows: true,
    groundShadow: true,
    maxDpr: 2,
  },
  compact: {
    // A little extra distance keeps leap/spin reactions inside the tight crop.
    cameraPos: [0, 1.05, 5.06],
    cameraTarget: [0, 0.96, 0],
    envIntensity: 0.7,
    envMapIntensity: 0.7,
    keyIntensity: 2.4,
    fillIntensity: 1.0,
    rimIntensity: 1.5,
    shadows: false,
    groundShadow: false,
    maxDpr: 1.5,
    maxFps: 30,
  },
  stream: {
    cameraPos: [0, 1.152, 9.23],
    cameraTarget: [0, 1.152, 0],
    envIntensity: 0.55,
    envMapIntensity: 0.7,
    keyIntensity: 2.6,
    fillIntensity: 1.15,
    rimIntensity: 1.7,
    shadows: false,
    groundShadow: false,
    maxDpr: 1.5,
    maxFps: 30,
  },
  card: {
    cameraPos: [0, 1.12, 5.62],
    cameraTarget: [0, 1.0, 0],
    envIntensity: 0.65,
    envMapIntensity: 0.85,
    keyIntensity: 2.1,
    fillIntensity: 0.75,
    rimIntensity: 1.25,
    shadows: true,
    groundShadow: true,
    maxDpr: 1.5,
    maxFps: 30,
  },
};

function isAbortError(error: unknown) {
  return error instanceof DOMException && error.name === 'AbortError';
}

export async function createBoltEngine(
  options: BoltEngineOptions,
): Promise<BoltEngine> {
  const {
    canvas,
    container,
    reducedMotion,
    signal,
    onReady,
    onClipChange,
    onClipFinished,
    variant = 'studio',
    modelUrl = DEFAULT_MODEL_URL,
    greet = true,
    tilt = true,
  } = options;
  const profile = PROFILES[variant] ?? PROFILES.studio;
  const tiltEnabled = tilt && !reducedMotion;

  const throwIfAborted = () => {
    if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
  };
  throwIfAborted();

  let renderer: THREE.WebGLRenderer | null = null;
  let envRT: THREE.WebGLRenderTarget | null = null;
  let pmrem: THREE.PMREMGenerator | null = null;
  let mixer: THREE.AnimationMixer | null = null;
  let root: THREE.Object3D | null = null;

  const cleanups: Array<() => void> = [];

  try {
    renderer = new THREE.WebGLRenderer({
      canvas,
      alpha: true,
      antialias: true,
      powerPreference: 'high-performance',
    });
    renderer.setClearColor(0x000000, 0);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.NeutralToneMapping;
    renderer.toneMappingExposure = 1.0;
    renderer.shadowMap.enabled = profile.shadows;
    renderer.shadowMap.type = THREE.PCFShadowMap;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(28, 4 / 3, 0.1, 40);
    camera.position.set(...profile.cameraPos);
    camera.lookAt(...profile.cameraTarget);

    // Studio reflections for the PBR white body.
    pmrem = new THREE.PMREMGenerator(renderer);
    const envScene = new RoomEnvironment();
    envRT = pmrem.fromScene(envScene, 0.04);
    scene.environment = envRT.texture;
    scene.environmentIntensity = profile.envIntensity;
    envScene.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        obj.geometry.dispose();
        const mat = obj.material;
        if (Array.isArray(mat)) mat.forEach((m) => m.dispose());
        else mat.dispose();
      }
    });

    // Key light (casts the grounding shadow) + cool fill + mint rim.
    const keyLight = new THREE.DirectionalLight(0xffffff, profile.keyIntensity);
    keyLight.position.set(2.4, 4.6, 3.4);
    keyLight.castShadow = profile.shadows;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.near = 0.5;
    keyLight.shadow.camera.far = 14;
    keyLight.shadow.camera.left = -2.4;
    keyLight.shadow.camera.right = 2.4;
    keyLight.shadow.camera.top = 3.4;
    keyLight.shadow.camera.bottom = -1.4;
    keyLight.shadow.bias = -0.0004;
    keyLight.shadow.normalBias = 0.025;
    keyLight.shadow.radius = 5;
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(
      0x7dd3fc,
      profile.fillIntensity,
    );
    fillLight.position.set(-3.2, 1.6, 2.6);
    scene.add(fillLight);

    const rimLight = new THREE.DirectionalLight(0x3ef2c8, profile.rimIntensity);
    rimLight.position.set(0.6, 2.8, -3.4);
    scene.add(rimLight);

    if (profile.groundShadow) {
      // Soft transparent shadow catcher so the character is grounded.
      const ground = new THREE.Mesh(
        new THREE.PlaneGeometry(14, 14),
        new THREE.ShadowMaterial({ opacity: 0.22, color: 0x0b1324 }),
      );
      ground.rotation.x = -Math.PI / 2;
      ground.position.y = 0.001;
      ground.receiveShadow = true;
      scene.add(ground);
    }

    const pivot = new THREE.Group();
    scene.add(pivot);

    const loader = new GLTFLoader();
    loader.setMeshoptDecoder(
      MeshoptDecoder as unknown as Parameters<
        GLTFLoader['setMeshoptDecoder']
      >[0],
    );
    const gltf = await loader.loadAsync(modelUrl);
    throwIfAborted();

    root = gltf.scene;
    root.updateMatrixWorld(true);

    // Normalise: 2 units tall, standing on y = 0, centred on x/z.
    const box = new THREE.Box3().setFromObject(root);
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());
    const scale = MODEL_HEIGHT / Math.max(size.y, 0.001);
    root.scale.setScalar(scale);
    root.position.set(-center.x * scale, -box.min.y * scale, -center.z * scale);

    root.traverse((obj) => {
      if (obj instanceof THREE.SkinnedMesh || obj instanceof THREE.Mesh) {
        obj.castShadow = true;
        obj.receiveShadow = false;
        obj.frustumCulled = false;
        const materials = Array.isArray(obj.material)
          ? obj.material
          : [obj.material];
        materials.forEach((material) => {
          if ('envMapIntensity' in material) {
            (material as THREE.MeshStandardMaterial).envMapIntensity =
              profile.envMapIntensity;
          }
          material.needsUpdate = true;
        });
      }
    });

    pivot.add(root);

    mixer = new THREE.AnimationMixer(root);
    const actions = new Map<string, THREE.AnimationAction>();
    const clips: string[] = [];
    for (const clip of gltf.animations) {
      const name = clip.name?.trim();
      if (!name || actions.has(name)) continue;
      actions.set(name, mixer.clipAction(clip));
      clips.push(name);
    }
    const idleName = actions.has('idle') ? 'idle' : (clips[0] ?? null);

    let activeName: string | null = null;
    let currentAction: THREE.AnimationAction | null = null;

    const onFinished = (event: { action: THREE.AnimationAction }) => {
      if (!currentAction || event.action !== currentAction) return;
      if (!activeName || activeName === idleName) return;
      const finishedName = activeName;
      if (idleName) {
        playClip(idleName);
      } else {
        activeName = null;
        currentAction = null;
      }
      onClipFinished?.(finishedName);
    };
    mixer.addEventListener('finished', onFinished);

    /* ------------------------------ crown ----------------------------- */

    type CrownHandle = {
      group: THREE.Group;
      baseScale: THREE.Vector3;
      progress: number;
    };

    const createCrown = (): CrownHandle | null => {
      if (!root) return null;
      const head = root.getObjectByName('Head');
      if (!head) return null;
      root.updateMatrixWorld(true);

      const gold = new THREE.MeshStandardMaterial({
        color: 0xffd23f,
        metalness: 0.55,
        roughness: 0.3,
        emissive: 0x4a3500,
        emissiveIntensity: 0.5,
      });
      const gem = new THREE.MeshStandardMaterial({
        color: 0x3ef2c8,
        metalness: 0.1,
        roughness: 0.2,
        emissive: 0x0a5a47,
        emissiveIntensity: 0.6,
      });

      const group = new THREE.Group();
      const band = new THREE.Mesh(
        new THREE.CylinderGeometry(0.2, 0.175, 0.085, 10, 1),
        gold,
      );
      band.position.y = 0.0425;
      group.add(band);

      const spikes = 5;
      const spikeGeo = new THREE.ConeGeometry(0.05, 0.115, 4);
      for (let i = 0; i < spikes; i += 1) {
        const angle = (i / spikes) * Math.PI * 2 + Math.PI / spikes;
        const spike = new THREE.Mesh(spikeGeo, gold);
        spike.position.set(
          Math.cos(angle) * 0.175,
          0.085 + 0.0575,
          Math.sin(angle) * 0.175,
        );
        spike.rotation.y = Math.PI / 4;
        group.add(spike);
      }
      const gemMesh = new THREE.Mesh(
        new THREE.BoxGeometry(0.045, 0.045, 0.035),
        gem,
      );
      gemMesh.position.set(0, 0.045, 0.195);
      group.add(gemMesh);

      // Sit the crown on top of the head (normalised model is 2 units tall,
      // centred on x/z, so the top of the head is (0, 2, 0) in rest pose).
      const desired = new THREE.Matrix4().compose(
        new THREE.Vector3(0, MODEL_HEIGHT - 0.055, 0),
        new THREE.Quaternion(),
        new THREE.Vector3(1, 1, 1),
      );
      const local = new THREE.Matrix4()
        .copy(head.matrixWorld)
        .invert()
        .multiply(desired);
      const localPos = new THREE.Vector3();
      const localQuat = new THREE.Quaternion();
      const localScale = new THREE.Vector3();
      local.decompose(localPos, localQuat, localScale);
      group.position.copy(localPos);
      group.quaternion.copy(localQuat);
      const baseScale = localScale.clone();
      group.scale.copy(baseScale).multiplyScalar(0);
      group.visible = false;
      head.add(group);
      return { group, baseScale, progress: 0 };
    };

    const crown = createCrown();

    /* ----------------------------- sizing ----------------------------- */

    const resize = () => {
      if (!renderer) return;
      const width = Math.max(1, container.clientWidth);
      const height = Math.max(1, container.clientHeight);
      const dpr = Math.min(window.devicePixelRatio || 1, profile.maxDpr);
      renderer.setPixelRatio(dpr);
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      dirty = true;
      ensureLoop();
    };

    /* -------------------------- loop & state -------------------------- */

    let raf = 0;
    let lastTime = 0;
    let lastFrameTime = 0;
    let dirty = true;
    let started = false;
    let visible = true;

    let curTilt = 0;
    let targetTilt = 0;
    let curYaw = 0;
    let targetYaw = 0;
    let appliedRotation = 0;

    const tick = (now: number) => {
      raf = 0;
      if (!renderer || !mixer) return;
      if (profile.maxFps) {
        const minGap = 1000 / profile.maxFps;
        if (lastFrameTime && now - lastFrameTime < minGap - 1) {
          raf = requestAnimationFrame(tick);
          return;
        }
        lastFrameTime = now;
      }
      const dt = lastTime ? Math.min(0.1, (now - lastTime) / 1000) : 0.016;
      lastTime = now;

      const isIdleClip = idleName !== null && activeName === idleName;
      const hasActiveClip = currentAction !== null;
      const motionOn = hasActiveClip && (!reducedMotion || !isIdleClip);
      let renderNeeded = dirty;

      if (motionOn) {
        mixer.update(dt);
        renderNeeded = true;
      }

      // Pop the crown in while "royal" plays and out when it ends.
      let crownMoving = false;
      if (crown) {
        const crownTarget = activeName === 'royal' ? 1 : 0;
        if (crown.progress !== crownTarget) {
          const step = dt * (crownTarget > crown.progress ? 6 : 8);
          crown.progress += (crownTarget - crown.progress) * Math.min(1, step);
          if (Math.abs(crownTarget - crown.progress) < 0.01) {
            crown.progress = crownTarget;
          }
          crown.group.scale
            .copy(crown.baseScale)
            .multiplyScalar(0.5 + 0.5 * crown.progress);
          crown.group.visible = crown.progress > 0.01;
          renderNeeded = true;
          crownMoving = crown.progress !== crownTarget;
        }
      }

      let tiltMoving = false;
      if (tiltEnabled) {
        const k = 1 - Math.exp(-dt * 6);
        curTilt += (targetTilt - curTilt) * k;
        if (Math.abs(curTilt - targetTilt) < 0.002) curTilt = targetTilt;
        tiltMoving = curTilt !== targetTilt;
      }

      let yawMoving = false;
      if (curYaw !== targetYaw) {
        const k = 1 - Math.exp(-dt * 11);
        curYaw += (targetYaw - curYaw) * k;
        if (Math.abs(targetYaw - curYaw) < 0.002) curYaw = targetYaw;
        yawMoving = curYaw !== targetYaw;
      }

      const nextRotation = curYaw + curTilt;
      if (Math.abs(nextRotation - appliedRotation) > 0.0005) {
        pivot.rotation.y = nextRotation;
        appliedRotation = nextRotation;
        renderNeeded = true;
      }

      if (renderNeeded && visible) {
        renderer.render(scene, camera);
        dirty = false;
        if (!started) {
          started = true;
          onReady();
        }
      }

      const stillAnimating = hasActiveClip && (!reducedMotion || !isIdleClip);
      const keepGoing =
        visible &&
        !document.hidden &&
        (stillAnimating || tiltMoving || yawMoving || crownMoving);
      if (keepGoing) {
        raf = requestAnimationFrame(tick);
      }
    };

    const ensureLoop = () => {
      if (raf || !visible || document.hidden) return;
      lastTime = 0;
      raf = requestAnimationFrame(tick);
    };

    function playClip(clip: string, loop = false) {
      if (!mixer) return;
      const requested = clip.trim();
      const resolved = actions.has(requested) ? requested : idleName;
      if (!resolved) return;
      const next = actions.get(resolved);
      if (!next) return;
      const prev = currentAction;
      const isIdle = resolved === idleName;
      activeName = resolved;

      next.reset();
      if (isIdle) {
        if (reducedMotion) {
          next.setLoop(THREE.LoopRepeat, 1);
          next.clampWhenFinished = true;
          next.setEffectiveTimeScale(1);
          next.setEffectiveWeight(1);
          next.play();
          next.paused = true;
          next.time = 0;
        } else {
          next.setLoop(THREE.LoopPingPong, Infinity);
          next.clampWhenFinished = false;
          next.setEffectiveTimeScale(1);
          next.setEffectiveWeight(1);
          next.play();
        }
      } else {
        if (loop) {
          next.setLoop(THREE.LoopRepeat, Infinity);
          next.clampWhenFinished = false;
        } else {
          next.setLoop(THREE.LoopOnce, 1);
          next.clampWhenFinished = true;
        }
        next.setEffectiveTimeScale(1);
        next.setEffectiveWeight(1);
        next.play();
      }

      if (reducedMotion) {
        actions.forEach((action) => {
          if (action !== next) action.stop();
        });
        if (isIdle) {
          next.paused = true;
          next.time = 0;
        }
      } else if (prev && prev !== next) {
        next.crossFadeFrom(prev, isIdle ? FADE_IDLE : FADE_ONE_SHOT, false);
      }

      currentAction = next;
      onClipChange(resolved);
      dirty = true;
      if (reducedMotion) mixer.update(0);
      ensureLoop();
    }

    /* ------------------------------ events ---------------------------- */

    const onPointerMove = (event: PointerEvent) => {
      if (!tiltEnabled || event.pointerType !== 'mouse') return;
      const rect = container.getBoundingClientRect();
      if (!rect.width) return;
      const nx = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      targetTilt = Math.max(-1, Math.min(1, nx)) * 0.32;
      ensureLoop();
    };
    const onPointerLeave = () => {
      targetTilt = 0;
      ensureLoop();
    };

    container.addEventListener('pointermove', onPointerMove, { passive: true });
    container.addEventListener('pointerleave', onPointerLeave);
    cleanups.push(() => {
      container.removeEventListener('pointermove', onPointerMove);
      container.removeEventListener('pointerleave', onPointerLeave);
    });

    let greeted = false;
    let greetTimer = 0;

    const intersectionObserver = new IntersectionObserver(
      (entries) => {
        visible = entries[entries.length - 1]?.isIntersecting ?? true;
        if (visible) {
          dirty = true;
          ensureLoop();
          // Say hello once, the first time the card enters the viewport.
          if (!greeted && !reducedMotion && greet && actions.has('wave')) {
            greeted = true;
            greetTimer = window.setTimeout(() => {
              if (activeName === idleName && visible) playClip('wave');
            }, 650);
          }
        }
      },
      { rootMargin: '120px 0px' },
    );
    intersectionObserver.observe(container);
    cleanups.push(() => intersectionObserver.disconnect());
    cleanups.push(() => {
      if (greetTimer) window.clearTimeout(greetTimer);
    });

    const resizeObserver = new ResizeObserver(resize);
    resizeObserver.observe(container);
    cleanups.push(() => resizeObserver.disconnect());

    const onVisibilityChange = () => {
      if (!document.hidden) ensureLoop();
    };
    document.addEventListener('visibilitychange', onVisibilityChange);
    cleanups.push(() =>
      document.removeEventListener('visibilitychange', onVisibilityChange),
    );

    cleanups.push(() => {
      if (raf) cancelAnimationFrame(raf);
    });

    /* ----------------------------- startup ---------------------------- */

    resize();
    if (idleName) {
      playClip(idleName);
    } else {
      onClipChange('idle');
    }
    if (reducedMotion && mixer) {
      mixer.update(0);
    }

    let disposed = false;
    return {
      clips: Object.freeze([...clips]),
      play: (clip: string, options?: BoltPlayOptions) => {
        if (disposed) return;
        if (greetTimer) {
          window.clearTimeout(greetTimer);
          greetTimer = 0;
        }
        playClip(clip, options?.loop ?? false);
      },
      setFacing: (yaw: number, immediate = false) => {
        if (disposed) return;
        targetYaw = yaw;
        if (immediate) {
          curYaw = yaw;
          appliedRotation = curYaw + curTilt;
          pivot.rotation.y = appliedRotation;
        }
        dirty = true;
        ensureLoop();
      },
      dispose: () => {
        if (disposed) return;
        disposed = true;
        cleanups.forEach((fn) => fn());
        cleanups.length = 0;
        if (mixer) {
          mixer.removeEventListener('finished', onFinished);
          mixer.stopAllAction();
          if (root) mixer.uncacheRoot(root);
        }
        scene.traverse((obj) => {
          if (obj instanceof THREE.Mesh) {
            obj.geometry.dispose();
            const mats = Array.isArray(obj.material)
              ? obj.material
              : [obj.material];
            mats.forEach((material) => {
              const record = material as unknown as Record<string, unknown>;
              Object.values(record).forEach((value) => {
                if (value instanceof THREE.Texture) value.dispose();
              });
              material.dispose();
            });
          }
        });
        envRT?.dispose();
        pmrem?.dispose();
        renderer?.dispose();
        renderer?.forceContextLoss();
      },
    };
  } catch (error) {
    cleanups.forEach((fn) => fn());
    cleanups.length = 0;
    envRT?.dispose();
    pmrem?.dispose();
    renderer?.dispose();
    renderer?.forceContextLoss();
    if (isAbortError(error)) throw error;
    throw error;
  }
}
