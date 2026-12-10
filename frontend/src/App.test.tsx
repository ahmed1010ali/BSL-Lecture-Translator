import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from './App';

const keys = ['backend', 'database', 'migrations', 'redis', 'worker', 'channels'];
const snapshot = () => ({
  phase: 1, signed_language: 'bfi', status: 'healthy', checked_at: '2026-12-05T12:00:00Z',
  services: Object.fromEntries(keys.map(name => [name, { status: 'healthy', message: `${name} probe passed`, duration_ms: 1 }])),
});
function mockFetch(api: unknown = snapshot(), status = 200) {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => url === '/'
    ? { ok: true, headers: new Headers({ 'content-type': 'text/html' }) }
    : { status, json: async () => api }));
}

describe('live foundation dashboard', () => {
  it('shows actual per-service results and limited scope', async () => {
    mockFetch();
    render(<App />);
    expect(await screen.findByText('All service checks passed.')).toBeVisible();
    expect(screen.getByText(/No validated BSL translation engine is available/)).toBeVisible();
    expect(screen.getAllByText('Healthy')).toHaveLength(7);
    expect(screen.getByRole('link', { name: 'API documentation' })).toHaveAttribute('href', '/api/docs/');
    expect(screen.queryByLabelText(/upload/i)).not.toBeInTheDocument();
  });

  it('renders a failed worker even when the API returns 503', async () => {
    const data = snapshot();
    data.status = 'degraded';
    data.services.worker = { status: 'unhealthy', message: 'Celery test task timed out.', duration_ms: 2000 };
    mockFetch(data, 503);
    render(<App />);
    expect(await screen.findByText(/Some services need attention/)).toBeVisible();
    expect(within(screen.getByRole('article', { name: 'Celery worker' })).getByText('Unhealthy')).toBeVisible();
    expect(within(screen.getByRole('article', { name: 'Redis' })).getByText('Healthy')).toBeVisible();
  });

  it('marks previous backend results unknown after loss of API connectivity', async () => {
    mockFetch();
    render(<App />);
    await screen.findByText('All service checks passed.');
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      if (url === '/') return { ok: true, headers: new Headers({ 'content-type': 'text/html' }) };
      throw new Error('offline');
    }));
    fireEvent.click(screen.getByRole('button', { name: 'Refresh health' }));
    expect(await screen.findByText(/API health unavailable/)).toBeVisible();
    expect(screen.getAllByText('Unknown')).toHaveLength(6);
    expect(screen.getAllByText('Healthy')).toHaveLength(1);
  });

  it('rejects an API configured for ASL or malformed health data', async () => {
    mockFetch({ ...snapshot(), signed_language: 'ase' });
    render(<App />);
    expect(await screen.findByText(/API health unavailable/)).toBeVisible();
    expect(screen.getAllByText('Unknown')).toHaveLength(6);
  });

  it('rechecks services automatically and cleans up its timer', async () => {
    mockFetch();
    vi.useFakeTimers();
    const view = render(<App />);
    await act(async () => { await vi.advanceTimersByTimeAsync(10000); });
    expect(vi.mocked(fetch).mock.calls.filter(([url]) => url === '/api/health/services/')).toHaveLength(2);
    view.unmount();
    expect(vi.getTimerCount()).toBe(0);
    vi.useRealTimers();
  });

  it('reports failure of the frontend HTTP check separately', async () => {
    mockFetch();
    vi.mocked(fetch).mockImplementation(async url => {
      if (url === '/') throw new Error('frontend offline');
      return { status: 200, json: async () => snapshot() } as Response;
    });
    render(<App />);
    await waitFor(() => expect(within(screen.getByRole('article', { name: 'React frontend' })).getByText('Unhealthy')).toBeVisible());
  });

  it('keeps a successful frontend result when the API times out', async () => {
    vi.useFakeTimers();
    vi.stubGlobal('fetch', vi.fn((url: string, options: RequestInit) => {
      if (url === '/') return Promise.resolve({ ok: true, headers: new Headers({ 'content-type': 'text/html' }) });
      return new Promise((_, reject) => options.signal?.addEventListener('abort', () => reject(new Error('timeout'))));
    }));
    const view = render(<App />);
    await act(async () => { await vi.advanceTimersByTimeAsync(8000); });
    expect(screen.getByText(/API health unavailable/)).toBeVisible();
    expect(within(screen.getByRole('article', { name: 'React frontend' })).getByText('Healthy')).toBeVisible();
    expect(screen.getAllByText('Unknown')).toHaveLength(6);
    view.unmount();
    vi.useRealTimers();
  });
});
