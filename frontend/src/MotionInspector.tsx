import { useEffect, useMemo, useRef, useState } from 'react';

type Point = { position: number[] | null; confidence: number | null; missing_reason: string | null };
type Person = { detection_id: string; track_id: string | null; landmarks: Record<string, Point[]> };
type Motion = {
  schema: string; kind: string; signed_language: string; is_bsl_translation: false; linguistic_status: string;
  source_format: string; timebase: { num: number; den: number }; fps: { num: number; den: number } | null;
  coordinates: { dimensions: number; space: string; units: string; axes: string[]; origin: string; handedness: string };
  tracking: string; channels: Record<string, { names: string[]; edges: number[][] }>;
  frames: { ticks: number; people: Person[] }[]; provenance: { source_id: string; notice?: string };
};
type Payload = { document: Motion; quality: { missing: number; low_confidence: number; warnings: string[] } };
const colours: Record<string, string> = { body: '#334155', left_hand: '#007f87', right_hand: '#b81e73', face: '#a15c00' };
const names: Record<string, string> = { body: 'Body', left_hand: 'Anatomical left hand', right_hand: 'Anatomical right hand', face: 'Face' };
const milliseconds = (motion: Motion, ticks: number) => ticks * motion.timebase.num * 1000 / motion.timebase.den;

function validPayload(data: Payload) {
  const d = data?.document;
  return d?.schema === 'bsl-motion/1' && d.is_bsl_translation === false && d.linguistic_status === 'not_validated'
    && ['synthetic_test', 'landmarks'].includes(d.kind) && ['bfi', 'und'].includes(d.signed_language)
    && (d.signed_language !== 'und' || d.kind === 'synthetic_test')
    && Array.isArray(d.frames) && d.frames.length > 0 && d.frames.length <= 10000
    && d.timebase?.num > 0 && d.timebase?.den > 0 && !!d.coordinates && !!d.channels
    && Array.isArray(data.quality?.warnings);
}

export default function MotionInspector() {
  const [payload, setPayload] = useState<Payload | null>(null);
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [mirror, setMirror] = useState(false);
  const [plane, setPlane] = useState('xy');
  const [personIndex, setPersonIndex] = useState(0);
  const [visible, setVisible] = useState<Record<string, boolean>>({ body: true, left_hand: true, right_hand: true, face: true });
  const [handChecked, setHandChecked] = useState(false);
  const [message, setMessage] = useState('Loading original synthetic fixture…');
  const [assets, setAssets] = useState<{ id: number; source_id: string }[]>([]);
  const position = useRef(0);
  position.current = frame;

  async function load(url: string) {
    setPlaying(false); setPayload(null); setMessage('Loading motion…');
    try {
      const response = await fetch(url, { cache: 'no-store', signal: AbortSignal.timeout(10000) });
      if (!response.ok) throw new Error('Motion is unavailable or permission is blocked.');
      const data = await response.json();
      if (!validPayload(data)) throw new Error('Invalid or unsupported landmark response.');
      setPayload(data); setFrame(0); setPersonIndex(0); setMirror(false); setPlane('xy'); setHandChecked(false); setMessage('');
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Motion request failed.'); }
  }
  useEffect(() => { void load('/api/motion/synthetic/'); }, []);

  useEffect(() => {
    if (!playing || !payload) return;
    const motion = payload.document;
    const start = performance.now();
    const first = milliseconds(motion, motion.frames[0].ticks);
    const initial = milliseconds(motion, motion.frames[position.current].ticks) - first;
    const last = milliseconds(motion, motion.frames.at(-1)!.ticks) - first;
    const tail = motion.frames.length > 1 ? milliseconds(motion, motion.frames.at(-1)!.ticks - motion.frames.at(-2)!.ticks) : 1;
    const duration = last + (motion.fps ? 1000 * motion.fps.den / motion.fps.num : tail);
    let animation = 0;
    const tick = (now: number) => {
      const target = (initial + (now - start) * speed) % duration + first;
      let index = 0;
      while (index + 1 < motion.frames.length && milliseconds(motion, motion.frames[index + 1].ticks) <= target) index++;
      setFrame(index); animation = requestAnimationFrame(tick);
    };
    animation = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animation);
  }, [playing, speed, payload]);

  async function catalogue() {
    try {
      const response = await fetch('/api/motion/assets/', { cache: 'no-store', signal: AbortSignal.timeout(10000) });
      if (!response.ok) throw new Error('An authenticated session and cleared motion rights are required.');
      const result = await response.json(); setAssets(result.assets);
      setMessage(result.assets.length ? '' : 'No authorised decoded motion assets are available.');
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Catalogue unavailable.'); }
  }

  const motion = payload?.document;
  const person = motion?.frames[frame]?.people[personIndex];
  const axes = plane === 'xz' ? [0, 2] : plane === 'yz' ? [1, 2] : [0, 1];
  // One viewport for the entire sequence; per-frame fitting would distort motion.
  // This display projection never changes the retained source coordinates.
  const bounds = useMemo(() => {
    const selected = plane === 'xz' ? [0, 2] : plane === 'yz' ? [1, 2] : [0, 1];
    return selected.map(axis => {
      let min = 0; let max = 1;
      for (const sample of motion?.frames ?? []) for (const detection of sample.people)
        for (const points of Object.values(detection.landmarks)) for (const point of points) {
          const value = point.position?.[axis];
          if (value !== undefined) { min = Math.min(min, value); max = Math.max(max, value); }
        }
      return { min, range: max - min || 1 };
    });
  }, [motion, plane]);
  const project = (p: number[]) => [0, 1].map(i => {
    const fraction = ((p[axes[i]] ?? 0) - bounds[i].min) / bounds[i].range;
    return 40 + (i === 0 && mirror ? 1 - fraction : fraction) * (i === 0 ? 720 : 440);
  });
  const present = (p: Point) => p.position !== null && (p.confidence === null || p.confidence >= 0.2);
  const seek = (next: number) => { setPlaying(false); setFrame(next); };

  return <main className="mx-auto max-w-6xl px-6 py-10">
    <nav className="flex gap-5 text-teal-800"><a href="/">Service health</a><a href="/datasets">Dataset management</a><a href="/studio">Technical Avatar Studio</a></nav>
    <h1 className="mt-7 text-3xl font-semibold">Motion inspector</h1>
    <p className="mt-3 text-slate-600">Inspect source landmarks and timing. This tool does not translate BSL or approve linguistic accuracy.</p>
    <div className="mt-5 flex flex-wrap gap-3"><button className="rounded border px-4 py-2" onClick={() => void load('/api/motion/synthetic/')}>Load synthetic fixture</button><button className="rounded border px-4 py-2" onClick={() => void catalogue()}>Load authorised catalogue</button>
      {assets.length > 0 && <select aria-label="Authorised motion asset" onChange={e => e.target.value && void load(`/api/motion/assets/${e.target.value}/`)}><option value="">Choose cleared asset</option>{assets.map(asset => <option key={asset.id} value={asset.id}>{asset.source_id}</option>)}</select>}</div>
    {message && <p role="status" className="mt-5 text-amber-900">{message}</p>}
    {motion && payload && <>
      <aside className="mt-6 rounded-lg border border-amber-300 bg-amber-50 p-4 font-semibold">{motion.kind === 'synthetic_test' ? 'SYNTHETIC TECHNICAL TEST — NOT BSL' : 'Source BSL motion — linguistic accuracy not validated'}</aside>
      <p className="mt-4 text-sm">Source: {motion.provenance.source_id} · {motion.source_format} · {motion.coordinates.dimensions}D {motion.coordinates.space}, {motion.coordinates.units} · Tracking: {motion.tracking}</p>
      <ul className="mt-3 list-disc pl-5 text-sm text-amber-900">{payload.quality.warnings.map(warning => <li key={warning}>{warning}</li>)}</ul>
      <p className="mt-3 text-sm">Sequence missing points: {payload.quality.missing}; low-confidence points: {payload.quality.low_confidence}. Display threshold: 0.2. Coordinates are not interpolated.</p>
      <div className="mt-5 flex flex-wrap items-center gap-5">{Object.keys(motion.channels).map(channel => <label key={channel} style={{ color: colours[channel] }}><input type="checkbox" checked={visible[channel]} onChange={e => setVisible({ ...visible, [channel]: e.target.checked })} /> {names[channel]}</label>)}
        <label><input type="checkbox" checked={mirror} onChange={e => setMirror(e.target.checked)} /> Mirror display only</label>
        {motion.coordinates.dimensions === 3 && <select aria-label="Projection plane" value={plane} onChange={e => setPlane(e.target.value)}><option value="xy">XY projection</option><option value="xz">XZ projection</option><option value="yz">YZ projection</option></select>}
        <select aria-label="Frame detection" value={personIndex} onChange={e => setPersonIndex(Number(e.target.value))}>{motion.frames[frame].people.map((p, i) => <option key={p.detection_id} value={i}>{p.detection_id} ({p.track_id ?? 'frame-local, identity unknown'})</option>)}</select>
      </div>
      <svg className="mt-5 w-full rounded-xl border bg-white" viewBox="0 0 800 520" role="img" aria-label="Body hand and face landmark inspection">
        <text x="15" y="23" fontSize="14">{motion.kind === 'synthetic_test' ? 'NOT BSL — GEOMETRIC TEST' : 'Landmarks only — not validated translation'}</text>
        {person && Object.entries(person.landmarks).filter(([channel]) => visible[channel]).map(([channel, points]) => <g key={channel} data-channel={channel} stroke={colours[channel]} fill={colours[channel]}>
          {motion.channels[channel].edges.map(([a, b]) => present(points[a]) && present(points[b]) ? <line key={`${a}-${b}`} x1={project(points[a].position!)[0]} y1={project(points[a].position!)[1]} x2={project(points[b].position!)[0]} y2={project(points[b].position!)[1]} strokeWidth="1.5" /> : null)}
          {points.map((point, i) => present(point) ? <circle key={i} cx={project(point.position!)[0]} cy={project(point.position!)[1]} r={channel === 'face' ? 2 : 3}><title>{motion.channels[channel].names[i]}: {point.position!.join(', ')}</title></circle> : null)}
        </g>)}
      </svg>
      <div className="mt-5 flex flex-wrap items-center gap-4"><button className="rounded bg-teal-800 px-5 py-2 text-white" onClick={() => setPlaying(!playing)}>{playing ? 'Pause' : 'Play'}</button>
        <button className="rounded border px-4 py-2" disabled={frame === 0} onClick={() => seek(frame - 1)}>Previous frame</button><button className="rounded border px-4 py-2" disabled={frame === motion.frames.length - 1} onClick={() => seek(frame + 1)}>Next frame</button>
        <label>Speed <select aria-label="Playback speed" value={speed} onChange={e => setSpeed(Number(e.target.value))}>{[0.25, 0.5, 1, 2].map(n => <option value={n} key={n}>{n}×</option>)}</select></label>
        <output aria-label="Current frame">Frame {frame + 1} / {motion.frames.length}</output><output>{milliseconds(motion, motion.frames[frame].ticks).toFixed(2)} ms (source ticks {motion.frames[frame].ticks})</output>
      </div>
      <label className="mt-5 block">Timeline<input className="mt-2 w-full" aria-label="Motion timeline" type="range" min="0" max={motion.frames.length - 1} value={frame} onChange={e => seek(Number(e.target.value))} /></label>
      <label className="mt-4 block text-sm"><input type="checkbox" checked={handChecked} onChange={e => setHandChecked(e.target.checked)} /> I inspected the source left/right labels (session note only; no linguistic or licence approval)</label>
      <p className="mt-2 text-sm">Handedness inspection: {handChecked ? 'noted in this browser session' : 'pending human review'}. Mirroring never swaps anatomical channel labels.</p>
      <details className="mt-5 rounded border bg-white p-4"><summary>Original frame coordinates and confidence</summary><pre className="mt-3 max-h-64 overflow-auto text-xs">{JSON.stringify(person ?? { note: 'No detection in this frame' }, null, 2)}</pre></details>
    </>}
  </main>;
}
