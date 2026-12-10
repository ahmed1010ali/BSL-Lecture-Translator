import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import SigningTrackPanel from './SigningTrackPanel';

const track = { id: 'track-1', source_type: 'technical_fixture', declared_language: 'und',
  sha256: 'a'.repeat(64), technical_status: 'verified', linguistic_status: 'not_applicable',
  distribution_status: 'prohibited', alignment_review_status: 'technical_reviewed',
  alignment_revision: 1, alignment: { revision: 1, segments: [] }, conflicts: [],
  duration_ms: 30000, frame_rate: '24', width: 360, height: 640, video_url: '/private-video', provenance: {} };

it('keeps fixture status separate and dispatches a private direct-video export with CSRF', async () => {
  const exported = vi.fn();
  const fetcher = vi.fn(async (url: string) => ({ ok: true, json: async () => url.endsWith('/render/') ? { id: 'render-1' } : { tracks: [track] } }));
  vi.stubGlobal('fetch', fetcher);
  render(<SigningTrackPanel lectureId="lecture-1" csrf="test-csrf" onExport={exported} />);
  await screen.findByRole('option', { name: /technical_fixture/ });
  fireEvent.change(screen.getByLabelText('Signing track'), { target: { value: track.id } });
  expect(screen.getByText('TECHNICAL SYNCHRONISATION TEST — NOT BSL')).toBeVisible();
  expect(screen.getByText(/Linguistic: not_applicable/)).toHaveTextContent('Distribution: prohibited');
  fireEvent.click(screen.getByRole('button', { name: /Export independent video/ }));
  await waitFor(() => expect(exported).toHaveBeenCalledOnce());
  const call = fetcher.mock.calls.find(([url]) => url.endsWith('/render/')) as unknown as [string, RequestInit];
  expect(call[1].headers).toEqual({ 'Content-Type': 'application/json', 'X-CSRFToken': 'test-csrf' });
  expect(JSON.parse(String(call[1].body))).toEqual({ config: expect.objectContaining({ layout: 'bottom-right', fps: 24 }) });
});

it('displays server timing conflicts and prevents export before review', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ tracks: [{ ...track, alignment_review_status: 'draft', conflicts: [{ code: 'missing_timeline_coverage' }] }] }) })));
  render(<SigningTrackPanel lectureId="lecture-1" csrf="test" onExport={() => {}} />);
  await screen.findByRole('option', { name: /technical_fixture/ });
  fireEvent.change(screen.getByLabelText('Signing track'), { target: { value: track.id } });
  expect(screen.getByText(/missing_timeline_coverage/)).toBeVisible();
  expect(screen.getByRole('button', { name: /Export independent video/ })).toBeDisabled();
});

it('does not offer an invented track when the private API is unavailable', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false })));
  render(<SigningTrackPanel lectureId="lecture-1" csrf="test" onExport={() => {}} />);
  expect(await screen.findByText(/Independent tracks unavailable/)).toBeVisible();
  expect(screen.queryByRole('button', { name: /Export independent video/ })).not.toBeInTheDocument();
});
