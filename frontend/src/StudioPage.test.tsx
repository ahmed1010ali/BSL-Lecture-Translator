import { fireEvent, render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import StudioPage from './StudioPage';

vi.mock('./AvatarCanvas', () => ({ default: () => <div>Test WebGL boundary</div> }));

it('shows no fabricated avatar, jobs or local model performance', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => ({ ok: true, json: async () => url.includes('session')
    ? { authenticated: false, csrf_token: 'test-csrf' }
    : { avatars: [], lectures: [], renders: [], local_models: { available: false, models: [], error: 'local_ollama_unavailable' } } })));
  render(<StudioPage />);
  expect(await screen.findByText('Showing actual application records. Technical motion only.')).toBeVisible();
  expect(screen.getByText(/offline avatar render must finish/)).toBeVisible();
  fireEvent.click(screen.getByRole('button', { name: 'Render Queue' }));
  expect(screen.getByText('No render jobs exist.')).toBeVisible();
  fireEvent.click(screen.getByRole('button', { name: 'Translation Playground' }));
  expect(screen.getByText(/unavailable; no model inference evaluated/)).toBeVisible();
  expect(screen.getByRole('button', { name: 'Create provisional research record' })).toBeDisabled();
});
