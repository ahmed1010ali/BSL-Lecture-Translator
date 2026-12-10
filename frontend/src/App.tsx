import { useCallback, useEffect, useRef, useState } from 'react';

type Health = 'healthy' | 'unhealthy' | 'unknown';
type Check = { status: Health; message: string; duration_ms: number };
const serviceNames = ['backend', 'database', 'migrations', 'redis', 'worker', 'channels'] as const;
type Service = typeof serviceNames[number] | 'frontend';
type Snapshot = {
  phase: 1; signed_language: 'bfi'; checked_at: string; status: 'healthy' | 'degraded';
  services: Record<typeof serviceNames[number], Check>;
};
const names: Record<Service, string> = {
  frontend: 'React frontend', backend: 'Django API', database: 'PostgreSQL',
  migrations: 'Database migrations', redis: 'Redis', worker: 'Celery worker', channels: 'Django Channels',
};
const unknown = (message: string): Check => ({ status: 'unknown', message, duration_ms: 0 });
const emptyChecks = (message: string): Record<Service, Check> => Object.fromEntries(
  [...serviceNames, 'frontend'].map(name => [name, unknown(message)]),
) as Record<Service, Check>;

function isSnapshot(data: unknown): data is Snapshot {
  if (!data || typeof data !== 'object') return false;
  const item = data as Snapshot;
  return item.phase === 1 && item.signed_language === 'bfi'
    && ['healthy', 'degraded'].includes(item.status)
    && typeof item.checked_at === 'string' && Number.isFinite(Date.parse(item.checked_at))
    && serviceNames.every(name => {
      const check = item.services?.[name];
      return check && ['healthy', 'unhealthy', 'unknown'].includes(check.status)
        && typeof check.message === 'string' && typeof check.duration_ms === 'number';
    });
}

export default function App() {
  const [checks, setChecks] = useState(() => emptyChecks('Waiting for the first live check.'));
  const [checkedAt, setCheckedAt] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [notice, setNotice] = useState('Checking services…');
  const currentRequest = useRef<AbortController | null>(null);

  const refresh = useCallback(async () => {
    currentRequest.current?.abort();
    const controller = new AbortController();
    currentRequest.current = controller;
    setRefreshing(true);
    const timeout = setTimeout(() => controller.abort(), 8000);
    const options = { signal: controller.signal, cache: 'no-store' as RequestCache };
    const frontendCheck = async (): Promise<Check> => {
      try {
        const response = await fetch('/', options);
        if (!response.ok || !response.headers.get('content-type')?.includes('text/html')) {
          throw new Error('Frontend HTTP check failed');
        }
        return { status: 'healthy', message: 'Frontend HTTP server responded.', duration_ms: 0 };
      } catch {
        return { status: 'unhealthy', message: 'Frontend HTTP server could not be verified.', duration_ms: 0 };
      }
    };
    const frontendResult = frontendCheck();
    try {
      const [frontend, response] = await Promise.all([
        frontendResult, fetch('/api/health/services/', options),
      ]);
      if (![200, 503].includes(response.status)) throw new Error('Unexpected API response');
      const snapshot: unknown = await response.json();
      if (!isSnapshot(snapshot)) throw new Error('Invalid health response');
      if (currentRequest.current !== controller) return;
      setChecks({ ...snapshot.services, frontend });
      setCheckedAt(snapshot.checked_at);
      setNotice(serviceNames.every(name => snapshot.services[name].status === 'healthy') && frontend.status === 'healthy'
        ? 'All service checks passed.' : 'Some services need attention. See the check results below.');
    } catch {
      if (currentRequest.current !== controller) return;
      const frontend = await frontendResult;
      if (currentRequest.current !== controller) return;
      setChecks({ ...emptyChecks('Unknown: the API health check could not be completed.'), frontend });
      setNotice('API health unavailable. Check the backend service and refresh. Previous results are no longer current.');
    } finally {
      clearTimeout(timeout);
      if (currentRequest.current === controller) setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    const interval = setInterval(() => void refresh(), 10000);
    return () => { clearInterval(interval); currentRequest.current?.abort(); currentRequest.current = null; };
  }, [refresh]);

  return (
    <main className="mx-auto max-w-6xl px-6 py-12 sm:py-16">
      <header className="flex flex-wrap items-start justify-between gap-6">
        <div>
          <p className="mb-4 text-sm font-semibold uppercase tracking-widest text-teal-700">Foundation services · Phases 1–2</p>
          <h1 className="text-3xl font-semibold tracking-tight sm:text-5xl">BSL Lecture Translator</h1>
          <p className="mt-4 max-w-2xl leading-relaxed text-slate-600">Local development dashboard for British Sign Language lecture accessibility.</p>
        </div>
        <a className="rounded-lg border border-slate-300 bg-white px-4 py-2 font-medium text-teal-800 underline underline-offset-4" href="/api/docs/">API documentation</a>
        <a className="rounded-lg border border-slate-300 bg-white px-4 py-2 font-medium text-teal-800 underline underline-offset-4" href="/datasets">Dataset management</a>
        <a className="rounded-lg border border-slate-300 bg-white px-4 py-2 font-medium text-teal-800 underline underline-offset-4" href="/motion">Motion inspector</a>
        <a className="rounded-lg border border-slate-300 bg-white px-4 py-2 font-medium text-teal-800 underline underline-offset-4" href="/studio">Technical Avatar Studio</a>
      </header>
      <section aria-labelledby="health" className="mt-10">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 id="health" className="text-xl font-semibold">Live service health</h2>
            <p className="mt-1 text-sm text-slate-600">Real checks every 10 seconds. Worker health requires a completed test task.</p>
          </div>
          <button type="button" onClick={() => void refresh()} disabled={refreshing}
            className="rounded-lg bg-teal-800 px-5 py-2 font-medium text-white disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-teal-800">
            {refreshing ? 'Checking…' : 'Refresh health'}
          </button>
        </div>
        <p role="status" className="mt-5 text-sm font-medium">{notice}</p>
        <p className="mt-1 text-sm text-slate-500">Last completed API check: {checkedAt
          ? <time dateTime={checkedAt}>{new Date(checkedAt).toLocaleTimeString('en-GB')}</time>
          : 'No result yet'}</p>
        <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {(['frontend', ...serviceNames] as Service[]).map(service => (
            <article key={service} aria-label={names[service]} className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-start justify-between gap-3">
                <h3 className="font-semibold">{names[service]}</h3>
                <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${checks[service].status === 'healthy'
                  ? 'bg-emerald-100 text-emerald-900' : checks[service].status === 'unhealthy'
                    ? 'bg-rose-100 text-rose-900' : 'bg-slate-100 text-slate-700'}`}>
                  {checks[service].status === 'healthy' ? 'Healthy' : checks[service].status === 'unhealthy' ? 'Unhealthy' : 'Unknown'}
                </span>
              </div>
              <p className="mt-4 text-sm leading-relaxed text-slate-600">{checks[service].message}</p>
              {checks[service].duration_ms > 0 && <p className="mt-3 text-xs text-slate-500">{checks[service].duration_ms} ms</p>}
            </article>
          ))}
        </div>
      </section>
      <aside aria-labelledby="scope" className="mt-8 rounded-xl border border-amber-200 bg-amber-50 p-6">
        <h2 id="scope" className="font-semibold">Technical research prototype</h2>
        <p className="mt-2 text-sm leading-relaxed text-slate-700">No validated BSL translation engine is available. The studio supports original synthetic animation and authorised lecture composition. Unreviewed glosses and uncleared human motion remain blocked.</p>
      </aside>
    </main>
  );
}
