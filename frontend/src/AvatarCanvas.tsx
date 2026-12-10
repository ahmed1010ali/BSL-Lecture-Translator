import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

export type ViewSettings = { background: string; light: number; scale: number; camera: number };
export type RigControls = { skeleton?: boolean; skeletonOnly?: boolean; waistUp?: boolean; yaw?: number;
  boneOverrides?: Record<string, { axis: number[]; angle: number }>; faceOverrides?: Record<string, number> };
export type RigInspection = { seconds: number; duration: number; bones: { name: string; parent: string | null; quaternion: number[]; position: number[] }[];
  faces: { name: string; value: number }[]; warnings: string[] };

export default function AvatarCanvas({ url, settings, clock, visible = true, controls, heightMetres, onInspect, onReady }: {
  url: string; settings: ViewSettings; clock: () => number | null; visible?: boolean;
  controls?: RigControls; heightMetres?: number; onInspect?: (value: RigInspection) => void; onReady?: (duration: number) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const clockRef = useRef(clock);
  clockRef.current = clock;
  const visibleRef = useRef(visible);
  visibleRef.current = visible;
  const controlsRef = useRef(controls); controlsRef.current = controls;
  const inspectionRef = useRef(onInspect); inspectionRef.current = onInspect;
  const readyRef = useRef(onReady); readyRef.current = onReady;
  const [error, setError] = useState('');
  useEffect(() => {
    const element = host.current;
    if (!element) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true }); }
    catch { setError('WebGL is unavailable. Use the verified offline render below.'); return; }
    setError('');
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setClearColor(settings.background, 0);
    renderer.toneMapping = THREE.AgXToneMapping;
    element.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 1000);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x334455, settings.light));
    const lamp = new THREE.DirectionalLight(0xffffff, settings.light * 2);
    lamp.position.set(-2, 4, 3); scene.add(lamp);
    const fill = new THREE.DirectionalLight(0xe4eaff, settings.light * 0.8); fill.position.set(2, 2, 2); scene.add(fill);
    let disposed = false, frame = 0, mixer: THREE.AnimationMixer | null = null;
    let model: THREE.Group | null = null;
    let helper: THREE.SkeletonHelper | null = null, duration = 10, height = heightMetres ?? 1.8, aspect = 16 / 9;
    let lastInspection = 0;
    const bones: THREE.Bone[] = [], neutralRotations = new Map<string, THREE.Quaternion>();
    const priorRotations = new Map<string, THREE.Quaternion>();
    new GLTFLoader().load(url, gltf => {
      if (disposed) { gltf.scene.traverse(disposeObject); return; }
      model = gltf.scene;
      scene.add(model);
      const calibration = initialiseCalibration(model, gltf.animations);
      mixer = calibration.mixer; duration = calibration.duration;
      model.traverse(object => { if (object instanceof THREE.Bone) { bones.push(object); neutralRotations.set(object.name, object.quaternion.clone()); }
        if (object instanceof THREE.SkinnedMesh) object.frustumCulled = false; });
      const box = new THREE.Box3().setFromObject(model), size = box.getSize(new THREE.Vector3());
      const centre = box.getCenter(new THREE.Vector3());
      model.scale.multiplyScalar(settings.scale);
      height = heightMetres ?? size.y;
      camera.position.set(centre.x, box.min.y + height * 0.78, centre.z + height * 3);
      camera.lookAt(centre.x, box.min.y + height * 0.78, centre.z);
      helper = new THREE.SkeletonHelper(model);
      for (const material of Array.isArray(helper.material) ? helper.material : [helper.material]) { material.depthTest = false; material.transparent = true; material.opacity = 0.8; }
      scene.add(helper); readyRef.current?.(duration);
    }, undefined, () => { if (!disposed) setError('The registered avatar could not be loaded.'); });
    function resize() {
      const width = element!.clientWidth || 640, height = element!.clientHeight || 360;
      renderer.setSize(width, height); aspect = width / height;
    }
    const observer = new ResizeObserver(resize); observer.observe(element); resize();
    function animate() {
      if (disposed) return;
      const seconds = clockRef.current();
      if (model) model.visible = visibleRef.current && seconds !== null;
      const currentControls = controlsRef.current ?? {};
      const waist = currentControls.waistUp !== false;
      const vertical = height * (waist ? 1.18 : 2.1) / (16/9) * settings.camera / 1.5;
      const span = vertical * aspect;
      camera.left = -span/2; camera.right = span/2; camera.top = span/aspect/2; camera.bottom = -span/aspect/2;
      const target = new THREE.Vector3(0, height * (waist ? 0.765 : 0.5), 0);
      const yaw = (currentControls.yaw ?? 0) * Math.PI / 180;
      camera.position.set(Math.sin(yaw)*height*3, target.y, Math.cos(yaw)*height*3);
      camera.lookAt(target); camera.updateProjectionMatrix();
      for (const bone of bones) { const old = priorRotations.get(bone.name); if (old) bone.quaternion.copy(old); }
      if (mixer && seconds !== null) mixer.setTime(seconds % duration);
      for (const bone of bones) {
        priorRotations.set(bone.name, bone.quaternion.clone());
        const override = currentControls.boneOverrides?.[bone.name];
        const neutral = neutralRotations.get(bone.name);
        if (override && neutral) bone.quaternion.copy(neutral).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(...override.axis).normalize(), Math.max(0, Math.min(1.25, override.angle)))).normalize();
      }
      const faces: {name: string; value: number}[] = [];
      model?.traverse(object => {
        if (!(object instanceof THREE.Mesh) || !object.morphTargetDictionary || !object.morphTargetInfluences) return;
        for (const [name, index] of Object.entries(object.morphTargetDictionary)) {
          const override = currentControls.faceOverrides?.[name];
          if (override !== undefined) object.morphTargetInfluences[index] = Math.max(0, Math.min(1, override));
          faces.push({ name, value: object.morphTargetInfluences[index] });
        }
      });
      if (model) { model.updateMatrixWorld(true); if (currentControls.skeletonOnly) model.traverse(o => { if (o instanceof THREE.Mesh) o.visible = false; });
        else model.traverse(o => { if (o instanceof THREE.Mesh) o.visible = true; }); }
      if (helper) helper.visible = visibleRef.current && (currentControls.skeleton || currentControls.skeletonOnly) === true;
      const now = performance.now();
      if (inspectionRef.current && now-lastInspection > 100 && model) {
        lastInspection = now;
        const warnings: string[] = [];
        const inspected = bones.map(bone => ({ name: bone.name, parent: bone.parent instanceof THREE.Bone ? bone.parent.name : null,
          quaternion: bone.quaternion.toArray(), position: bone.getWorldPosition(new THREE.Vector3()).toArray() }));
        for (const bone of bones.filter(b => /(?:hand_[lr]|(?:index|middle|pinky|ring|thumb)_03_[lr]|^head$)/.test(b.name))) {
          const projected = bone.getWorldPosition(new THREE.Vector3()).project(camera);
          if (Math.abs(projected.x) > 0.94 || Math.abs(projected.y) > 0.94) warnings.push(`${bone.name}: outside current camera safety margin`);
        }
        inspectionRef.current({ seconds: seconds ?? 0, duration, bones: inspected, faces, warnings });
      }
      renderer.render(scene, camera); frame = requestAnimationFrame(animate);
    }
    animate();
    return () => {
      disposed = true; cancelAnimationFrame(frame); observer.disconnect(); mixer?.stopAllAction();
      helper?.geometry.dispose(); if (helper) for (const material of Array.isArray(helper.material) ? helper.material : [helper.material]) material.dispose(); scene.traverse(disposeObject); renderer.dispose(); renderer.domElement.remove();
    };
  }, [url, settings.background, settings.light, settings.scale, settings.camera, heightMetres]);
  return <div ref={host} className="avatar-canvas" role="img" aria-label="Original synthetic 3D joint exercise, not BSL">
    {error && <p role="status" className="canvas-error">{error}</p>}
  </div>;
}

export function initialiseCalibration(model: THREE.Object3D, clips: THREE.AnimationClip[]) {
  const mixer = new THREE.AnimationMixer(model);
  for (const clip of clips) mixer.clipAction(clip).play();
  mixer.setTime(0);
  model.updateMatrixWorld(true);
  return { mixer, duration: Math.max(0.001, ...clips.map(clip => clip.duration)) };
}

function disposeObject(object: THREE.Object3D) {
  if (!(object instanceof THREE.Mesh)) return;
  object.geometry.dispose();
  const materials = Array.isArray(object.material) ? object.material : [object.material];
  for (const material of materials) {
    for (const value of Object.values(material)) if (value instanceof THREE.Texture) value.dispose();
    material.dispose();
  }
}
