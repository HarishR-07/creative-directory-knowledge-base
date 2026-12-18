"""Transparent suitability scores for already eligible Stage C candidates."""
from typing import Annotated, Literal

from pydantic import Field

from app.typography_intelligence.catalogue import RetrievedRecord
from app.typography_intelligence.contracts import Contract
from app.typography_intelligence.eligibility import Eligibility, RoleNeed
from app.typography_intelligence.policy import EvidenceClass
from app.typography_schemas import FontFamilyPayload, PairingPayload, RolePayload, SystemPayload

Points = Annotated[int, Field(strict=True, ge=0, le=100)]


class ScoringPolicy(Contract):
    version: str = "typography-scoring.v1"
    role: Points = 30
    generic_role_fraction: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 0.75
    purpose: Points = 18
    audience: Points = 8
    personality: Points = 12
    visual: Points = 10
    preference: Points = 8
    approved_pair: Points = 12
    contrast: Points = 5
    pair_context: Points = 8
    # Explicit design heuristics, never assertions about reader performance.
    audience_usage: dict[str, list[str]] = Field(default_factory=lambda: {
        "developers": ["code"], "readers": ["body-text"], "interface users": ["interface"],
    }, max_length=50)


class ScorePart(Contract):
    dimension: str
    classification: Literal["design_heuristic"] = "design_heuristic"
    points: float
    maximum: int
    reason: str
    evidence_ids: list[str]


class CandidateScore(Contract):
    total: float
    parts: list[ScorePart]
    missing: list[str]


class RankedCandidate(Contract):
    eligibility: Eligibility
    score: CandidateScore
    comparison: str = ""


def normalize(value):
    import re
    import unicodedata
    return re.sub(r"[\s_\-]+", "-", unicodedata.normalize("NFKC", value).casefold().strip())


def field_evidence(record: RetrievedRecord, path):
    return [e for e in record.evidence if e.claim_path and
            (path == e.claim_path or path.startswith(e.claim_path + ".")) and
            e.classification in {EvidenceClass.VERIFIED_FACT, EvidenceClass.APPROVED_KNOWLEDGE,
                                 EvidenceClass.CONTEXTUAL_JUDGMENT}]


def _signals(family):
    payload = family.payload
    assert isinstance(payload, FontFamilyPayload)
    signals = []
    for field, values in (("intended_usage", payload.intended_usage), ("classifications", payload.classifications)):
        for index, value in enumerate(values):
            evidence = field_evidence(family, f"{field}.{index}")
            if evidence:
                signals.append((normalize(value), field, evidence))
    for index, c in enumerate(payload.characteristics):
        evidence = field_evidence(family, f"characteristics.{index}")
        if evidence and c.basis != "hypothesis":
            signals.append((normalize(c.value), c.dimension, evidence))
    return signals


def role_evidence_for(family, need, role_records):
    signals = _signals(family)
    role_codes = ({"headings", "display", "heading", need.role} if need.role != "body"
                  else {"body", "body-text"})
    role_evidence = [e for value, field, evidence in signals if field == "intended_usage" and value in role_codes
                     for e in evidence]
    for record in role_records:
        p = record.payload
        if isinstance(p, PairingPayload):
            members = [("primary", p.primary), ("secondary", p.secondary),
                       *((f"additional.{i}", member) for i, member in enumerate(p.additional))]
            for path, member in members:
                if member.family_id == family.reference.record_id and need.role in member.roles:
                    role_evidence.extend(field_evidence(record, path + ".roles"))
            continue
        styles = [p.style] if isinstance(p, RolePayload) else p.roles if isinstance(p, SystemPayload) else []
        for i, style in enumerate(styles):
            if style.family_id == family.reference.record_id and style.role == need.role:
                role_evidence.extend(field_evidence(record, "style" if isinstance(p, RolePayload) else f"roles.{i}"))
    return role_evidence


def score_candidate(family, eligibility: Eligibility, need: RoleNeed, request, role_records, policy):
    if eligibility.outcome != "eligible":
        raise ValueError("Only eligible candidates can be scored")
    signals = _signals(family)
    role_evidence = role_evidence_for(family, need, role_records)
    parts, missing = [], []

    def add(name, maximum, fraction, reason, evidence=()):
        parts.append(ScorePart(dimension=name, points=round(maximum * fraction, 4), maximum=maximum,
            reason=reason, evidence_ids=sorted({e.id for e in evidence})))

    direct_role = any(e.record_kind in {"role", "system", "pairing"} for e in role_evidence)
    direct_role = direct_role or any(value == need.role and field == "intended_usage" and evidence
                                    for value, field, evidence in signals)
    role_fraction = 1 if direct_role else policy.generic_role_fraction if role_evidence else 0
    add("role", policy.role, role_fraction, "Direct recorded role intent" if direct_role else
        "Generic usage-to-role heuristic" if role_evidence else "Role intent unavailable", role_evidence)
    if not role_evidence:
        missing.append("role intent")
    for name, maximum, values, fields in (
        ("purpose", policy.purpose, [v for v in (request.organization_type, request.website_purpose) if v],
         {"intended_usage"}),
        ("personality", policy.personality, request.brand_personality, {"personality", "formality"}),
        ("visual", policy.visual, [request.visual_direction] if request.visual_direction else [],
         {"construction", "contrast", "proportions", "distinctiveness", "classification", "classifications"}),
    ):
        tokens = {normalize(v) for v in values}
        matches = [(value, evidence) for value, field, evidence in signals if field in fields and value in tokens]
        matched = {v for v, _ in matches}
        if not tokens:
            missing.append(name + " request context")
        elif not any(field in fields for _, field, _ in signals):
            missing.append(name + " catalogue evidence")
        add(name, maximum, len(matched) / len(tokens) if tokens else 0,
            "Exact structured matches: " + ", ".join(sorted(matched)) if matched else "No supported exact match",
            [e for _, evidence in matches for e in evidence])
    audience = {normalize(v) for v in request.audience}
    mapping = {normalize(k): {normalize(v) for v in values} for k, values in policy.audience_usage.items()}
    usage = {value: evidence for value, field, evidence in signals if field == "intended_usage"}
    matched_audience = {a for a in audience if mapping.get(a, set()) & usage.keys()}
    audience_proof = [e for a in sorted(matched_audience) for u in sorted(mapping[a] & usage.keys()) for e in usage[u]]
    if not audience or audience - matched_audience:
        missing.append("audience context or applicable policy heuristic")
    add("audience", policy.audience, len(matched_audience) / len(audience) if audience else 0,
        "Audience-to-usage design heuristic: " + ", ".join(sorted(matched_audience))
        if matched_audience else "No applicable audience-to-usage heuristic", audience_proof)
    preferred = family.reference.record_id in request.preferred_families
    add("preference", policy.preference, preferred, "Explicit family preference" if preferred else "No explicit preference")
    return CandidateScore(total=round(sum(p.points for p in parts), 4), parts=parts, missing=sorted(missing))


def comparison(current, neighbor, direction):
    if neighbor is None:
        return "No adjacent candidate."
    a = {p.dimension: p.points for p in current.parts}
    b = {p.dimension: p.points for p in neighbor.parts}
    differences = [f"{k} {a[k] - b[k]:+g}" for k in a if a[k] != b[k]]
    if current.total == neighbor.total:
        return "Equal total score; stable catalogue identity breaks the tie."
    if not differences:
        return "Equal score; stable catalogue identity breaks the tie."
    return f"Compared with {direction}: " + ", ".join(differences) + "."
