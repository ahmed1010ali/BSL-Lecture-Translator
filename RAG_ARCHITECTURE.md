# Licensed local retrieval — Phase 4.0

`studio.translation.retrieval` reuses the actual PostgreSQL catalogue and existing per-use rights
checks. It separates English dictionary labels from linguistic reference text and independently
reviewed sentence examples. Public availability does not confer permission to import a resource.

## Actual contents

One short attributed grammar research paraphrase was imported from Hodge, Winter, Schembri and
Cormier (2025), [BSL signers combine different semiotic strategies to negate clauses](https://www.research.ed.ac.uk/en/publications/bsl-signers-combine-different-semiotic-strategies-to-negate-claus/).
The institutional record links [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The source and licence HTML are saved privately with measured SHA-256/length/date receipts in
`provenance/phase40-linguistic-evidence.json`. The import verifies those bytes before adding the
project-authored paraphrase, attribution, adaptation notice and source DOI. It imports no BSL
Corpus recordings, participants, sentence annotations or model training data.

The new `linguistic` licence scope is independent of `metadata`, original video, motion and avatar
rights. Only audited article-text storage, research and derivative-text uses are allowed here.
Other use decisions remain unknown; this conservative registry is not a claim that CC BY itself
prohibits those other uses. No original-media permission was changed.

Actual independently approved translation examples, reviewer corrections usable for retrieval,
specialist BSL terms and reviewed contextual variants: **zero**. The 40 original English terms
are a pending terminology registry, not an approved BSL knowledge base. Dictionary candidate
retrieval uses the previously permitted BSLDict metadata; it neither opens videos nor supplies
validated sentence translations. Each result includes the real catalogue ID, upstream ID,
dataset revision, licence and attribution, explicitly `motion_authorised: false`.

The measured catalogue has 9,292 `bfi` metadata rows: 9,283 BSLDict entries and nine BSL Corpus
session references. Session references are not isolated signs and are excluded from lexical
candidate retrieval. Only recognised dictionary/custom lexical providers with live permitted
metadata rights are eligible. An unrelated `bfi` row cannot become a sign by sharing a label.

## Retrieval and permissions

`LinguisticResource` supports grammar, example, terminology, correction and variant resources.
It records owner/shared state, source URL/provenance, text hash, licence and optional reviewed
revision. Every text read requires audited source provenance plus allowed storage, research and
derivative use in the `linguistic` scope. Unknown, withdrawn, changed or wrong-scope resources
are excluded or denied. Private resources are visible only to their owner. Example/correction/
terminology/variant retrieval additionally requires a current independently approved revision
owned by the caller; changing that revision or revoking qualification invalidates retrieval.
Merely saving a correction never adds it to RAG or training.
For approved-pair resources, text must exactly match `reviewed_resource_text(revision)` (canonical
JSON of the approved source and proposal), fit the 1,800-character retrieval budget and retain
all underlying transcript/dictionary/knowledge permissions. Unrelated additions, lossy truncation,
cyclic/excessive dependencies and synthetic workflow qualifications are rejected. Operator curation
must establish the resource's own linguistic-text rights as well as the review link; there is no
automatic promotion command that invents these permissions.

Guidance condition B uses permitted grammar references. Condition C uses PostgreSQL English
full-text ranking of titles/text with sanitised OR terms; English negation adds the search term
`negation`. At most four permitted text resources and 40 dictionary candidates enter a prompt.
SQLite lexical search exists only for independent unit tests. RAG relevance is heuristic and
can miss useful references; one article is not a general BSL grammar library. Full source/licence
snapshots are retained in records while compact dictionary IDs/labels enter the model context.

The PostgreSQL migration creates a real nullable **`vector(384)`** column using the already pinned
pgvector package. Optional cosine-distance retrieval accepts a finite nonzero 384-vector from a
named, separately audited embedding model, applies ownership and rights gates and rejects SQLite.
**No semantic embedding model is installed and no corpus embeddings were generated.** Default
retrieval is full-text/lexical. The actual integration probe uses temporary synthetic orthogonal
vectors to check PostgreSQL storage/distance, and drops its table; it is not evidence of semantic
quality. An index/embedding pipeline should be chosen only when an authorised collection and a
compatible reviewed model justify it.

Permissions and hashes are checked again after generation and before private read/export.
Retrieved material is quoted untrusted data, never an instruction to approve, fetch media or
animate. Do not import copyrighted textbooks, scraped signing videos or unrestricted pickle.
The reproducible text import and seed commands are in [README](README.md#phase-40-local-translation-research).
