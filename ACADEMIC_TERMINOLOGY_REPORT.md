# Academic terminology registry — Phase 4.0

Seeded **40 original English definitions**, five in each of eight domains. They explain the
source vocabulary; none is an authoritative BSL translation. Every entry starts with
`human_translation`, `needs_qualified_bsl_review`, empty approved sign IDs and null BSL provenance.
The seed is idempotent and preserves later operator handling requests and definitions.

| Domain | Terms |
|---|---|
| Project Controls | baseline, variance, forecast, change control, control account |
| Project Management | scope, stakeholder, milestone, deliverable, work package |
| Risk Management | risk register, risk appetite, mitigation, contingency, residual risk |
| Cost Management | cost baseline, actual cost, direct cost, indirect cost, cost estimate |
| Earned Value Management | planned value, earned value, cost performance index, schedule performance index, estimate at completion |
| Scheduling | critical path, float, dependency, lead time, resource levelling |
| Marketing | market segmentation, positioning, conversion rate, brand equity, target market |
| Business Management | cash flow, working capital, value proposition, governance, competitive advantage |

The source of truth is `studio.translation.data.TERMS`, seeded with `python manage.py prepare_phase40`.
The authenticated Playground displays actual database definitions, strategies and pending state.
English phrase matches are highlighted in drafts. Other English content words without an exact
permitted label candidate are also flagged, separately from specialist terms. This is a conservative
English coverage heuristic, not semantic sign disambiguation: a homonym, inflection or multiword
concept may still need review even when an English label exists. Numbers and time/negation tokens
are preserved in the source and English analysis.

## Handling requests and decisions

The registry supports `existing_sign`, `contextual_explanation`, `fingerspelling`, `specialist_sign`
and `human_translation`. A handling request never creates a sign or establishes that fingerspelling
is the correct BSL choice. An active staff operator can append a reasoned, timestamped request:

```powershell
docker compose exec -T backend python manage.py flag_academic_term `
  scheduling-float --strategy contextual_explanation --actor YOUR_STAFF_USERNAME `
  --notes "Scheduling sense; ask an independent specialist reviewer for a contextual explanation."
```

This clears approved IDs and retains pending review. No speculative specialist sign was inserted
into the catalogue or automatically retrieved as an approved example. The command requires an
existing active staff account; example names are placeholders, not seeded credentials.

In a private draft, owner/assigned reviewer can correct the bounded proposal and select actual
permitted dictionary IDs. Resolving the unsupported list is an explicit correction request; only
an independent qualified reviewer can approve the current representation after checking meaning,
grammar, spatial/non-manual information, terminology, sign choices and omissions. Full source,
model output and correction history remain available. A reviewed representation still cannot
animate without separately reviewed and permitted motion bindings.

Current qualified specialist decisions: **0**. Approved specialist BSL signs: **0**. Automatic
training examples generated: **0**. Human terminology acceptance remains pending.
