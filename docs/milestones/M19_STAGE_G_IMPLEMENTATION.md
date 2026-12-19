# M19 Stage G — preview and evaluation

## Implementation

The authenticated visual direction service feeds `/visual-preview`, linked
from the typography catalogue. The preview displays selected and alternative
directions, semantic colours, M18 scale values, responsive grid specifications,
linked composition and spacing when available, art treatment, component
patterns, checks, evidence and limitations. Domain inspection and viewport
selection operate on the returned contract. The schematic uses generic fonts
and an explicitly labelled image placeholder. No assets are downloaded.

The Next session and proxy routes share a narrow loopback origin check because
Next normalizes IPv4 loopback URLs to localhost. Browser requests must still
match the actual loopback host and protocol. A foreign origin is rejected.

## Evaluation

`backend/tests/fixtures/visual_benchmark.v1.json` contains eight fictional
briefs. `backend/tests/visual_benchmark.py` builds a disposable, synthetic,
human-attestation-shaped test catalogue in memory and evaluates it twice in
the tests. No fixture is production knowledge. The report measures structured
context matches, coherence conflicts, evidence coverage, explanation checks,
declared feasibility, responsive steps, text contrast, knowledge outcomes and
unmeasured performance. It compares semantic signatures for palette, type,
layout, art treatment, components and the combined direction. It does not
assign an aggregate quality score.

Human reviewers should assess contextual suitability, visual coherence and
appropriate diversity independently. For each brief, inspect the rationale
and alternatives, record supporting evidence, identify tensions and note
whether the differences serve the audience. Rendering, interaction behavior,
keyboard access, zoom and page performance require implementation-level review.
Contrast checks cover declared colour pairs only.

Run the benchmark from `backend` with
`.venv/Scripts/python.exe -B tests/visual_benchmark.py`. The browser check
requires Edge, the backend virtual environment and a production frontend build.
Run `node tests/visual-preview.verify.cjs` from `frontend`. Set
`M19_NEXT_DIST_DIR` to the same output directory for build and verification
when the default directory is locked. `M19_EDGE_PATH` can override the Edge
executable. The runner starts loopback-only services with disposable data.

## Verification

Four focused evaluation tests and all 234 backend tests passed. TypeScript
typecheck and production build passed. The isolated build used
`.next/m19-verification` after Windows reported a locked generated directory.
Next emitted a security advisory during the build; its retry succeeded.
Dependency upgrades remain outside this milestone.

Edge verified populated desktop (1440px), tablet (768px) and mobile (390px)
previews, with two, two and one grid columns respectively and no page overflow.
Both localhost and IPv4 loopback authenticated successfully. Foreign and
cross-loopback origins were rejected. The M18 preview route rendered. Screenshots of the
synthetic preview are in `M19_visual_verification/`.

Two independently constructed benchmark catalogues produced identical JSON.
All eight briefs received recommendations. Distinct semantic signatures
numbered three palettes, two typography systems, three layouts, three art
treatments, one component pattern and four combined directions. Empty and
pending knowledge, forbidden colours, missing capabilities and unverified
assets produced explicit non-recommendation outcomes. These results describe
the synthetic catalogue and do not establish production design quality.
