import { useEffect, useState } from "react";

type Proposal = {
  intended_meaning: string;
  provisional_gloss_sequence: string[];
  candidate_sign_ids: number[];
  spatial_references: unknown[];
  non_manual_markers: unknown[];
  facial_expression_requirements: unknown[];
  fingerspelling_candidates: string[];
  ambiguous_concepts: string[];
  alternative_interpretations: string[];
};
type Candidate = {
  entry_id: number;
  english_label: string;
  dataset: string;
  linguistic_match: string;
};
type ResearchDocument = {
  source: {
    source_english: string;
    start_ms: number | null;
    end_ms: number | null;
  };
  proposal: Proposal;
  dictionary_candidates: Candidate[];
  unsupported_terminology: { term: string; strategy: string; reason: string }[];
  knowledge_sources: {
    title: string;
    source_url: string;
    linguistic_status: string;
  }[];
  provenance: {
    provider: string;
    model_version: string | null;
    mode: string;
    performance: { elapsed_seconds: number } | null;
  };
  model_output_valid: boolean | null;
  provider_error: string | null;
};
type Draft = {
  id: string;
  revision: number;
  document: ResearchDocument;
  effective_review_status: string;
  approval_current: boolean;
  owner_id: number;
  assigned_reviewer_id: number | null;
  history?: {
    number: number;
    action: string;
    actor: string;
    notes: string;
    created_at: string;
  }[];
};
type Status = {
  actor_id: number;
  providers: Record<
    string,
    { available: boolean; models: string[]; error: string | null }
  >;
  qualified_reviewers: { id: number; name: string }[];
  terminology: {
    id: number;
    domain: string;
    term: string;
    definition: string;
    strategy: string;
    review_status: string;
  }[];
};
type Cue = {
  id: string;
  start_ms: number;
  end_ms: number;
  text: string;
  speaker: string | null;
};
const CHECKS = [
  "meaning",
  "grammar",
  "spatial_references",
  "non_manuals",
  "terminology",
  "sign_choices",
  "omissions",
];

export default function TranslationPlayground() {
  const [authenticated, setAuthenticated] = useState(false),
    [csrf, setCsrf] = useState("");
  const [status, setStatus] = useState<Status | null>(null),
    [notice, setNotice] = useState("Sign in to use private research records.");
  const [username, setUsername] = useState(""),
    [password, setPassword] = useState("");
  const [source, setSource] = useState(
    "The project baseline has changed after the risk review.",
  );
  const [previous, setPrevious] = useState(""),
    [following, setFollowing] = useState("");
  const [speaker, setSpeaker] = useState(""),
    [start, setStart] = useState(""),
    [end, setEnd] = useState("");
  const [provider, setProvider] = useState("manual"),
    [model, setModel] = useState(""),
    [mode, setMode] = useState("A");
  const [drafts, setDrafts] = useState<Draft[]>([]),
    [selected, setSelected] = useState<Draft | null>(null);
  const [proposal, setProposal] = useState(""),
    [notes, setNotes] = useState(""),
    [resolved, setResolved] = useState(false);
  const [checks, setChecks] = useState<Record<string, boolean>>({}),
    [reviewer, setReviewer] = useState("");
  const [busy, setBusy] = useState(false),
    [query, setQuery] = useState(""),
    [candidates, setCandidates] = useState<Candidate[]>([]);
  const [lectures, setLectures] = useState<{ id: string; title: string }[]>([]),
    [lecture, setLecture] = useState("");
  const [cues, setCues] = useState<Cue[]>([]),
    [cue, setCue] = useState("");
  const [segment] = useState(() => `manual-${Date.now()}`);

  async function request<T>(
    url: string,
    body?: unknown,
    method = "POST",
  ): Promise<T> {
    const response = await fetch(
      url,
      body === undefined
        ? { cache: "no-store" }
        : {
            method,
            headers: {
              "Content-Type": "application/json",
              "X-CSRFToken": csrf,
            },
            body: JSON.stringify(body),
          },
    );
    const data = await response.json();
    if (!response.ok)
      throw new Error(
        typeof data.error === "string"
          ? data.error
          : typeof data.detail === "string"
            ? data.detail
            : "Private research request failed",
      );
    return data as T;
  }
  async function refresh() {
    const [nextStatus, history, overview] = await Promise.all([
      request<Status>("/api/studio/translation/status/"),
      request<Draft[]>("/api/studio/translation/drafts/"),
      request<{ lectures: { id: string; title: string }[] }>(
        "/api/studio/overview/",
      ),
    ]);
    setStatus(nextStatus);
    setDrafts(history);
    setLectures(overview.lectures);
  }
  useEffect(() => {
    void fetch("/api/studio/session/")
      .then((r) => r.json())
      .then((s) => {
        setAuthenticated(s.authenticated);
        setCsrf(s.csrf_token);
        if (s.authenticated)
          void refresh()
            .then(() => setNotice("Showing actual private research records."))
            .catch((e) => setNotice(String(e)));
      })
      .catch(() => setNotice("Session unavailable."));
  }, []); // session is refreshed after login/logout
  useEffect(() => {
    setProposal(
      selected ? JSON.stringify(selected.document.proposal, null, 2) : "",
    );
    setNotes("");
    setResolved(false);
    setChecks({});
  }, [selected]);
  useEffect(() => {
    setCues([]);
    setCue("");
    if (lecture)
      void request<{ cues: Cue[] }>(`/api/studio/lectures/${lecture}/`)
        .then((d) => setCues(d.cues))
        .catch((e) => setNotice(String(e)));
  }, [lecture]);
  async function action(work: () => Promise<void>) {
    setBusy(true);
    setNotice("Working locally…");
    try {
      await work();
    } catch (e) {
      setNotice(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }
  async function open(id: string) {
    setSelected(await request<Draft>(`/api/studio/translation/drafts/${id}/`));
    setNotice("Private record loaded.");
  }
  function input() {
    return lecture
      ? { lecture_id: lecture, segment_id: cue }
      : {
          source: {
            segment_id: segment,
            source_english: source,
            speaker: speaker || null,
            start_ms: start === "" ? null : Number(start),
            end_ms: end === "" ? null : Number(end),
            previous_context: previous,
            following_context: following,
          },
        };
  }
  async function run(
    selectedProvider = provider,
    selectedModel = model,
    selectedMode = mode,
  ) {
    const result = await request<Draft>("/api/studio/translation/drafts/", {
      ...input(),
      provider: selectedProvider,
      model: selectedModel || null,
      mode: selectedMode,
    });
    setDrafts((current) => [
      result,
      ...current.filter((x) => x.id !== result.id),
    ]);
    setSelected(result);
    setNotice(
      result.document.provider_error ??
        "Private provisional draft saved; qualified BSL review required.",
    );
  }
  async function review(actionName: string) {
    if (!selected) return;
    const body: Record<string, unknown> = {
      revision: selected.revision,
      action: actionName,
      notes,
    };
    if (actionName === "assign") body.reviewer_id = Number(reviewer);
    else {
      body.proposal = JSON.parse(proposal);
      if (resolved) body.unsupported_terminology = [];
    }
    if (actionName === "approve")
      body.checklist = Object.fromEntries(
        CHECKS.map((k) => [k, checks[k] === true]),
      );
    const result = await request<Draft>(
      `/api/studio/translation/drafts/${selected.id}/`,
      body,
      "PATCH",
    );
    setSelected(result);
    setDrafts((current) => [
      result,
      ...current.filter((x) => x.id !== result.id),
    ]);
    setNotice(
      "Versioned review record saved. No animation or learner publication enabled.",
    );
  }
  const isReviewer =
    !!selected &&
    selected.assigned_reviewer_id === status?.actor_id &&
    selected.owner_id !== status?.actor_id;
  const models = status?.providers[provider]?.models ?? [];
  return (
    <main className="translation-page">
      <header>
        <h1>Translation Playground</h1>
        <p className="research-warning">
          EXPERIMENTAL TRANSLATION — NOT VALIDATED BSL
        </p>
        <p>
          Private local research for qualified review. English-label matches and
          model glosses do not establish BSL. Animation and learner publication
          remain disabled.
        </p>
        <a href="/studio">Back to Studio</a>
      </header>
      <p role="status" aria-live="polite">
        {notice}
      </p>
      {!authenticated ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void action(async () => {
              const result = await request<{
                authenticated: boolean;
                csrf_token: string;
              }>("/api/studio/login/", { username, password });
              setAuthenticated(result.authenticated);
              setCsrf(result.csrf_token);
              setPassword("");
              await refresh();
              setNotice("Signed in. Research remains private.");
            });
          }}
        >
          <label>
            Username
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
            />
          </label>
          <button disabled={busy}>Sign in</button>
        </form>
      ) : (
        <button
          disabled={busy}
          onClick={() =>
            void action(async () => {
              await request("/api/studio/logout/", {});
              const s = await request<{ csrf_token: string }>(
                "/api/studio/session/",
              );
              setCsrf(s.csrf_token);
              setAuthenticated(false);
              setStatus(null);
              setDrafts([]);
              setSelected(null);
              setCues([]);
              setLectures([]);
              setLecture("");
              setSource("");
              setPrevious("");
              setFollowing("");
              setSpeaker("");
              setStart("");
              setEnd("");
              setCandidates([]);
              setQuery("");
              setNotice("Signed out.");
            })
          }
        >
          Sign out
        </button>
      )}
      <section className="translation-grid">
        <article>
          <h2>English input and context</h2>
          <label>
            Source
            <select
              value={lecture}
              onChange={(e) => setLecture(e.target.value)}
            >
              <option value="">My English text</option>
              {lectures.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.title}
                </option>
              ))}
            </select>
          </label>
          {lecture ? (
            <>
              <label>
                Transcript segment
                <select value={cue} onChange={(e) => setCue(e.target.value)}>
                  <option value="">Select an original segment</option>
                  {cues.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.start_ms}–{c.end_ms}: {c.text}
                    </option>
                  ))}
                </select>
              </label>
              <p>{cues.find((c) => String(c.id) === cue)?.text}</p>
              <p>
                Original timestamps, speaker and adjacent context are loaded on
                the server.
              </p>
            </>
          ) : (
            <>
              <label>
                English text
                <textarea
                  value={source}
                  maxLength={4000}
                  onChange={(e) => setSource(e.target.value)}
                />
              </label>
              <label>
                Previous context
                <textarea
                  value={previous}
                  maxLength={4000}
                  onChange={(e) => setPrevious(e.target.value)}
                />
              </label>
              <label>
                Following context
                <textarea
                  value={following}
                  maxLength={4000}
                  onChange={(e) => setFollowing(e.target.value)}
                />
              </label>
              <label>
                Speaker (optional)
                <input
                  value={speaker}
                  onChange={(e) => setSpeaker(e.target.value)}
                />
              </label>
              <label>
                Original start, milliseconds (blank if untimed)
                <input
                  type="number"
                  value={start}
                  min="0"
                  onChange={(e) => setStart(e.target.value)}
                />
              </label>
              <label>
                Original end, milliseconds (blank if untimed)
                <input
                  type="number"
                  value={end}
                  min="0"
                  onChange={(e) => setEnd(e.target.value)}
                />
              </label>
            </>
          )}
          <label>
            Local provider
            <select
              value={provider}
              onChange={(e) => {
                setProvider(e.target.value);
                setModel(status?.providers[e.target.value]?.models[0] ?? "");
              }}
            >
              <option value="manual">Manual research record</option>
              <option value="llama_cpp">Local llama.cpp</option>
              <option value="ollama">Local Ollama</option>
            </select>
          </label>
          <label>
            Installed model
            <select value={model} onChange={(e) => setModel(e.target.value)}>
              <option value="">No model selected</option>
              {models.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </label>
          {provider !== "manual" && !status?.providers[provider]?.available && (
            <p>
              Local provider unavailable. No external fallback or model download
              is performed.
            </p>
          )}
          <label>
            Experiment condition
            <select value={mode} onChange={(e) => setMode(e.target.value)}>
              <option value="A">A · Basic structured prompt</option>
              <option value="B">B · Licensed grammar reference</option>
              <option value="C">C · RAG and available reviewed examples</option>
              <option value="D">D · English rule-assisted analysis</option>
            </select>
          </label>
          <button
            disabled={
              !authenticated ||
              !status ||
              busy ||
              (!!lecture && !cue) ||
              (provider !== "manual" &&
                (!model || !status?.providers[provider]?.available))
            }
            onClick={() => void action(() => run())}
          >
            Generate provisional research draft
          </button>
          <button
            disabled={!authenticated || busy || !model || provider === "manual"}
            onClick={() =>
              void action(async () => {
                for (const m of ["A", "B", "C", "D"])
                  await run(provider, model, m);
                setNotice(
                  "Four actual local conditions completed. No linguistic accuracy score is available.",
                );
              })
            }
          >
            Compare A/B/C/D
          </button>
          <button
            disabled={
              !authenticated || busy || !models.length || provider === "manual"
            }
            onClick={() =>
              void action(async () => {
                for (const m of models) await run(provider, m, mode);
                setNotice(
                  `${models.length} installed model(s) evaluated. Reference translations remain pending.`,
                );
              })
            }
          >
            Compare installed models
          </button>
        </article>
        <article>
          <h2>History and comparison</h2>
          <button
            disabled={!authenticated || busy}
            onClick={() =>
              void action(async () => {
                await refresh();
                setNotice("Actual private records refreshed.");
              })
            }
          >
            Refresh my records
          </button>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Record</th>
                  <th>Provider/model</th>
                  <th>Mode</th>
                  <th>Original model JSON</th>
                  <th>Seconds</th>
                  <th>Review</th>
                </tr>
              </thead>
              <tbody>
                {drafts.map((d) => (
                  <tr key={d.id}>
                    <td>
                      <button onClick={() => void action(() => open(d.id))}>
                        {d.id.slice(0, 8)}
                      </button>
                    </td>
                    <td>
                      {d.document.provenance.provider} /{" "}
                      {d.document.provenance.model_version ?? "none"}
                    </td>
                    <td>{d.document.provenance.mode}</td>
                    <td>
                      {d.document.model_output_valid === null
                        ? "not generated"
                        : String(d.document.model_output_valid)}
                    </td>
                    <td>
                      {d.document.provenance.performance?.elapsed_seconds?.toFixed(
                        2,
                      ) ?? "—"}
                    </td>
                    <td>{d.effective_review_status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            Compare identical source/context across records. Schema validity and
            elapsed time are technical measures.
          </p>
        </article>
      </section>
      {selected && (
        <section className="translation-grid">
          <article>
            <h2>Provisional result</h2>
            <p>{selected.document.source.source_english}</p>
            <p>
              Review: <strong>{selected.effective_review_status}</strong> ·
              revision {selected.revision}
            </p>
            {selected.document.provider_error && (
              <p role="alert">{selected.document.provider_error}</p>
            )}
            <p>
              {selected.document.proposal.provisional_gloss_sequence.join(
                " ",
              ) || "Gloss unresolved; no translation invented."}
            </p>
            <h3>Unsupported or specialist terminology</h3>
            <ul>
              {selected.document.unsupported_terminology.map((t, i) => (
                <li key={i}>
                  <mark>{t.term}</mark> · {t.strategy} · {t.reason}
                </li>
              ))}
            </ul>
            <h3>Knowledge provenance</h3>
            <ul>
              {selected.document.knowledge_sources.map((k, i) => (
                <li key={i}>
                  <a href={k.source_url}>{k.title}</a> · {k.linguistic_status}
                </li>
              ))}
            </ul>
            <details>
              <summary>Structured research JSON</summary>
              <pre>{JSON.stringify(selected.document, null, 2)}</pre>
            </details>
            <p>
              <a
                href={`/api/studio/translation/drafts/${selected.id}/export/json/`}
              >
                Private JSON export
              </a>{" "}
              ·{" "}
              <a
                href={`/api/studio/translation/drafts/${selected.id}/export/csv/`}
              >
                Private CSV export
              </a>
            </p>
            <h3>Dictionary candidate lookup</h3>
            <label>
              English label query
              <input value={query} onChange={(e) => setQuery(e.target.value)} />
            </label>
            <button
              disabled={busy}
              onClick={() =>
                void action(async () => {
                  setCandidates(
                    await request<Candidate[]>(
                      `/api/studio/translation/dictionary/?q=${encodeURIComponent(query)}`,
                    ),
                  );
                  setNotice("Actual authorised dictionary candidates loaded.");
                })
              }
            >
              Look up actual candidates
            </button>
            <ul>
              {candidates.map((c) => (
                <li key={c.entry_id}>
                  {c.english_label} · {c.dataset} #{c.entry_id} · unverified
                  lexical candidate{" "}
                  <button
                    onClick={() => {
                      try {
                        const p = JSON.parse(proposal) as Proposal;
                        p.candidate_sign_ids = [
                          ...new Set([...p.candidate_sign_ids, c.entry_id]),
                        ];
                        setProposal(JSON.stringify(p, null, 2));
                      } catch {
                        setNotice(
                          "Correct the JSON before selecting a candidate.",
                        );
                      }
                    }}
                  >
                    Propose selection
                  </button>
                </li>
              ))}
            </ul>
          </article>
          <article>
            <h2>Versioned human review</h2>
            <label>
              Proposed correction JSON
              <textarea
                className="json-editor"
                value={proposal}
                onChange={(e) => setProposal(e.target.value)}
              />
            </label>
            <label>
              Review/correction notes
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
            </label>
            <label>
              <input
                type="checkbox"
                checked={resolved}
                onChange={(e) => setResolved(e.target.checked)}
              />
              Propose that terminology is resolved; independent qualified review
              still required
            </label>
            <button
              disabled={busy}
              onClick={() => void action(() => review("correct"))}
            >
              Save correction as new revision
            </button>
            {selected.owner_id === status?.actor_id && (
              <>
                <label>
                  Independent qualified reviewer
                  <select
                    value={reviewer}
                    onChange={(e) => setReviewer(e.target.value)}
                  >
                    <option value="">Select verified reviewer</option>
                    {status?.qualified_reviewers
                      .filter((r) => r.id !== status.actor_id)
                      .map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.name}
                        </option>
                      ))}
                  </select>
                </label>
                <button
                  disabled={busy || !reviewer}
                  onClick={() => void action(() => review("assign"))}
                >
                  Assign reviewer
                </button>
              </>
            )}
            {!status?.qualified_reviewers.length && (
              <p>
                No active verified BSL reviewers are configured. Corrections can
                be saved; qualified approval remains pending.
              </p>
            )}
            {isReviewer && (
              <>
                <fieldset>
                  <legend>Qualified review dimensions</legend>
                  {CHECKS.map((k) => (
                    <label key={k}>
                      <input
                        type="checkbox"
                        checked={checks[k] ?? false}
                        onChange={(e) =>
                          setChecks((s) => ({ ...s, [k]: e.target.checked }))
                        }
                      />
                      {k.replaceAll("_", " ")}
                    </label>
                  ))}
                </fieldset>
                <button
                  disabled={
                    busy || !notes.trim() || !CHECKS.every((k) => checks[k])
                  }
                  onClick={() => void action(() => review("approve"))}
                >
                  Approve this private representation
                </button>
                <button
                  disabled={busy || !notes.trim()}
                  onClick={() => void action(() => review("reject"))}
                >
                  Reject with reason
                </button>
              </>
            )}
            <h3>Correction history</h3>
            <ol>
              {selected.history?.map((r) => (
                <li key={r.number}>
                  Revision {r.number}: {r.action} · {r.actor} · {r.created_at}
                  <p>{r.notes}</p>
                </li>
              ))}
            </ol>
          </article>
        </section>
      )}
      <details>
        <summary>
          Academic terminology registry ({status?.terminology.length ?? 0})
        </summary>
        <table>
          <thead>
            <tr>
              <th>Domain</th>
              <th>Term</th>
              <th>English meaning</th>
              <th>BSL handling</th>
            </tr>
          </thead>
          <tbody>
            {status?.terminology.map((t) => (
              <tr key={t.id}>
                <td>{t.domain}</td>
                <td>{t.term}</td>
                <td>{t.definition}</td>
                <td>
                  {t.strategy} · {t.review_status}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </main>
  );
}
