"""Evidence classes shared by API validation and trusted retrieval gates."""

EVIDENCE_CLASSIFICATIONS = (
    "standard_or_regulation",
    "technical_fact",
    "research_finding",
    "design_pattern",
    "case_observation",
    "expert_recommendation",
    "hypothesis",
)
TRUSTED_EVIDENCE_CLASSIFICATIONS = tuple(
    classification for classification in EVIDENCE_CLASSIFICATIONS if classification != "hypothesis"
)
