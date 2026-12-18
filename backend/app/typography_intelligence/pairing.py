"""Evaluate recorded pairings and explicitly labelled heuristic combinations."""
from hashlib import sha256
from typing import Literal

from app.typography_intelligence.contracts import Contract, EvidenceItem
from app.typography_intelligence.eligibility import Eligibility, _capability
from app.typography_intelligence.ranking import (
    CandidateScore, RankedCandidate, ScorePart, field_evidence, normalize,
)
from app.typography_schemas import PairingPayload


class PairEvaluation(Contract):
    id: str
    origin: Literal["approved_record", "generated_heuristic"]
    pairing_record_id: str | None
    judgment_basis: Literal["editorial_judgment", "published_research", "system_heuristic"]
    recorded_rationale: str | None
    recorded_contrast: list[str]
    heading_family_id: str
    heading_asset_key: str
    body_family_id: str
    body_asset_key: str
    eligibility: Literal["eligible"] = "eligible"
    heading_eligibility: Eligibility
    body_eligibility: Eligibility
    heading_score: CandidateScore
    body_score: CandidateScore
    reasons: list[str]
    score: CandidateScore
    evidence: list[EvidenceItem]
    comparison: str = ""
    limitations: list[str]


def evaluate_pairs(headings: list[RankedCandidate], bodies: list[RankedCandidate],
                   families, pair_records, request, options, policy):
    def by_family(candidates):
        chosen = {}
        for c in sorted(candidates, key=lambda c: (-c.score.total, c.eligibility.family_id, c.eligibility.asset_key)):
            chosen.setdefault(c.eligibility.family_id, []).append(c)
        return chosen

    heads, texts = by_family(headings), by_family(bodies)
    coverage_cache = {}

    def coverage(record, key):
        identity = (record.reference.record_id, key)
        if identity not in coverage_cache:
            index, asset = next((i, a) for i, a in enumerate(record.payload.assets) if a.key == key)
            proofs = {}
            for i, entry in enumerate(asset.coverage):
                if entry.coverage == "documented":
                    proof = _capability(record, asset, index, "coverage", set(entry.source_keys),
                                        f"assets.{index}.coverage.{i}")
                    if proof:
                        proofs.setdefault(entry.script, proof)
            coverage_cache[identity] = proofs
        return coverage_cache[identity]
    explicit = {}
    for record in sorted(pair_records, key=lambda r: r.reference.record_id):
        p = record.payload
        if not isinstance(p, PairingPayload):
            continue
        members = [p.primary, p.secondary, *p.additional]
        for h in members:
            for b in members:
                if h.family_id != b.family_id and h.family_id in heads and b.family_id in texts and (
                    options.heading.role in h.roles and options.body.role in b.roles):
                    explicit.setdefault((h.family_id, b.family_id), record)
    results = []
    for h_id, head_files in heads.items():
        for b_id, body_files in texts.items():
            if h_id == b_id:
                continue
            hf, bf = families[h_id], families[b_id]
            compatible = None
            for head in head_files:
                for body in body_files:
                    hc = coverage(hf, head.eligibility.asset_key)
                    bc = coverage(bf, body.eligibility.asset_key)
                    shared = sorted(hc.keys() & bc.keys())
                    if shared:
                        compatible = (head, body, hc, bc, shared)
                        break
                if compatible:
                    break
            if not compatible:
                continue
            head, body, hc, bc, shared = compatible
            pair = explicit.get((h_id, b_id))
            if pair:
                proof = field_evidence(pair, "compatibility_rationale")
                if not proof:
                    continue
            else:
                # A generated combination needs evidenced role intent and contrast.
                if not head.score.parts[0].evidence_ids or not body.score.parts[0].evidence_ids:
                    continue
                proof = []
            hp, bp = hf.payload, bf.payload
            coverage_proof = {e.id: e for script in shared for e in (hc[script], bc[script])}
            h_classes, b_classes = set(hp.classifications), set(bp.classifications)
            contrast_evidence = []
            if h_classes and b_classes and not h_classes & b_classes:
                he, be = [[e for i, _ in enumerate(record.payload.classifications)
                           for e in field_evidence(record, f"classifications.{i}")] for record in (hf, bf)]
                if he and be:
                    contrast_evidence.extend([*he, *be])
            for dimension in ("contrast", "construction", "proportions"):
                def values(record):
                    return {normalize(c.value): field_evidence(record, f"characteristics.{i}")
                            for i, c in enumerate(record.payload.characteristics)
                            if c.dimension == dimension and c.basis != "hypothesis"}
                hv, bv = values(hf), values(bf)
                he = [e for group in hv.values() for e in group]
                be = [e for group in bv.values() for e in group]
                if he and be and not hv.keys() & bv.keys():
                    contrast_evidence.extend([*he, *be])
            # Different recorded attributes support a design heuristic, not proven compatibility.
            contrast = len({e.record_id for e in contrast_evidence}) == 2
            if not pair and not contrast:
                continue
            parts = [
                ScorePart(dimension="heading", points=head.score.total, maximum=int(sum(p.maximum for p in head.score.parts)),
                    reason="Heading suitability", evidence_ids=sorted({id for p in head.score.parts for id in p.evidence_ids})),
                ScorePart(dimension="body", points=body.score.total, maximum=int(sum(p.maximum for p in body.score.parts)),
                    reason="Body suitability", evidence_ids=sorted({id for p in body.score.parts for id in p.evidence_ids})),
                ScorePart(dimension="approved_pair", points=policy.approved_pair if pair else 0,
                    maximum=policy.approved_pair, reason="Approved pairing record" if pair else "Generated combination",
                    evidence_ids=[e.id for e in proof]),
                ScorePart(dimension="contrast", points=policy.contrast if contrast else 0, maximum=policy.contrast,
                    reason="Different recorded characteristics or classifications (heuristic)" if contrast else "Contrast not established",
                    evidence_ids=sorted({e.id for e in contrast_evidence}) if contrast else []),
            ]
            contexts = {normalize(v) for v in (request.organization_type, request.website_purpose) if v}
            matched = []
            if pair:
                for i, value in enumerate(pair.payload.suitable_contexts):
                    if normalize(value) in contexts:
                        matched.extend(field_evidence(pair, f"suitable_contexts.{i}"))
            parts.append(ScorePart(dimension="pair_context", points=policy.pair_context if matched else 0,
                maximum=policy.pair_context, reason="Recorded context match" if matched else "No evidenced context match",
                evidence_ids=sorted({e.id for e in matched})))
            identity = sha256((h_id + ":" + head.eligibility.asset_key + ":" + b_id + ":" +
                               body.eligibility.asset_key).encode()).hexdigest()
            limitations = ["Combination is a design judgment and has not been evaluated visually."]
            if pair:
                limitations.extend(pair.payload.provenance.limitations)
            else:
                limitations.append("Generated combination has no independent pairing approval.")
            results.append(PairEvaluation(id=identity, origin="approved_record" if pair else "generated_heuristic",
                pairing_record_id=pair.reference.record_id if pair else None,
                judgment_basis=pair.payload.judgment_basis if pair else "system_heuristic",
                recorded_rationale=pair.payload.compatibility_rationale if pair else None,
                recorded_contrast=pair.payload.contrast_characteristics if pair else [],
                heading_family_id=h_id, heading_asset_key=head.eligibility.asset_key,
                body_family_id=b_id, body_asset_key=body.eligibility.asset_key,
                heading_eligibility=head.eligibility, body_eligibility=body.eligibility,
                heading_score=head.score, body_score=body.score,
                reasons=["Both files passed technical and licensing gates.",
                         "Documented shared scripts: " + ", ".join(shared),
                         "Recorded pairing roles match." if pair else "Role intent and recorded contrast support a heuristic comparison."],
                score=CandidateScore(total=round(sum(p.points for p in parts), 4), parts=parts,
                    missing=[] if pair else ["Independent pairing review"]),
                evidence=list(coverage_proof.values()),
                limitations=limitations))
    return sorted(results, key=lambda p: (-p.score.total, p.heading_family_id, p.heading_asset_key,
                                          p.body_family_id, p.body_asset_key, p.origin))
