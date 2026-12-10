import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import TranslationPlayground from "./TranslationPlayground";

const proposal = {
  intended_meaning: "Original English meaning",
  provisional_gloss_sequence: [],
  candidate_sign_ids: [],
  spatial_references: [],
  non_manual_markers: [],
  facial_expression_requirements: [],
  fingerspelling_candidates: [],
  ambiguous_concepts: [],
  alternative_interpretations: [],
};
const draft = {
  id: "test-draft",
  revision: 1,
  owner_id: 1,
  assigned_reviewer_id: null,
  effective_review_status: "needs_qualified_bsl_review",
  approval_current: false,
  document: {
    source: {
      source_english: "The project is delayed.",
      start_ms: null,
      end_ms: null,
    },
    proposal,
    dictionary_candidates: [],
    unsupported_terminology: [
      {
        term: "project baseline",
        strategy: "human_translation",
        reason: "specialist review required",
      },
    ],
    knowledge_sources: [],
    model_output_valid: true,
    provider_error: null,
    provenance: {
      provider: "llama_cpp",
      model_version: "local-test",
      mode: "C",
      performance: { elapsed_seconds: 2.5 },
    },
  },
  history: [
    {
      number: 1,
      action: "generate",
      actor: "owner",
      notes: "",
      created_at: "test time",
    },
  ],
};

function setup(authenticated = true, available = true) {
  const fetcher = vi.fn(async (url: string, options?: RequestInit) => {
    let data: unknown;
    if (url.includes("/session/"))
      data = { authenticated, csrf_token: "test-csrf" };
    else if (url.includes("/status/"))
      data = {
        actor_id: 1,
        qualified_reviewers: [],
        terminology: [],
        providers: {
          manual: { available: true, models: [], error: null },
          llama_cpp: {
            available,
            models: available ? ["local-test"] : [],
            error: available ? null : "unavailable",
          },
          ollama: { available: false, models: [], error: "unavailable" },
        },
      };
    else if (url.includes("/overview/")) data = { lectures: [] };
    else if (url.includes("/dictionary/"))
      data = [
        {
          entry_id: 9,
          english_label: "risk",
          dataset: "real-api-fixture",
          linguistic_match: "unverified_english_label_candidate",
        },
      ];
    else if (options?.method === "PATCH")
      data = {
        ...draft,
        revision: 2,
        history: [
          ...draft.history,
          {
            number: 2,
            action: "correct",
            actor: "owner",
            notes: "Correction proposal only",
            created_at: "test time",
          },
        ],
      };
    else if (options?.method === "POST") data = draft;
    else data = [];
    return { ok: true, json: async () => data };
  });
  vi.stubGlobal("fetch", fetcher);
  render(<TranslationPlayground />);
  return fetcher;
}

it("requires a private session and never offers learner publication or animation", async () => {
  setup(false);
  expect(
    await screen.findByText("EXPERIMENTAL TRANSLATION — NOT VALIDATED BSL"),
  ).toBeVisible();
  expect(
    screen.getByRole("button", { name: "Generate provisional research draft" }),
  ).toBeDisabled();
  expect(
    screen.queryByRole("button", { name: /approve|animate|publish/i }),
  ).not.toBeInTheDocument();
});

it("submits the selected installed model, immutable context and nullable original timing", async () => {
  const fetcher = setup();
  await screen.findByRole("button", { name: "Sign out" });
  await waitFor(() =>
    expect(
      screen.getByRole("button", {
        name: "Generate provisional research draft",
      }),
    ).toBeEnabled(),
  );
  fireEvent.change(screen.getByLabelText("Local provider"), {
    target: { value: "llama_cpp" },
  });
  fireEvent.change(screen.getByLabelText("Experiment condition"), {
    target: { value: "C" },
  });
  fireEvent.change(screen.getByLabelText("Previous context"), {
    target: { value: "Original adjacent context" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Generate provisional research draft" }),
  );
  expect(await screen.findByText("project baseline")).toBeVisible();
  const call = fetcher.mock.calls.find(([, o]) => o?.method === "POST");
  expect(JSON.parse(String(call?.[1]?.body))).toMatchObject({
    provider: "llama_cpp",
    model: "local-test",
    mode: "C",
    source: {
      start_ms: null,
      end_ms: null,
      previous_context: "Original adjacent context",
    },
  });
  expect(
    screen.getByRole("link", { name: "Private JSON export" }),
  ).toHaveAttribute(
    "href",
    "/api/studio/translation/drafts/test-draft/export/json/",
  );
  expect(screen.getByText(/Revision 1: generate/)).toBeVisible();
  expect(
    screen.queryByRole("button", {
      name: "Approve this private representation",
    }),
  ).not.toBeInTheDocument();
});

it("saves a versioned correction and adds only actual dictionary candidate IDs", async () => {
  const fetcher = setup();
  await screen.findByRole("button", { name: "Sign out" });
  await waitFor(() =>
    expect(
      screen.getByRole("button", {
        name: "Generate provisional research draft",
      }),
    ).toBeEnabled(),
  );
  fireEvent.click(
    screen.getByRole("button", { name: "Generate provisional research draft" }),
  );
  await screen.findByLabelText("Proposed correction JSON");
  fireEvent.change(screen.getByLabelText("English label query"), {
    target: { value: "risk" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Look up actual candidates" }),
  );
  fireEvent.click(
    await screen.findByRole("button", { name: "Propose selection" }),
  );
  fireEvent.change(screen.getByLabelText("Review/correction notes"), {
    target: { value: "Correction proposal only" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Save correction as new revision" }),
  );
  await screen.findByText(/Revision 2: correct/);
  const call = fetcher.mock.calls.find(([, o]) => o?.method === "PATCH");
  expect(JSON.parse(String(call?.[1]?.body))).toMatchObject({
    revision: 1,
    action: "correct",
    notes: "Correction proposal only",
    proposal: { candidate_sign_ids: [9] },
  });
});

it("blocks generation when an actual local provider is unavailable", async () => {
  setup(true, false);
  await screen.findByRole("button", { name: "Sign out" });
  fireEvent.change(screen.getByLabelText("Local provider"), {
    target: { value: "llama_cpp" },
  });
  expect(await screen.findByText(/Local provider unavailable/)).toBeVisible();
  expect(
    screen.getByRole("button", { name: "Generate provisional research draft" }),
  ).toBeDisabled();
});
