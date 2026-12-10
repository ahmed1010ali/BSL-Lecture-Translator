import * as THREE from 'three';
import { expect, it } from 'vitest';
import { initialiseCalibration } from './AvatarCanvas';

it('samples actual animated neutral before manual controls capture bone rotations', () => {
  const model = new THREE.Group(), finger = new THREE.Bone();
  finger.name = 'finger'; model.add(finger);
  const neutral = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1,0,0),0.6);
  const track = new THREE.QuaternionKeyframeTrack('finger.quaternion',[0,1],[...neutral.toArray(),...neutral.toArray()]);
  const clip = new THREE.AnimationClip('calibrated-neutral',1,[track]);
  expect(finger.quaternion.x).toBe(0);
  const calibration = initialiseCalibration(model,[clip]);
  expect(finger.quaternion.x).toBeCloseTo(neutral.x);
  expect(finger.quaternion.w).toBeCloseTo(neutral.w);
  expect(calibration.duration).toBe(1);
  calibration.mixer.stopAllAction();
});
