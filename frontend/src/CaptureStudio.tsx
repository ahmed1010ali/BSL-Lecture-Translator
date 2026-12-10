import { useEffect, useRef, useState } from 'react';
import AvatarCanvas from './AvatarCanvas';

type Options = { filter: string; min_cutoff: number; beta: number; confidence_threshold: number; max_gap_ms: number; blend_ms: number };
type Session = {id:string; title:string; status:string; source_url:string; options:Partial<Options>; outputs:Record<string,string>; diagnostics:unknown; error_code:string};
type Entry = {image:(number[]|null)[]|null; world:(number[]|null)[]|null};
type Frame = {time_ms:number; body:Entry|null; left_hand:Entry|null; right_hand:Entry|null; face:Entry|null};
type Capture = {schema:string; origin:string; validated_bsl:boolean; frames:Frame[]};
const initial:Options = {filter:'one_euro',min_cutoff:2.5,beta:.4,confidence_threshold:.5,max_gap_ms:100,blend_ms:180};
const bodyEdges = [[11,12],[11,13],[13,15],[12,14],[14,16],[11,23],[12,24],[23,24]];
const handEdges = [1,5,9,13,17].flatMap(n=>[[0,n],[n,n+1],[n+1,n+2],[n+2,n+3]]);

export function CaptureOverlay({frame}:{frame?:Frame}) {
  return <svg viewBox="0 0 1920 1080" preserveAspectRatio="none" className="capture-overlay" role="img" aria-label="Actual detected landmarks">
    {(['body','left_hand','right_hand','face'] as const).map((channel,c)=>{
      const points=frame?.[channel]?.image; if(!points)return null;
      const colour=['#ffffff','#6cffaa','#ff98dc','#ffd28b'][c];
      const edges=channel==='body'?bodyEdges:channel==='face'?[]:handEdges;
      return <g key={channel} stroke={colour} fill={colour}>
        {edges.map(([a,b],i)=>points[a]&&points[b]?<line key={i} x1={points[a]![0]*1920} y1={points[a]![1]*1080} x2={points[b]![0]*1920} y2={points[b]![1]*1080} strokeWidth="3"/>:null)}
        {points.map((p,i)=>p?<circle key={i} cx={p[0]*1920} cy={p[1]*1080} r={channel==='face'?2:4}/>:null)}
      </g>;
    })}
  </svg>;
}

export default function CaptureStudio(){
  const [sessions,setSessions]=useState<Session[]>([]),[selected,setSelected]=useState('');
  const [notice,setNotice]=useState('Loading private capture sessions…');
  const [csrf,setCsrf]=useState(''),[authenticated,setAuthenticated]=useState(false);
  const [avatars,setAvatars]=useState<{id:number;name:string}[]>([]),[avatar,setAvatar]=useState('');
  const [options,setOptions]=useState<Options>(initial),[raw,setRaw]=useState<Capture|null>(null),[filtered,setFiltered]=useState<Capture|null>(null);
  const [position,setPosition]=useState(0),[rate,setRate]=useState(1),[view,setView]=useState('filtered');
  const [skeleton,setSkeleton]=useState(false),[uploading,setUploading]=useState(false);
  const [username,setUsername]=useState(''),[password,setPassword]=useState('');
  const video=useRef<HTMLVideoElement>(null);
  const session=sessions.find(s=>s.id===selected);
  const current=view==='raw'?raw:filtered;
  let index=0;
  if(current)while(index+1<current.frames.length&&current.frames[index+1].time_ms<=position*1000)index++;
  const frame=current?.frames[index];
  async function request(url:string,init?:RequestInit){
    const response=await fetch(url,{...init,headers:{'X-CSRFToken':csrf,...init?.headers}});
    const data=await response.json();
    if(!response.ok)throw new Error(typeof data.error==='string'?data.error:data.error?.message??`Request failed (${response.status})`);
    return data;
  }
  async function refresh(){
    try{const data=await request('/api/studio/capture/');setSessions(data.sessions);setNotice(data.sessions.length?'Showing private sessions. Review tracking warnings.':'No authorised capture recordings have been uploaded. Human-motion acceptance is pending.');}
    catch(error){setNotice(error instanceof Error?error.message:'Capture API unavailable');}
  }
  useEffect(()=>{
    void fetch('/api/studio/session/').then(r=>r.json()).then(s=>{setCsrf(s.csrf_token);setAuthenticated(s.authenticated);}).catch(()=>setNotice('Session API unavailable'));
    void fetch('/api/studio/overview/').then(r=>r.json()).then(data=>{const items=data.avatars.filter((a:{manifest?:{profile_version?:string}})=>a.manifest?.profile_version==='phase31');setAvatars(items);if(items.length)setAvatar(String(items[0].id));}).catch(()=>{});
    void refresh();const id=setInterval(()=>void refresh(),5000);return()=>clearInterval(id);
  },[]); // Session authentication is rechecked by the server on every private request.
  useEffect(()=>{
    setRaw(null);setFiltered(null);setPosition(0);
    if(!session?.outputs.raw)return;
    const controller=new AbortController();
    Promise.all([session.outputs.raw,session.outputs.filtered].map(url=>fetch(url,{signal:controller.signal}).then(r=>{if(!r.ok)throw new Error('Motion access denied or unavailable');return r.json();})))
      .then(([a,b])=>{if(a.schema!=='local-capture/1'||b.schema!=='local-capture/1'||a.validated_bsl||b.validated_bsl)throw new Error('Invalid non-linguistic capture data');setRaw(a);setFiltered(b);})
      .catch(error=>{if(!controller.signal.aborted)setNotice(error.message);});
    return()=>controller.abort();
  },[session?.id,session?.outputs.raw]);
  useEffect(()=>{if(video.current)video.current.playbackRate=rate;},[rate]);
  useEffect(()=>{const id=setInterval(()=>{if(video.current&&!video.current.paused)setPosition(video.current.currentTime);},33);return()=>clearInterval(id);},[]);
  async function action(work:()=>Promise<void>){try{await work();}catch(error){setNotice(error instanceof Error?error.message:'Capture operation failed');}}
  function seek(seconds:number){setPosition(seconds);if(video.current)video.current.currentTime=seconds;}
  async function upload(file:File){
    if(file.size>128*1024*1024)throw new Error('Capture upload limit is 128 MiB');
    setUploading(true);
    try{
      const bytes=await crypto.subtle.digest('SHA-256',await file.arrayBuffer());
      const hash=Array.from(new Uint8Array(bytes),v=>v.toString(16).padStart(2,'0')).join('');
      setNotice(`Checking reviewed file-specific permission for SHA-256 ${hash}`);
      const form=new FormData();form.append('video',file);form.append('avatar_id',avatar);
      const data=await request('/api/studio/capture/',{method:'POST',headers:{'X-Recording-SHA256':hash},body:form});
      await refresh();setSelected(data.id);
    }finally{setUploading(false);}
  }
  return <main className="studio-shell"><a href="/studio">← Avatar Studio</a><h1>Local Motion Capture Studio</h1>
    <p>HUMAN MOTION RETARGETING TEST — NOT VALIDATED BSL</p>
    <p>Process only recordings with reviewed, file-specific permissions. Processing stays on this computer. Upload does not grant extraction or redistribution rights.</p>
    <p role="status">{notice}</p>
    {!authenticated&&<form onSubmit={e=>{e.preventDefault();void action(async()=>{const data=await request('/api/studio/login/',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username,password})});setCsrf(data.csrf_token);setAuthenticated(data.authenticated);setPassword('');await refresh();});}}>
      <label>Username<input autoComplete="username" value={username} onChange={e=>setUsername(e.target.value)}/></label>
      <label>Password<input autoComplete="current-password" type="password" value={password} onChange={e=>setPassword(e.target.value)}/></label><button>Sign in</button></form>}
    <div className="studio-toolbar"><label>Approved avatar<select value={avatar} onChange={e=>setAvatar(e.target.value)}>{avatars.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
      <label>Authorised MP4 (maximum 60 seconds)<input aria-label="Authorised capture recording" type="file" accept="video/mp4" disabled={!authenticated||!avatar||uploading} onChange={e=>{const f=e.target.files?.[0];if(f)void action(()=>upload(f));}}/></label>
      <label>Session<select value={selected} onChange={e=>setSelected(e.target.value)}><option value="">Select a private session</option>{sessions.map(s=><option key={s.id} value={s.id}>{s.title} — {s.status}</option>)}</select></label></div>
    <fieldset><legend>Tracking and filtering</legend><label>Filter<select value={options.filter} onChange={e=>setOptions({...options,filter:e.target.value})}><option value="one_euro">Adaptive One Euro</option><option value="none">Unfiltered</option></select></label>
      {([['min_cutoff',.5,20,.5],['beta',0,5,.1],['confidence_threshold',.1,.95,.05],['max_gap_ms',0,200,10],['blend_ms',0,500,10]] as const).map(([key,min,max,step])=><label key={key}>{key.replaceAll('_',' ')}: {options[key]}<input aria-label={key} type="range" min={min} max={max} step={step} value={options[key]} onChange={e=>setOptions({...options,[key]:Number(e.target.value)})}/></label>)}
      <button disabled={!session||['queued','running'].includes(session.status)} onClick={()=>void action(async()=>{await request(`/api/studio/capture/${selected}/`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({options})});await refresh();})}>Extract and retarget locally</button>
      <button disabled={!session||!['queued','running'].includes(session.status)} onClick={()=>void action(async()=>{await request(`/api/studio/capture/${selected}/cancel/`,{method:'POST'});await refresh();})}>Cancel job</button>
      <p>Settings apply to the next run. The filtered and unfiltered results remain separate. Missing detections are never replaced with synthetic human motion.</p></fieldset>
    {session&&<><p>Status: {session.status} {session.error_code}</p><div className="capture-grid">
      <section><h2>Original recording and detected landmarks</h2><div className="capture-source"><video ref={video} src={session.source_url} controls onTimeUpdate={e=>setPosition(e.currentTarget.currentTime)}/><CaptureOverlay frame={frame}/></div></section>
      <section><h2>Retargeted MakeHuman avatar</h2>{session.outputs.avatar?<AvatarCanvas url={view==='raw'?session.outputs['raw-avatar']:session.outputs.avatar} settings={{background:'#303845',light:2,scale:1,camera:1.5}} controls={{skeleton,waistUp:true}} clock={()=>video.current&&!video.current.paused?video.current.currentTime:position}/>:<p>No retargeted output exists yet.</p>}</section></div>
      <div className="studio-toolbar"><label>Playback speed<select value={rate} onChange={e=>setRate(Number(e.target.value))}>{[.25,.5,1].map(v=><option key={v} value={v}>{v}×</option>)}</select></label>
        <button disabled={!current} onClick={()=>{video.current?.pause();seek((current?.frames[Math.max(0,index-1)]?.time_ms??0)/1000);}}>Previous frame</button>
        <button disabled={!current} onClick={()=>{video.current?.pause();seek((current?.frames[Math.min((current?.frames.length??1)-1,index+1)]?.time_ms??0)/1000);}}>Next frame</button>
        <label>Inspect result<select value={view} onChange={e=>setView(e.target.value)}><option value="filtered">Filtered</option><option value="raw">Unfiltered</option></select></label>
        <label><input type="checkbox" checked={skeleton} onChange={e=>setSkeleton(e.target.checked)}/>Target skeleton overlay</label>
        <label>Timeline<input aria-label="Capture timeline" type="range" min="0" max={(current?.frames.at(-1)?.time_ms??1)/1000} step=".001" value={position} onChange={e=>seek(Number(e.target.value))}/></label><span>{position.toFixed(3)}s</span></div>
      <h2>Tracking warnings and measurements</h2><pre>{JSON.stringify(session.diagnostics,null,2)}</pre>
      <h2>Actual outputs</h2>{Object.entries(session.outputs).map(([key,url])=><p key={key}><a href={url} target="_blank" rel="noreferrer">Inspect {key}</a> · <a href={`${url}?download=1`}>Export {key} (permission checked)</a></p>)}
      {session.outputs.comparison&&<video aria-label="Rendered side-by-side comparison" src={session.outputs.comparison} controls/>}
    </>}
  </main>;
}
