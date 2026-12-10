import { useEffect, useState } from 'react';

type Permission = { decision: 'allowed' | 'prohibited' | 'unknown'; rationale: string; evidence_url: string };
type Licence = { name: string; scope: string; source_url: string; attribution: string; conditions: string; permissions: Record<string, Permission> };
type Stats = {
  motion_reference_count?: number; verified_motion_files?: number; decoded_motion_files?: number;
  provider?: string; source_records?: number; candidate_note?: string; candidate_lexical_prompts?: string[];
  vocabulary_labels: number; labels_with_media_records: number; labels_without_media_records: number;
  media_records: number; imported_entries: number; imported_exemplars: number; import_complete: boolean;
  pilot_entries: number; pilot_media_references: number; pilot_media_permitted_for_research: number;
  verified_media_files: number; duplicate_url_records: number; labels_with_multiple_exemplars: number;
  missing_fields: Record<string, number>;
  link_audit: { checked: number; unchecked: number; accessible: number | null; broken: number | null; statuses: Record<string, number>; scope: string };
};
type Dataset = {
  slug: string; name: string; version: string; signed_language: string; source_url: string;
  source_sha256: string; normalized_sha256: string; imported_at: string | null;
  statistics: Stats; metadata_licence: Licence; media_licence: Licence;
  pilot_preview: { upstream_id: string; english_label: string; normalized_label: string | null }[];
};
const usages: Record<string, string> = {
  motion_visualisation: 'Motion visualisation', motion_reconstruction: 'Motion reconstruction',
  motion_data_redistribution: 'Motion data redistribution',
  metadata_import: 'Metadata import', media_download: 'Media download', local_storage: 'Local storage',
  motion_retargeting: 'Motion retargeting', avatar_video_distribution: 'Avatar video distribution',
  participant_privacy_likeness: 'Participant privacy and likeness (separate from copyright)',
  research: 'Research use', education: 'Educational use', commercial: 'Commercial use',
  original_video_redistribution: 'Original video redistribution', motion_extraction: 'Motion extraction',
  model_training: 'Model training', generated_derivative_assets: 'Generated derivative assets',
  production_deployment: 'Production deployment',
};
const number = (value: number | null | undefined) => value == null ? 'Not measured' : value.toLocaleString('en-GB');

export default function DatasetPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    setLoading(true);
    setError('');
    fetch('/api/catalogue/datasets/', { signal: controller.signal, cache: 'no-store' })
      .then(async response => {
        if (!response.ok) throw new Error(response.status === 403
          ? 'Metadata access is blocked by its licence registry.' : 'Dataset API unavailable');
        const data = await response.json();
        if (!Array.isArray(data.datasets) || data.datasets.some((item: Dataset) =>
          !item || item.signed_language !== 'bfi' || !item.statistics || !item.metadata_licence?.permissions
          || !item.media_licence?.permissions || !Array.isArray(item.pilot_preview)
          || !item.statistics.link_audit || !item.statistics.missing_fields)) throw new Error('Invalid dataset response');
        if (active && !controller.signal.aborted) setDatasets(data.datasets);
      })
      .catch(error => { if (active) { setDatasets([]); setError(error instanceof Error
        && error.message === 'Metadata access is blocked by its licence registry.' ? error.message
        : 'Dataset statistics could not be loaded. Check the backend and refresh.'); } })
      .finally(() => { clearTimeout(timeout); if (active) setLoading(false); });
    return () => { active = false; clearTimeout(timeout); controller.abort(); };
  }, [revision]);

  return (
    <main className="mx-auto max-w-6xl px-6 py-12">
      <nav className="flex gap-6 text-sm font-medium text-teal-800"><a className="underline" href="/">Service health</a><a className="underline" href="/api/docs/">API documentation</a></nav>
      <header className="mt-8 flex flex-wrap items-start justify-between gap-5">
        <div><p className="text-sm font-semibold uppercase tracking-widest text-teal-700">Phase 2 · British Sign Language</p><h1 className="mt-3 text-4xl font-semibold">Dataset management</h1><p className="mt-4 text-slate-600">Measured catalogue statistics and scope-specific permissions from the imported metadata.</p></div>
        <button className="rounded-lg bg-teal-800 px-5 py-2 font-medium text-white disabled:opacity-60" disabled={loading} onClick={() => setRevision(value => value + 1)}>Refresh statistics</button>
      </header>
      <aside className="mt-8 rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm leading-relaxed">Metadata permissions do not clear original video, signer or derivative rights. Unknown permissions block use. No BSL translation is implemented, and exemplar records are not linguistically verified regional variants.</aside>
      {loading && <p role="status" className="mt-8">Loading real dataset statistics…</p>}
      {error && <p role="alert" className="mt-8 text-rose-800">{error}</p>}
      {!loading && !error && datasets.length === 0 && <p className="mt-8">No metadata has been imported. Run the documented metadata conversion and import commands.</p>}
      {!loading && !error && datasets.map(dataset => (
        <section className="mt-10" key={dataset.slug} aria-label={dataset.name}>
          <h2 className="text-2xl font-semibold">{dataset.name} {dataset.version}</h2>
          {dataset.statistics.candidate_note && <p className="mt-3 text-sm text-amber-900">{dataset.statistics.candidate_note} Imported source records: {number(dataset.statistics.source_records)}.</p>}
          {!!dataset.statistics.motion_reference_count && <p className="mt-3 text-sm">Motion references: {number(dataset.statistics.motion_reference_count)} · Verified motion files: {number(dataset.statistics.verified_motion_files)} · Decoded landmark files: {number(dataset.statistics.decoded_motion_files)}. Motion and inherited source rights are reviewed separately. <a href="/motion" className="underline">Open motion inspector</a>.</p>}
          {!!dataset.statistics.candidate_lexical_prompts?.length && <p className="mt-3 text-sm">Candidate elicitation prompts (not isolated signs): {dataset.statistics.candidate_lexical_prompts.join(', ')}</p>}
          <p className="mt-2 text-sm text-slate-600">BSL ({dataset.signed_language}) · {dataset.statistics.import_complete ? 'Import complete' : 'Import incomplete; counts may be partial'} · {dataset.imported_at ? `Imported ${new Date(dataset.imported_at).toLocaleString('en-GB')}` : 'No completed import timestamp'}</p>
          <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[
              ['Source vocabulary labels', dataset.statistics.vocabulary_labels],
              ['Labels with video records', dataset.statistics.labels_with_media_records],
              ['Imported exemplar records', dataset.statistics.imported_exemplars],
              ['Pilot metadata entries', dataset.statistics.pilot_entries],
              ['Pilot media permitted for research', dataset.statistics.pilot_media_permitted_for_research],
              ['Verified local media files', dataset.statistics.verified_media_files],
            ].map(([label, value]) => <div key={label} className="rounded-xl border border-slate-200 bg-white p-5"><p className="text-sm text-slate-600">{label}</p><p className="mt-2 text-3xl font-semibold">{number(value as number)}</p></div>)}
          </div>
          <h3 className="mt-8 text-xl font-semibold">Licence registry</h3>
          <p className="mt-2 text-sm text-slate-600">Copyright, file access, contractual acceptance and participant rights require separate clearance. An allowed copyright decision alone does not permit processing.</p>
          <div className="mt-4 overflow-x-auto"><table className="w-full border-collapse bg-white text-sm"><caption className="mb-3 text-left text-slate-600">Separate metadata and original-media decisions. Allowed metadata uses remain subject to attribution.</caption><thead><tr><th className="border border-slate-200 p-3 text-left">Use</th><th className="border border-slate-200 p-3 text-left">Metadata only</th><th className="border border-slate-200 p-3 text-left">Original media</th></tr></thead><tbody>
            {Object.entries(usages).map(([key, label]) => <tr key={key}><th className="border border-slate-200 p-3 text-left font-medium">{label}</th>{[dataset.metadata_licence, dataset.media_licence].map((licence, index) => <td className="border border-slate-200 p-3" key={index}><span className={licence.permissions[key]?.decision === 'allowed' ? 'font-semibold text-emerald-800' : 'font-semibold text-amber-900'}>{licence.permissions[key]?.decision ?? 'unknown'}</span><p className="mt-1 text-xs leading-relaxed text-slate-600">{licence.permissions[key]?.rationale ?? 'No affirmative permission recorded.'}</p></td>)}</tr>)}
          </tbody></table></div>
          <p className="mt-4 text-sm leading-relaxed text-slate-600">{dataset.metadata_licence.attribution}</p>
          <p className="mt-2 text-sm text-slate-600">{dataset.metadata_licence.conditions}</p>
          <p className="mt-3 text-sm"><a className="text-teal-800 underline" href={dataset.metadata_licence.source_url}>Published metadata licence</a> · <a className="text-teal-800 underline" href={dataset.source_url}>Official dataset page</a></p>
          <h3 className="mt-8 text-xl font-semibold">Availability and missing data</h3>
          <p className="mt-3 text-sm text-slate-600">{dataset.statistics.link_audit.scope}</p>
          <dl className="mt-4 grid gap-3 rounded-xl border border-slate-200 bg-white p-5 text-sm sm:grid-cols-2">
            {[
              ['HTTP link checks', dataset.statistics.link_audit.checked],
              ['Unverified links', dataset.statistics.link_audit.unchecked],
              ['Accessible media headers (not verified files)', dataset.statistics.link_audit.accessible],
              ['Broken links in checked sample', dataset.statistics.link_audit.broken],
              ['Duplicate source URL records', dataset.statistics.duplicate_url_records],
              ['Labels with multiple exemplars', dataset.statistics.labels_with_multiple_exemplars],
              ...Object.entries(dataset.statistics.missing_fields).map(([key, value]) => [`Missing ${key}`, value]),
            ].map(([key, value]) => <div key={String(key)} className="flex justify-between gap-4"><dt className="text-slate-600">{key}</dt><dd className="font-semibold">{number(value as number | null)}</dd></div>)}
          </dl>
          <h3 className="mt-8 text-xl font-semibold">Pilot vocabulary preview</h3>
          <p className="mt-2 text-sm text-slate-600">First ten selected metadata entries. These are English catalogue labels, not BSL translations or downloaded videos.</p>
          <ul className="mt-4 flex flex-wrap gap-2">{dataset.pilot_preview.map(entry => <li className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" key={entry.upstream_id}>{entry.english_label} <span className="text-slate-500">(ID {entry.upstream_id})</span></li>)}</ul>
          <details className="mt-8 rounded-xl border border-slate-200 bg-white p-5 text-sm"><summary className="cursor-pointer font-semibold">Provenance checksums</summary><p className="mt-3 break-all">Source SHA-256: {dataset.source_sha256}</p><p className="mt-2 break-all">Import JSON SHA-256: {dataset.normalized_sha256}</p></details>
        </section>
      ))}
    </main>
  );
}
