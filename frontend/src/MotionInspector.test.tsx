import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import MotionInspector from './MotionInspector';

function fixture() {
  const point = (x: number) => ({ position: [x, 0.5], confidence: 1, missing_reason: null });
  return { document: { schema: 'bsl-motion/1', kind: 'synthetic_test', signed_language: 'und',
    is_bsl_translation: false, linguistic_status: 'not_validated', source_format: 'dwpose',
    fps: { num: 24, den: 1 }, timebase: { num: 1, den: 24 }, tracking: 'persistent',
    coordinates: { dimensions: 2, space: 'synthetic_image', units: 'normalized', axes: ['x', 'y'], origin: 'top_left', handedness: 'source_labels' },
    channels: Object.fromEntries(['body', 'left_hand', 'right_hand', 'face'].map(c => [c, { names: ['test_point'], edges: [] }])),
    frames: [0, 1, 2].map(ticks => ({ ticks, people: [{ detection_id: 'test', track_id: 'synthetic',
      landmarks: { body: [point(0.5)], left_hand: [point(0.7)], right_hand: [point(0.3)], face: [point(0.5)] } }] })),
    provenance: { source_id: 'synthetic-unit-test' } }, quality: { missing: 1, low_confidence: 1, warnings: ['Synthetic missing point test'] } };
}

describe('motion inspector', () => {
  it('keeps the display scale stable across frames in the same source coordinate system', async () => {
    const data = fixture();
    data.document.coordinates.space = 'synthetic_pixels';
    data.document.coordinates.units = 'pixels';
    data.document.frames[1].people[0].landmarks.body[0].position = [5, 0.5];
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => data }));
    const { container } = render(<MotionInspector />);
    await screen.findByText('SYNTHETIC TECHNICAL TEST — NOT BSL');
    expect(container.querySelector('[data-channel="body"] circle')).toHaveAttribute('cx', '112');
    fireEvent.click(screen.getByRole('button', { name: 'Next frame' }));
    expect(container.querySelector('[data-channel="body"] circle')).toHaveAttribute('cx', '760');
  });
  it('labels synthetic data and preserves anatomical labels when mirrored', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => fixture() }));
    const { container } = render(<MotionInspector />);
    expect(await screen.findByText('SYNTHETIC TECHNICAL TEST — NOT BSL')).toBeVisible();
    expect(screen.getByText(/Sequence missing points: 1/)).toBeVisible();
    expect(container.querySelector('[data-channel="left_hand"]')).toHaveAttribute('stroke', '#007f87');
    fireEvent.click(screen.getByLabelText('Mirror display only'));
    expect(screen.getByLabelText('Anatomical left hand')).toBeChecked();
    expect(screen.getByLabelText('Anatomical right hand')).toBeChecked();
    expect(screen.getByText(/pending human review/)).toBeVisible();
  });

  it('supports frame navigation, playback, speed and timeline seeking', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => fixture() }));
    render(<MotionInspector />);
    await screen.findByText('SYNTHETIC TECHNICAL TEST — NOT BSL');
    fireEvent.click(screen.getByRole('button', { name: 'Next frame' }));
    expect(screen.getByLabelText('Current frame')).toHaveTextContent('Frame 2 / 3');
    expect(screen.getByText(/41.67 ms/)).toBeVisible();
    fireEvent.change(screen.getByLabelText('Playback speed'), { target: { value: '2' } });
    expect(screen.getByLabelText('Playback speed')).toHaveValue('2');
    fireEvent.click(screen.getByRole('button', { name: 'Play' }));
    expect(screen.getByRole('button', { name: 'Pause' })).toBeVisible();
    fireEvent.change(screen.getByLabelText('Motion timeline'), { target: { value: '2' } });
    expect(screen.getByLabelText('Current frame')).toHaveTextContent('Frame 3 / 3');
    expect(screen.getByRole('button', { name: 'Play' })).toBeVisible();
    expect(screen.getByRole('button', { name: 'Next frame' })).toBeDisabled();
  });

  it('does not expose restricted catalogue assets or fabricate a fallback', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => fixture() })
      .mockResolvedValueOnce({ ok: false, status: 403 }));
    render(<MotionInspector />);
    await screen.findByText('SYNTHETIC TECHNICAL TEST — NOT BSL');
    fireEvent.click(screen.getByRole('button', { name: 'Load authorised catalogue' }));
    expect(await screen.findByText(/An authenticated session and cleared motion rights/)).toBeVisible();
    expect(screen.queryByLabelText('Authorised motion asset')).not.toBeInTheDocument();
  });

  it('rejects a false BSL claim and displays request errors', async () => {
    const data = fixture();
    data.document.is_bsl_translation = true;
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => data }));
    render(<MotionInspector />);
    expect(await screen.findByText('Invalid or unsupported landmark response.')).toBeVisible();
    expect(screen.queryByRole('img')).not.toBeInTheDocument();
  });
});
