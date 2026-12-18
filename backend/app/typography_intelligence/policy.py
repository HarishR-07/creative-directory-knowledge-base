"""Pure contract policy. Database identity and evidence verification belong to a later stage."""
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.typography_intelligence.contracts import RecommendationRequest, RecommendationResponse

POLICY_VERSION = "typography-policy.v1"


class RecommendationStatus(StrEnum):
    RECOMMENDED = "recommended"
    INSUFFICIENT_KNOWLEDGE = "insufficient_approved_knowledge"
    NO_ELIGIBLE_CANDIDATES = "no_eligible_candidates"
    INSUFFICIENT_CONTEXT = "insufficient_request_context"
    POLICY_RESTRICTED = "policy_restricted"


class ReviewState(StrEnum):
    DRAFT = "draft"
    PENDING_RESEARCH = "pending_research"
    PENDING_REVIEW = "pending_review"
    RESEARCH_REQUIRED = "research_required"
    APPROVED = "approved"
    REJECTED = "rejected"
    ARCHIVED = "archived"


class EvidenceClass(StrEnum):
    VERIFIED_FACT = "verified_fact"
    APPROVED_KNOWLEDGE = "approved_knowledge"
    DESIGN_HEURISTIC = "design_heuristic"
    CONTEXTUAL_JUDGMENT = "contextual_judgment"
    UNKNOWN = "unknown_or_unverified"


class PermissionDimension(StrEnum):
    WEBSITE = "website"
    COMMERCIAL = "commercial_website"
    SELF_HOSTING = "self_hosting"
    REDISTRIBUTION = "redistribution"
    MODIFICATION = "modification"


class PermissionState(StrEnum):
    PERMITTED = "verified_permitted"
    RESTRICTED = "verified_restricted"
    UNKNOWN = "unknown"


class TechnicalState(StrEnum):
    SUITABLE = "suitable"
    UNSUITABLE = "unsuitable"
    UNKNOWN = "unknown"


class LicenseEligibility(StrEnum):
    ELIGIBLE = "eligible"
    RESTRICTED = "restricted"
    UNKNOWN = "unknown"


AUTHORITATIVE_CLASSES = frozenset({EvidenceClass.VERIFIED_FACT, EvidenceClass.APPROVED_KNOWLEDGE})
AUTHORITATIVE_REVIEW_STATE = ReviewState.APPROVED


def required_permissions(*, commercial: bool | None, self_hosting: bool | None,
                         redistribution: bool | None, modification: bool | None) -> frozenset[PermissionDimension]:
    """Describe explicitly requested uses. Unknown inputs do not grant permission."""
    return frozenset({PermissionDimension.WEBSITE} | {
        dimension for flag, dimension in (
            (commercial, PermissionDimension.COMMERCIAL),
            (self_hosting, PermissionDimension.SELF_HOSTING),
            (redistribution, PermissionDimension.REDISTRIBUTION),
            (modification, PermissionDimension.MODIFICATION),
        ) if flag is True
    })


def validate_request_constraints(request: "RecommendationRequest", response: "RecommendationResponse") -> None:
    """Validate a proposed exchange against explicit requirements without selecting candidates."""
    if response.status != RecommendationStatus.RECOMMENDED:
        return
    required = required_permissions(**request.usage.model_dump())
    for direction in [response.selected, *response.alternatives]:
        for role in direction.roles:
            if role.family.record_id in request.excluded_families:
                raise ValueError("A selected family is explicitly excluded")
            if not required <= set(role.licensing.required_dimensions):
                raise ValueError("License assessment omits a required permission")
            if not set(request.required_scripts) <= set(role.scripts):
                raise ValueError("Selected asset does not cover required scripts")
            if not set(request.required_languages) <= set(role.languages):
                raise ValueError("Selected asset does not cover required languages")
