import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import DatasetPage from './DatasetPage';

// Explicitly synthetic API fixture; the running page consumes PostgreSQL counts only.
function fixture() {
  const rights = { name: 'Test metadata grant', scope: 'metadata', source_url: 'https://example.org/terms',
    attribution: 'Synthetic test attribution', conditions: 'Metadata only.',
    permissions: { research: { decision: 'allowed', rationale: 'Metadata only.', evidence_url: 'https://example.org/terms' } } };
  return { datasets: [{ slug: 'fixture', name: 'Fixture catalogue', version: 'test', signed_language: 'bfi',
    source_url: 'https://example.org/', source_sha256: 'source-test-hash', normalized_sha256: 'json-test-hash',
    imported_at: '2026-12-06T09:00:00Z',
    statistics: { vocabulary_labels: 3, labels_with_media_records: 2, labels_without_media_records: 1,
      media_records: 4, imported_entries: 3, imported_exemplars: 4, import_complete: true,
      pilot_entries: 2, pilot_media_references: 2, pilot_media_permitted_for_research: 0,
      verified_media_files: 0, duplicate_url_records: 1, labels_with_multiple_exemplars: 1,
      missing_fields: { signer: 4 }, link_audit: { checked: 0, unchecked: 4, accessible: null, broken: null,
        statuses: { unchecked: 4 }, scope: 'No media body downloaded.' } },
    metadata_licence: rights,
    media_licence: { ...rights, name: 'Uncleared original media', scope: 'media', permissions: {} },
    pilot_preview: [{ upstream_id: '0', english_label: 'fixture-label', normalized_label: 'fixture label' }],
  }] };
}

describe('dataset management', () => {
  it('shows session candidates with unmeasured vocabulary rather than inventing sign counts', async () => {
    const data = fixture();
    const corpus = { ...data, datasets: data.datasets.map(item => ({ ...item, statistics: {
      ...item.statistics, vocabulary_labels: null, labels_with_media_records: undefined,
      source_records: 9, candidate_note: 'Sessions are not isolated signs.',
      candidate_lexical_prompts: ['SYNTHETIC PROMPT'],
    } })) };
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => corpus }));
    render(<DatasetPage />);
    expect(await screen.findByText(/Candidate elicitation prompts.*SYNTHETIC PROMPT/)).toBeVisible();
    expect(screen.getByText(/Imported source records: 9/)).toBeVisible();
    expect(screen.getAllByText('Not measured').length).toBeGreaterThanOrEqual(4);
  });
  it('renders server statistics with unknown permissions and unmeasured link counts', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => fixture() }));
    render(<DatasetPage />);
    expect(await screen.findByText('Fixture catalogue test')).toBeVisible();
    expect(screen.getByText(/fixture-label/)).toBeVisible();
    expect(screen.getAllByText('Not measured')).toHaveLength(2);
    expect(screen.getAllByText('unknown').length).toBeGreaterThan(0);
    expect(screen.getByText(/Metadata permissions do not clear original video/)).toBeVisible();
    expect(screen.queryByRole('button', { name: /download/i })).not.toBeInTheDocument();
  });

  it('does not fabricate counts before an import exists', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ datasets: [] }) }));
    render(<DatasetPage />);
    expect(await screen.findByText(/No metadata has been imported/)).toBeVisible();
    expect(screen.queryByText('Source vocabulary labels')).not.toBeInTheDocument();
  });

  it('shows a useful API failure instead of stale statistics', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')));
    render(<DatasetPage />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Dataset statistics could not be loaded');
  });

  it('rejects malformed catalogue responses', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ datasets: [{ name: 'invalid' }] }) }));
    render(<DatasetPage />);
    expect(await screen.findByRole('alert')).toBeVisible();
  });

  it('explains a licence restriction without showing counts', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 403 }));
    render(<DatasetPage />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Metadata access is blocked by its licence registry.');
    expect(screen.queryByText('Source vocabulary labels')).not.toBeInTheDocument();
  });
});
