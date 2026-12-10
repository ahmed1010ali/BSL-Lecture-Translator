import { useCallback, useEffect, useState } from 'react';

type Track = { id: string; source_type: string; declared_language: string; sha256: string;
  technical_status: string; linguistic_status: string; distribution_status: string;
  alignment_review_status: string; alignment_revision: number; alignment: Record<string, unknown>;
  conflicts: unknown[]; video_url: string; duration_ms: number | null; frame_rate: string;
  width: number | null; height: number | null; provenance: unknown };

export default function SigningTrackPanel({ lectureId, csrf, onExport }: {
  lectureId: string; csrf: string; onExport: () => void;
}) {
  const [tracks, setTracks] = useState<Track[]>([]), [selected, setSelected] = useState('');
  const [notice, setNotice] = useState('Loading independent tracks…');
  const [editor, setEditor] = useState('{}'), [notes, setNotes] = useState('');
  const [layout, setLayout] = useState('bottom-right'), [size, setSize] = useState(.3);
  const [burn, setBurn] = useState(false), [reviewer, setReviewer] = useState('');
  const [customPosition, setCustomPosition] = useState('');
  const current = tracks.find(t => t.id === selected);
  const load = useCallback(async () => {
    const response = await fetch(`/api/studio/lectures/${lectureId}/signing-tracks/`, { cache: 'no-store' });
    if (!response.ok) throw new Error('Independent tracks unavailable or permission denied.');
    const result = await response.json(); setTracks(result.tracks);
  }, [lectureId]);
  async function action(work: () => Promise<void>) {
    try { await work(); } catch (error) { setNotice(error instanceof Error ? error.message : 'Request failed.'); }
  }
  useEffect(() => { setSelected(''); setTracks([]); void action(async () => { await load(); setNotice('Private tracks only. Technical acceptance is separate from BSL review.'); }); }, [load]);
  useEffect(() => { if (current) setEditor(JSON.stringify(current.alignment, null, 2)); }, [current?.id, current?.alignment_revision]);
  async function send(suffix: string, data: unknown, method = 'POST') {
    const response = await fetch(`/api/studio/signing-tracks/${selected}/${suffix}`, {
      method, headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf }, body: JSON.stringify(data),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(JSON.stringify(result.error ?? result) + (result.conflicts ? `: ${JSON.stringify(result.conflicts)}` : ''));
    return result;
  }
  return <section className="studio-card"><h2>Independent signing video</h2>
    <p>Attach a local video with an operator-reviewed, exact-file grant. No motion extraction or external upload is performed. Exports are private; a burned-in signing window cannot be hidden later.</p>
    <p role="status">{notice}</p>
    <form onSubmit={e => { e.preventDefault(); const fields = new FormData(e.currentTarget);
      const hash = String(fields.get('sha256')); fields.delete('sha256');
      void action(async () => { const response = await fetch(`/api/studio/lectures/${lectureId}/signing-tracks/`, {
        method: 'POST', headers: { 'X-CSRFToken': csrf, 'X-Signing-SHA256': hash }, body: fields,
      }); const result = await response.json(); if (!response.ok) throw new Error(JSON.stringify(result.error ?? result));
        await load(); setSelected(result.id); setNotice('Attached. Refresh tracks after the media worker finishes inspection.'); });
    }}><label>Reviewed signing SHA-256<input name="sha256" pattern="[a-f0-9]{64}" required /></label>
      <label>Independent local MP4<input name="video" type="file" accept="video/mp4,.mp4" required /></label>
      <button>Attach independent video</button></form>
    <div className="studio-toolbar"><label>Signing track<select aria-label="Signing track" value={selected} onChange={e => setSelected(e.target.value)}>
      <option value="">Select an attached track</option>{tracks.map(t => <option key={t.id} value={t.id}>{t.source_type} · {t.id.slice(0, 8)}</option>)}</select></label>
      <button onClick={() => void action(load)}>Refresh signing tracks</button></div>
    {current && <>
      <p>Source: {current.source_type} · Language: {current.declared_language} · {current.width}×{current.height} · {current.frame_rate} fps · {current.duration_ms} ms</p>
      <p>Technical: {current.technical_status} · Linguistic: {current.linguistic_status} · Distribution: {current.distribution_status} · Alignment: {current.alignment_review_status}</p>
      {current.source_type === 'technical_fixture' && <strong>TECHNICAL SYNCHRONISATION TEST — NOT BSL</strong>}
      {current.technical_status === 'verified' && <video controls preload="metadata" src={current.video_url} style={{maxHeight: 320, maxWidth: '100%'}} />}
      <details><summary>Source provenance and hash</summary><pre>{JSON.stringify({ sha256: current.sha256, provenance: current.provenance }, null, 2)}</pre></details>
      <p>Preserve natural speed. Signing and explicit non-signing intervals must cover the lecture. Edit the complete versioned alignment; new revisions require new review.</p>
      <label>Independent alignment JSON<textarea aria-label="Independent alignment JSON" rows={12} value={editor} onChange={e => setEditor(e.target.value)} /></label>
      <button onClick={() => void action(async () => { await send('alignment/', { expected_revision: current.alignment_revision, document: JSON.parse(editor) }, 'PUT'); await load(); setNotice('Alignment saved; review required.'); })}>Save independent alignment</button>
      <p>Timing conflicts: {JSON.stringify(current.conflicts)}</p>
      {current.source_type === 'technical_fixture' ? <><label>Technical review notes<textarea value={notes} onChange={e => setNotes(e.target.value)} /></label>
        <button onClick={() => void action(async () => { await send('review/', { notes, linguistic_approved: false }); await load(); setNotice('Technical alignment reviewed. This is not BSL approval.'); })}>Record technical fixture review (operator)</button></> :
        <><label>Independent qualified reviewer ID<input value={reviewer} onChange={e => setReviewer(e.target.value)} /></label>
          <button onClick={() => void action(async () => { await send('', { assigned_reviewer_id: Number(reviewer) }, 'PATCH'); await load(); setNotice('Reviewer assigned; qualified review of this exact media/alignment is required.'); })}>Assign reviewer</button></>}
      <div className="studio-toolbar"><label>Signing layout<select value={layout} onChange={e => setLayout(e.target.value)}><option value="bottom-right">Bottom right</option><option value="bottom-left">Bottom left</option><option value="side-by-side">Side by side</option></select></label>
        <label>Signing window width<input aria-label="Signing window width" type="range" min=".2" max=".45" step=".01" value={size} onChange={e => setSize(Number(e.target.value))} /></label>
        <label>Optional window position [x,y]<input value={customPosition} onChange={e => setCustomPosition(e.target.value)} /></label>
        <label><input type="checkbox" checked={burn} onChange={e => setBurn(e.target.checked)} />Burn original captions</label>
        <button disabled={current.technical_status !== 'verified' || !['technical_reviewed', 'qualified_reviewed'].includes(current.alignment_review_status) || current.conflicts.length > 0} onClick={() => void action(async () => {
          await send('render/', { config: { resolution: 1080, fps: 24, layout, avatar_size: size, burn_captions: burn, caption_safe: true, video_quality: 'review',
            ...(customPosition ? { signing_position: JSON.parse(customPosition) } : {}) } }); setNotice('Independent video export queued.'); onExport();
        })}>Export independent video (private MP4)</button></div>
    </>}
  </section>;
}
