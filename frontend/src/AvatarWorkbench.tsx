import { useEffect, useRef, useState } from 'react';
import AvatarCanvas, { type RigControls, type RigInspection, type ViewSettings } from './AvatarCanvas';

type Manifest = { gltf_control_axes?: Record<string, number[]>; height_metres?: number; rig_source?: { height_metres: number; bone_mapping: Record<string, string>; control_axes: Record<string, number[]>; facial_controls: string[] };
  rig_validation?: {valid: boolean; errors: unknown[]; mapped_required_count: number; required_joint_count: number};
  motion_quality?: unknown; rig?: {fps?:number} };
type Avatar = { id: number; glb_url: string; preview_url: string; motion_url?: string; manifest: unknown;
  exercises: {key: string; url: string; preview_url?: string; duration_seconds?: number; fps?: number; document_url?: string}[] };

export default function AvatarWorkbench({ avatar, settings, setSettings }: { avatar: Avatar; settings: ViewSettings; setSettings: (v: ViewSettings) => void }) {
  const manifest = avatar.manifest as Manifest;
  const rig = manifest.rig_source;
  const [exercise, setExercise] = useState('primary');
  const [playing, setPlaying] = useState(false), [rate, setRate] = useState(1), [seconds, setSeconds] = useState(0), [duration, setDuration] = useState(10);
  const [controls, setControls] = useState<RigControls>({ waistUp: true, skeleton: false, yaw: 0 });
  const [inspection, setInspection] = useState<RigInspection | null>(null), [boneName, setBoneName] = useState('');
  const [finger, setFinger] = useState('left_index_1'), [angle, setAngle] = useState(0);
  const [comparison, setComparison] = useState(false);
  const state = useRef({ offset: 0, epoch: performance.now(), playing: false, rate: 1, duration: 10 });
  const stage = useRef<HTMLDivElement>(null);
  const selected = avatar.exercises?.find(item => item.key === exercise);
  const documentURL = selected?.document_url ?? (exercise === 'primary' ? avatar.motion_url : undefined);
  const frameRate = selected?.fps ?? manifest.rig?.fps ?? 24;
  const offline = selected ? selected.preview_url : avatar.preview_url;
  const [fixture, setFixture] = useState<{frames: {seconds:number; source: {left_wrist:number[]; right_wrist:number[]; finger_flexion:Record<string,number>; face:Record<string,number>}}[]} | null>(null);
  const [fixtureStatus, setFixtureStatus] = useState('Select a sequence with measured fixture data.');
  useEffect(() => {
    const controller = new AbortController(); setFixture(null);
    if (documentURL) {
      setFixtureStatus('Loading actual source targets?');
      void fetch(documentURL, {signal:controller.signal}).then(r=>{if(!r.ok)throw new Error();return r.json();})
        .then(data=>{setFixture(data);setFixtureStatus('Actual synthetic targets sampled before retargeting.');})
        .catch(()=>{if(!controller.signal.aborted)setFixtureStatus('Measured fixture is unavailable.');});
    }
    return ()=>controller.abort();
  }, [documentURL]);
  const sourceFrame = fixture?.frames[Math.min(fixture.frames.length-1,Math.round(seconds*frameRate))];
  const clock = () => (state.current.offset + (state.current.playing ? (performance.now()-state.current.epoch)/1000*state.current.rate : 0)) % state.current.duration;
  function seek(value: number) { state.current.offset = Math.max(0, Math.min(duration-0.001, value)); state.current.epoch = performance.now(); setSeconds(state.current.offset); }
  function pause() { state.current.offset = clock(); state.current.playing = false; setPlaying(false); }
  useEffect(() => { state.current = { offset: 0, epoch: performance.now(), playing: false, rate: 1, duration: 10 }; setPlaying(false); setSeconds(0); setInspection(null); setControls({waistUp: true}); }, [avatar.id, exercise]);
  useEffect(() => { const id = setInterval(() => setSeconds(clock()), 100); return () => clearInterval(id); }, []);
  const currentBone = inspection?.bones.find(b => b.name === boneName) ?? inspection?.bones[0];
  const fingerNames = Object.keys(rig?.bone_mapping ?? {}).filter(name => /_(thumb|index|middle|ring|pinky)_[123]$/.test(name));
  return <div className="avatar-workbench">
    <div className="studio-toolbar"><label>Calibration sequence<select value={exercise} onChange={e => setExercise(e.target.value)}><option value="primary">Primary exercise (upper body)</option>{avatar.exercises?.map(item => <option key={item.key} value={item.key}>{item.key}</option>)}</select></label>
      <label><input type="checkbox" checked={controls.waistUp !== false} onChange={e => setControls({...controls, waistUp:e.target.checked})} />Waist-up framing</label>
      <label><input type="checkbox" checked={controls.skeleton ?? false} onChange={e => setControls({...controls, skeleton:e.target.checked})} />Actual skeleton overlay</label>
      <button onClick={() => void stage.current?.requestFullscreen().catch(() => undefined)} disabled={!document.fullscreenEnabled}>Full-screen preview</button>
    </div>
    <div className="studio-stage" ref={stage} style={{background:settings.background}}>
      <AvatarCanvas url={selected?.url ?? avatar.glb_url} settings={settings} clock={clock} controls={controls}
        heightMetres={rig?.height_metres} onReady={length => {state.current.duration=length; setDuration(length);}}
        onInspect={setInspection} />
      <span className="technical-label">TECHNICAL MOTION TEST — NOT BSL</span>
    </div>
    <div className="studio-toolbar"><button onClick={() => {
      if (playing) pause(); else {state.current.epoch=performance.now(); state.current.playing=true; setPlaying(true);}
    }}>{playing ? 'Pause' : 'Play'}</button><button onClick={() => { pause(); seek(0); setControls({...controls,boneOverrides:{},faceOverrides:{}}); setAngle(0); }}>Return to neutral / replay start</button>
      <button onClick={() => { pause(); seek(seconds-1/frameRate); }}>Previous frame</button><button onClick={() => { pause(); seek(seconds+1/frameRate); }}>Next frame</button>
      <label>Preview speed<select value={rate} onChange={e => {state.current.offset=clock(); state.current.epoch=performance.now(); state.current.rate=Number(e.target.value);setRate(Number(e.target.value));}}><option value="0.25">0.25×</option><option value="0.5">0.5×</option><option value="1">1×</option></select></label>
      <output>{seconds.toFixed(3)} / {duration.toFixed(3)} seconds</output>
    </div>
    <label>Actual animation timeline<input aria-label="Calibration timeline" type="range" min="0" max={duration-0.001} step={1/frameRate} value={seconds} onChange={e => {pause();seek(Number(e.target.value));}} /></label>
    <div className="studio-toolbar"><label>Background<input type="color" value={settings.background} onChange={e => setSettings({...settings,background:e.target.value})} /></label>
      <Slider name="Lighting" value={settings.light} min={0.5} max={4} step={0.1} update={light=>setSettings({...settings,light})} />
      <Slider name="Avatar scale" value={settings.scale} min={0.7} max={1.2} step={0.02} update={scale=>setSettings({...settings,scale})} />
      <Slider name="Camera framing" value={settings.camera} min={1.2} max={2.8} step={0.05} update={camera=>setSettings({...settings,camera})} />
      <Slider name="Camera yaw" value={controls.yaw ?? 0} min={-45} max={45} step={1} update={yaw=>setControls({...controls,yaw})} />
      <button onClick={()=>{setSettings({background:'#303845',light:2,scale:1,camera:1.5});setControls({...controls,waistUp:true,yaw:0});}}>Front studio preset</button>
    </div>
    <div className="studio-card"><h3>Measured rig validation</h3>{manifest.rig_validation ? <><p>{manifest.rig_validation.valid ? 'Rig passed required structural checks' : 'Rig validation failed'} · {manifest.rig_validation.mapped_required_count}/{manifest.rig_validation.required_joint_count} required joints mapped</p><pre>{JSON.stringify(manifest.rig_validation,null,2)}</pre></> : <p>This legacy asset has no Phase 3.1 anatomical rig validation report.</p>}
      <details><summary>Source bone mapping and calibrated axes</summary><pre>{JSON.stringify(rig ?? {},null,2)}</pre></details>
      <p>Rotations are local XYZW quaternions. Positions are current preview world coordinates, in metres at scale 1.</p><label>Actual bone rotation inspector<select value={currentBone?.name ?? ''} onChange={e=>setBoneName(e.target.value)}><option value="">Select a loaded bone</option>{inspection?.bones.map(b=><option key={b.name}>{b.name}</option>)}</select></label><pre>{JSON.stringify(currentBone ?? {status:'Awaiting the actual loaded rig'},null,2)}</pre>
    </div>
    <div className="studio-card"><h3>Independent finger joint control</h3><p>Controls apply the selected joint's local flexion from calibrated neutral within configured limits. Reset overrides to return to the sampled animation.</p>
      <label>Finger joint<select disabled={!inspection || !rig} value={finger} onChange={e=>{const name=e.target.value;setFinger(name);setAngle((controls.boneOverrides?.[rig?.bone_mapping[name] ?? '']?.angle ?? 0)*180/Math.PI);}}>{fingerNames.map(name=><option key={name}>{name}</option>)}</select></label>
      <label>Flexion angle (degrees)<input aria-label="Finger flexion" type="range" min="0" max="70" value={angle} disabled={!inspection || !rig} onChange={e=>{
        const value=Number(e.target.value);setAngle(value);if(rig)setControls({...controls,boneOverrides:{...controls.boneOverrides,[rig.bone_mapping[finger]]:{axis:manifest.gltf_control_axes?.[finger] ?? rig.control_axes[finger],angle:value*Math.PI/180}}});
      }} /></label>
      <h3>Actual facial shape controls</h3>{rig?.facial_controls.map(name=><label key={name}>{name}<input aria-label={name} type="range" min="0" max="1" step="0.02" disabled={!inspection} value={controls.faceOverrides?.[name] ?? inspection?.faces.find(face=>face.name===name)?.value ?? 0} onChange={e=>setControls({...controls,faceOverrides:{...controls.faceOverrides,[name]:Number(e.target.value)}})} /></label>)}
      <button onClick={()=>{setControls({...controls,boneOverrides:{},faceOverrides:{}});setAngle(0);}}>Reset manual overrides</button>
      <details><summary>Current face values and motion warnings</summary><pre>{JSON.stringify({actual_faces:inspection?.faces ?? [],camera_warnings:inspection?.warnings ?? [],measured_motion_quality:manifest.motion_quality ?? null},null,2)}</pre></details>
    </div>
    <button onClick={()=>setComparison(!comparison)}>{comparison ? 'Hide' : 'Show'} source / skeleton / avatar / render comparison</button>
    {comparison && <div className="quality-comparison">
      <section><h3>Original synthetic fixture</h3><p>{fixtureStatus}</p><p>Body-height-normalised targets: horizontal X and vertical Z. Depth Y is retained in the source JSON.</p>{sourceFrame && <>
        <svg viewBox="-0.35 -1.05 0.7 0.6" aria-label="Actual source wrist target positions, front projection">
          <path d="M 0 -1.02 V -.48 M -.32 -.6 H .32" fill="none" stroke="#8192a6" strokeWidth=".003" />
          {(['left_wrist','right_wrist'] as const).map((key,i)=><circle key={key} cx={sourceFrame.source[key][0]} cy={-sourceFrame.source[key][2]} r=".013" fill={i ? '#ffc374':'#65dbdf'} />)}
        </svg><pre>{JSON.stringify(sourceFrame,null,2)}</pre></>}</section>
      <section><h3>Actual skeleton</h3><div className="comparison-canvas"><AvatarCanvas url={selected?.url ?? avatar.glb_url} settings={settings} clock={clock} heightMetres={rig?.height_metres} controls={{...controls,skeleton:true,skeletonOnly:true}} /></div></section>
      <section><h3>Retargeted avatar</h3><div className="comparison-canvas"><AvatarCanvas url={selected?.url ?? avatar.glb_url} settings={settings} clock={clock} heightMetres={rig?.height_metres} controls={controls} /></div></section>
      <section><h3>Actual offline output</h3>{offline ? <video controls preload="metadata" src={offline} /> : <p>This independent calibration has a live GLB and measured fixture; no offline video was rendered for this sequence.</p>}<p>Offline file has its own playback controls; use matching calibration time for visual comparison.</p></section>
    </div>}
    <details className="studio-card"><summary>Verified offline avatar video</summary>{offline ? <video controls preload="metadata" src={offline} /> : <p>This independent calibration has a live GLB and measured fixture; no offline video was rendered for this sequence.</p>}</details>
  </div>;
}

function Slider({name,value,min,max,step,update}:{name:string;value:number;min:number;max:number;step:number;update:(value:number)=>void}) {
  return <label>{name}<input aria-label={name} type="range" value={value} min={min} max={max} step={step} onChange={e=>update(Number(e.target.value))} /></label>;
}
