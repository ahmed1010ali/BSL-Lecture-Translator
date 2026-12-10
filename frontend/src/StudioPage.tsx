import { useCallback, useEffect, useRef, useState } from 'react';
import AvatarCanvas, { type ViewSettings } from './AvatarCanvas';
import AvatarWorkbench from './AvatarWorkbench';
import SigningTrackPanel from './SigningTrackPanel';
import { animationTime, formatTime, type Segment } from './studioTiming';

type Avatar = { id: number; name: string; licence: string; source_url: string; glb_url: string; preview_url: string; exercises: {key: string; url: string}[]; manifest: unknown };
type Summary = { id: string; title: string; duration_ms: number | null; origin: string; status: string };
type Render = { id: string; lecture_id: string; status: string; checkpoint: number; attempts: number;
  config: unknown; metrics: Record<string, unknown>; output_url: string | null; subtitles_url: string | null; error_code: string };
type Snapshot = { avatars: Avatar[]; lectures: Summary[]; renders: Render[]; local_models: { available: boolean; models: string[]; error: string | null } };
type Cue = { id: string; start_ms: number; end_ms: number; speaker: string | null; text: string };
type Lecture = Summary & { cues: Cue[]; groups: unknown[]; timeline: Segment[]; conflicts: unknown[]; video_url: string; can_edit: boolean };
type Draft = { id: string; document: Record<string, unknown>; reviewer_notes?: string };
const tabs = ['Avatar Studio', 'Lecture Preview', 'Timeline Editor', 'Render Queue', 'Export Results', 'Translation Playground'] as const;
type Tab = typeof tabs[number];

export default function StudioPage() {
  const [tab, setTab] = useState<Tab>('Avatar Studio');
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [notice, setNotice] = useState('Loading actual studio records…');
  const [authenticated, setAuthenticated] = useState(false);
  const csrf = useRef('');
  const [avatarId, setAvatarId] = useState<number | null>(null);
  const [lectureId, setLectureId] = useState('');
  const [lecture, setLecture] = useState<Lecture | null>(null);
  const [planText, setPlanText] = useState('[]');
  const [settings, setSettings] = useState<ViewSettings>({ background: '#17263a', light: 2, scale: 1, camera: 1.5 });
  const [position, setPosition] = useState(0), [playing, setPlaying] = useState(false);
  const [captions, setCaptions] = useState(true), [avatarVisible, setAvatarVisible] = useState(true);
  const [size, setSize] = useState(0.42), [layout, setLayout] = useState('bottom-right');
  const [avatarScale, setAvatarScale] = useState(1), [captionSafe, setCaptionSafe] = useState(true), [regions, setRegions] = useState('[]');
  const [resolution, setResolution] = useState(1080), [fps, setFps] = useState(24), [burn, setBurn] = useState(false);
  const [videoQuality, setVideoQuality] = useState('review');
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [source, setSource] = useState('The project baseline has changed after the risk review.');
  const [context, setContext] = useState('Project Controls lecture'), [model, setModel] = useState('');
  const [startMs, setStartMs] = useState(0), [endMs, setEndMs] = useState(10000);
  const video = useRef<HTMLVideoElement>(null);
  const avatar = snapshot?.avatars.find(item => item.id === avatarId) ?? snapshot?.avatars[0];

  const studioFrame = (avatar?.manifest as {profile_version?:string} | undefined)?.profile_version === 'phase31';
  const contentAspect = studioFrame ? 16/9*.54 : 16/9;
  const windowHeight = size/contentAspect*16/9;
  const maxSize = Math.min(layout === 'side-by-side' ? .48 : .6, (1-(captionSafe ? .18 : 0)-.04)*contentAspect/(16/9));
  useEffect(()=>setSize(value=>Math.min(value,maxSize)),[maxSize]);
  const sideTop = Math.max(0,(1-(captionSafe ? .18 : 0)-windowHeight)/2)*100;
  const refresh = useCallback(async () => {
    try {
      const response = await fetch('/api/studio/overview/', { cache: 'no-store', signal: AbortSignal.timeout(8000) });
      if (!response.ok) throw new Error();
      const data: Snapshot = await response.json();
      setSnapshot(data); setNotice('Showing actual application records. Technical motion only.');
    } catch { setNotice('Studio API unavailable. Displayed records may be stale.'); }
  }, []);
  useEffect(() => {
    void refresh(); const id = setInterval(() => void refresh(), 10000);
    void fetch('/api/studio/session/').then(r => r.json()).then(data => {
      csrf.current = data.csrf_token; setAuthenticated(data.authenticated);
    }).catch(() => setNotice('Session status unavailable.'));
    return () => clearInterval(id);
  }, [refresh]);
  useEffect(() => {
    const controller = new AbortController(); setLecture(null); setPosition(0); setPlaying(false);
    if (lectureId) void fetch(`/api/studio/lectures/${lectureId}/`, { signal: controller.signal })
      .then(r => { if (!r.ok) throw new Error(); return r.json(); })
      .then((data: Lecture) => { setLecture(data); setPlanText(JSON.stringify(data.timeline, null, 2)); })
      .catch(() => { if (!controller.signal.aborted) setNotice('Lecture could not be loaded.'); });
    return () => controller.abort();
  }, [lectureId]);
  async function mutate(url: string, body: unknown, method = 'POST') {
    const response = await fetch(url, { method, headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf.current }, body: JSON.stringify(body) });
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.error === 'string' ? data.error : data.error?.message ?? `Request failed (${response.status})`);
    return data;
  }
  async function action(work: () => Promise<void>) {
    try { await work(); } catch (error) { setNotice(error instanceof Error ? error.message : 'Request failed.'); }
  }
  const activeCaptions = lecture?.cues.filter(c => c.start_ms <= position * 1000 && position * 1000 < c.end_ms) ?? [];
  const startRender = () => action(async () => {
    if (!lecture || !avatar) return;
    await mutate('/api/studio/renders/', { lecture_id: lecture.id, avatar_id: avatar.id,
      config: { resolution, fps, layout, avatar_size: size, burn_captions: burn, avatar_scale: avatarScale, caption_safe: captionSafe, protected_regions: JSON.parse(regions), video_quality: videoQuality } });
    setTab('Render Queue'); await refresh();
  });
  return <main className="studio-shell">
    <header className="studio-header"><div><a href="/">← Service dashboard</a> · <a href="/capture">Local Motion Capture Studio</a><h1>Technical Avatar Studio</h1>
      <p>TEST MOTION – NOT BSL · Research prototype · No validated translations</p></div><a href="/motion">Landmark inspector</a></header>
    <p className="studio-notice" role="status">{notice}</p>
    <nav className="studio-tabs" aria-label="Studio sections">{tabs.map(name => <button key={name} aria-current={tab === name ? 'page' : undefined} onClick={() => setTab(name)}>{name}</button>)}</nav>
    <div className="studio-toolbar">
      <label>Registered avatar<select value={avatar?.id ?? ''} onChange={e => setAvatarId(Number(e.target.value))}>
        {!snapshot?.avatars.length && <option value="">No verified avatar registered</option>}
        {snapshot?.avatars.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
      <label>Lecture<select value={lectureId} onChange={e => setLectureId(e.target.value)}><option value="">Select an actual lecture</option>
        {snapshot?.lectures.map(l => <option key={l.id} value={l.id}>{l.title} ({l.status})</option>)}</select></label>
      <button onClick={() => void refresh()}>Refresh records</button>
    </div>
    {tab === 'Avatar Studio' && <section><h2>Licensed generic avatar</h2>{avatar ? <>
      <p>{avatar.licence} ? <a href={avatar.source_url} target="_blank" rel="noreferrer">Creator source</a></p>
      <AvatarWorkbench avatar={avatar} settings={settings} setSettings={setSettings} />
    </> : <p>The offline avatar render must finish and be registered before preview is available.</p>}</section>}
    {(tab === 'Lecture Preview' || tab === 'Timeline Editor') && <section><h2>{tab}</h2>
      {lecture && avatar ? <>
        <div className={`lecture-stage layout-${layout}`}>
          <video ref={video} src={lecture.video_url} preload="metadata" onTimeUpdate={e => setPosition(e.currentTarget.currentTime)}
            onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onEnded={() => setPlaying(false)} />
          <div className="lecture-avatar" style={{ width: `${size * 100}%`, display: avatarVisible ? undefined : 'none',
            left: layout === 'side-by-side' ? `${50+(50-size*100)/2}%` : layout === 'bottom-left' ? `${20/(resolution*16/9)*100}%` : undefined,
            right: layout === 'bottom-right' ? `${20/(resolution*16/9)*100}%` : 'auto',
            aspectRatio: String(contentAspect), transform: `scale(${avatarScale})`, bottom: layout === 'side-by-side' ? 'auto' : `${(30/resolution+(captionSafe ? .18 : 0))*100}%`,
            top: layout === 'side-by-side' ? `${sideTop}%` : undefined }}>
            <AvatarCanvas url={avatar.glb_url} settings={settings} visible={avatarVisible}
              heightMetres={(avatar.manifest as {rig_source?: {height_metres:number}}).rig_source?.height_metres}
              clock={() => animationTime(video.current?.currentTime ?? position, lecture.timeline)} />
          </div><span className="technical-label">TEST MOTION – NOT BSL</span>
          {captions && activeCaptions.length > 0 && <p className="lecture-caption">{activeCaptions.map(c => `${c.speaker ? `${c.speaker}: ` : ''}${c.text}`).join('\n')}</p>}
        </div>
        <div className="studio-toolbar"><button onClick={() => { const v = video.current; if (v) { if (v.paused) void v.play().catch(() => setNotice('Playback could not start.')); else v.pause(); } }}>{playing ? 'Pause' : 'Play / resume'}</button>
          <button onClick={() => { if (video.current) { video.current.currentTime = 0; setPosition(0); void video.current.play().catch(() => setNotice('Playback could not start.')); } }}>Replay lecture</button>
          <label><input type="checkbox" checked={captions} onChange={e => setCaptions(e.target.checked)} />Captions</label>
          <label><input type="checkbox" checked={avatarVisible} onChange={e => setAvatarVisible(e.target.checked)} />Avatar</label>
          <output aria-label="Playback position">{formatTime(position * 1000)} / {formatTime(lecture.duration_ms ?? 0)}</output></div>
        <label className="seek-label">Seek lecture<input aria-label="Seek lecture" type="range" min="0" max={(lecture.duration_ms ?? 0) / 1000} step="0.01" value={position} onChange={e => {
          const time = Number(e.target.value); if (video.current) video.current.currentTime = time; setPosition(time);
        }} /></label>
        <div className="studio-toolbar"><Range name="Avatar width" value={size} min={0.2} max={maxSize} step={0.01} onChange={setSize} />
          <label>Layout<select value={layout} onChange={e => setLayout(e.target.value)}><option value="bottom-right">Bottom right</option><option value="bottom-left">Bottom left</option><option value="side-by-side">Side by side</option></select></label>
          <Range name="Export avatar scale" value={avatarScale} min={0.75} max={1} step={0.01} onChange={setAvatarScale} />
          <label><input type="checkbox" checked={captionSafe} onChange={e=>setCaptionSafe(e.target.checked)} />Reserve caption-safe band</label>
          <label>Protected slide regions (normalised x,y,width,height JSON)<input aria-label="Protected slide regions" value={regions} onChange={e=>setRegions(e.target.value)} /></label>
          <label>Output<select value={resolution} onChange={e => setResolution(Number(e.target.value))}><option value="720">720p</option><option value="1080">1080p</option></select></label>
          <label>Export quality<select value={videoQuality} onChange={e=>setVideoQuality(e.target.value)}><option value="review">Visual review</option><option value="draft">Fast draft</option></select></label>
          <label>FPS<input type="number" min="6" max="30" value={fps} onChange={e => setFps(Number(e.target.value))} /></label>
          <label><input type="checkbox" checked={burn} onChange={e => setBurn(e.target.checked)} />Burn captions into export</label>
          <button disabled={!lecture.can_edit || lecture.conflicts.length > 0} onClick={() => void startRender()}>Queue technical MP4</button></div>
        {tab === 'Timeline Editor' && <><p>Original cue timestamps and speaker context are retained. Synthetic clips are 10 seconds at rate 1. Conflicts must be resolved explicitly.</p>
          <p role="status">{lecture.conflicts.length} saved timeline conflicts</p>
          <textarea aria-label="Animation timeline JSON" rows={14} value={planText} onChange={e => setPlanText(e.target.value)} readOnly={!lecture.can_edit} />
          <button disabled={!lecture.can_edit} onClick={() => void action(async () => {
            const data = await mutate(`/api/studio/lectures/${lecture.id}/`, { timeline: JSON.parse(planText) }, 'PATCH');
            setLecture(data); setNotice(`Timeline saved with ${data.conflicts.length} conflicts.`);
          })}>Save timeline and validate</button>
          <details><summary>Original cues and grouped context</summary><pre>{JSON.stringify({ cues: lecture.cues, groups: lecture.groups }, null, 2)}</pre></details></>}
      </> : <p>Select a ready lecture and registered avatar to inspect its real timeline.</p>}
      {tab === 'Lecture Preview' && <UploadForm authenticated={authenticated} csrf={csrf.current} onSuccess={id => { setLectureId(id); void refresh(); }} setNotice={setNotice} />}
      {authenticated && lecture && <SigningTrackPanel lectureId={lecture.id} csrf={csrf.current} onExport={() => { setTab('Render Queue'); void refresh(); }} />}
    </section>}
    {(tab === 'Render Queue' || tab === 'Export Results') && <section><h2>{tab}</h2>
      {!snapshot?.renders.length && <p>No render jobs exist.</p>}
      {snapshot?.renders.filter(r => tab !== 'Export Results' || r.status === 'complete').map(r => <article className="studio-card" key={r.id}>
        <p><strong>{snapshot.lectures.find(l => l.id === r.lecture_id)?.title ?? r.lecture_id}</strong> · {r.status}</p>
        <p>Committed segments: {r.checkpoint} · Attempts: {r.attempts}{r.error_code ? ` · ${r.error_code}` : ''}</p>
        {authenticated && <div className="studio-toolbar">{r.status === 'running' || r.status === 'queued' ? <button onClick={() => void action(async () => { await mutate(`/api/studio/renders/${r.id}/control/`, { action: 'cancel' }); await refresh(); })}>Cancel</button>
          : (r.status === 'failed' || r.status === 'cancelled') && <button onClick={() => void action(async () => { await mutate(`/api/studio/renders/${r.id}/control/`, { action: 'resume' }); await refresh(); })}>Retry / resume checkpoint</button>}</div>}
        {r.output_url && <><video controls preload="metadata" src={r.output_url} /><p><a href={r.output_url} download>Download technical MP4</a> · <a href={r.subtitles_url ?? undefined}>Download subtitle sidecar</a></p></>}
        <details><summary>Measured performance and configuration</summary><pre>{JSON.stringify({ config: r.config, metrics: r.metrics }, null, 2)}</pre></details>
      </article>)}</section>}
    {tab === 'Translation Playground' && <section><h2>Research-only provisional text</h2><p><a href="/translation">Open the versioned local Translation Playground</a></p><p>No local models are downloaded automatically. Provisional glosses cannot drive avatar exports. Reference BSL remains unpopulated.</p>
      <p>Ollama: {snapshot ? (snapshot.local_models.available ? `${snapshot.local_models.models.length} installed models` : 'unavailable; no model inference evaluated') : 'not checked'}</p>
      <label>Source sentence<textarea value={source} onChange={e => setSource(e.target.value)} /></label>
      <label>Context<textarea value={context} onChange={e => setContext(e.target.value)} /></label>
      <div className="studio-toolbar"><label>Original start (ms)<input type="number" value={startMs} onChange={e => setStartMs(Number(e.target.value))} /></label><label>Original end (ms)<input type="number" value={endMs} onChange={e => setEndMs(Number(e.target.value))} /></label>
        <label>Provider<select value={model} onChange={e => setModel(e.target.value)}><option value="">Manual research record (no generated gloss)</option>{snapshot?.local_models.models.map(m => <option key={m}>{m}</option>)}</select></label>
        <button disabled={!authenticated} onClick={() => void action(async () => {
          const draft = await mutate('/api/studio/research/', { source_sentence: source, start_ms: startMs, end_ms: endMs, context, model });
          setDrafts(current => [draft, ...current]); setNotice('Research draft saved. Qualified BSL review is required.');
        })}>Create provisional research record</button>
        <button disabled={!authenticated} onClick={() => void action(async () => { const response = await fetch('/api/studio/research/'); if (!response.ok) throw new Error('Could not load private drafts'); setDrafts(await response.json()); })}>Load my drafts</button></div>
      {drafts.map(d => <article className="studio-card" key={d.id}><pre>{JSON.stringify(d.document, null, 2)}</pre><label>Reviewer notes (no approval authority)<textarea defaultValue={d.reviewer_notes ?? ''} onBlur={e => void action(async () => {
        await mutate(`/api/studio/research/${d.id}/`, { reviewer_notes: e.target.value }, 'PATCH'); setNotice('Review notes saved; draft remains unapproved.');
      })} /></label></article>)}
    </section>}
    <section className="studio-card"><h2>Private workspace access</h2>{authenticated ? <><p>Signed in. Only file-specific reviewed lecture grants allow uploads.</p><button onClick={() => void action(async () => { await mutate('/api/studio/logout/', {}); window.location.reload(); })}>Sign out</button></> : <form onSubmit={e => {
      e.preventDefault(); const data = new FormData(e.currentTarget); void action(async () => {
        const result = await mutate('/api/studio/login/', { username: data.get('username'), password: data.get('password') }); csrf.current = result.csrf_token; setAuthenticated(true); await refresh();
      });
    }}><p>Public synthetic benchmarks are visible above. Sign in with an existing Django account to manage private lectures.</p><div className="studio-toolbar"><label>Username<input name="username" autoComplete="username" required /></label><label>Password<input type="password" name="password" autoComplete="current-password" required /></label><button>Sign in</button></div></form>}</section>
  </main>;
}

function Range({ name, value, min, max, step, onChange }: { name: string; value: number; min: number; max: number; step: number; onChange: (v: number) => void }) {
  return <label>{name}<input aria-label={name} type="range" value={value} min={min} max={max} step={step} onChange={e => onChange(Number(e.target.value))} /></label>;
}

function UploadForm({ authenticated, csrf, onSuccess, setNotice }: { authenticated: boolean; csrf: string; onSuccess: (id: string) => void; setNotice: (text: string) => void }) {
  return <details className="studio-card"><summary>Upload an authorised lecture (up to 180 minutes)</summary><p>Written recording, participant and distribution permissions must be registered by an operator before upload. Enter the reviewed file SHA-256. Unknown rights remain blocked.</p>
    <form onSubmit={e => { e.preventDefault(); const data = new FormData(e.currentTarget); const hash = String(data.get('sha256')); data.delete('sha256'); setNotice('Uploading authorised recording…');
      void fetch('/api/studio/lectures/upload/', { method: 'POST', headers: { 'X-CSRFToken': csrf, 'X-Recording-SHA256': hash }, body: data }).then(async r => {
        const result = await r.json(); if (!r.ok) throw new Error(typeof result.error === 'string' ? result.error : result.error?.message ?? 'Upload rejected');
        setNotice('Upload stored; isolated worker is probing duration and transcript bounds.'); onSuccess(result.id);
      }).catch(error => setNotice(error.message));
    }}><label>Lecture title<input name="title" maxLength={240} required /></label><label>Reviewed SHA-256<input name="sha256" pattern="[a-f0-9]{64}" required /></label>
      <label>MP4 recording<input name="video" type="file" accept="video/mp4,.mp4" required /></label><label>Timestamped transcript<input name="transcript" type="file" accept=".vtt,.srt" required /></label><button disabled={!authenticated}>Upload for validation</button></form>
  </details>;
}
