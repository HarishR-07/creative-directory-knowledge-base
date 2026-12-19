# M21 knowledge and retrieval

The shared visual selector now normalizes a small, explicit set of industry aliases and ranks eligible candidates using bounded weights for category, purpose, audience, personality, content, conversion, density and complexity. Category and purpose remain eligibility gates when both sides specify them. Unknown dimensions remain visible in score parts. Stable record IDs break ties.

Legacy keyword search orders matching items before applying its candidate limit. Reciprocal-rank fusion remains unchanged. The spatial 2D path now applies the same source, rights, context and capability gates as the 3D path, with only the interactive renderer treated as optional for the alternative. Missing spatial knowledge returns a labelled 2D suggestion with an insufficient status.

Focused tests cover aliases, bounded scoring, retrieval and spatial fallbacks. Full regression results are in the final report. This ranking has not been validated against a representative approved corpus.
