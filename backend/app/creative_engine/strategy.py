"""Small deterministic strategy interpretation built from the provenance-aware profile."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class StrategySignal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str
    origin: Literal["user_provided", "system_inference", "unknown"]
    confidence: Literal["high", "medium", "low", "unknown"]
    source_attributes: list[str]
    rationale: str


class WebsiteStrategy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_model: StrategySignal
    audience_emphasis: StrategySignal
    journey: StrategySignal
    primary_conversion: StrategySignal
    proof_need: StrategySignal
    content_need: StrategySignal
    product_complexity: StrategySignal
    trust_requirement: StrategySignal
    unknowns: list[str]


def _attr(profile, key):
    return next((item for item in profile.attributes if item.attribute == key), None)


def _text(profile, key):
    item = _attr(profile, key)
    if item is None or item.value is None:
        return "", "unknown", "unknown"
    value = " ".join(item.value) if isinstance(item.value, list) else str(item.value)
    return value.casefold(), item.provenance, item.confidence


def _signal(value, source_keys, profile, rationale, direct=False):
    attrs = [key for key in source_keys if _attr(profile, key) and _attr(profile, key).value is not None]
    origins = {_attr(profile, key).provenance for key in attrs}
    origin = ("user_provided" if attrs and origins == {"user_provided"} else "system_inference") if direct else ("system_inference" if attrs else "unknown")
    confidence = "high" if origin == "user_provided" else ("low" if attrs else "unknown")
    return StrategySignal(value=value, origin=origin, confidence=confidence, source_attributes=attrs, rationale=rationale)


def derive_website_strategy(profile) -> WebsiteStrategy:
    """Translate explicit profile inputs to reviewable journey and content hypotheses."""
    model, _, _ = _text(profile, "business_model")
    audience, _, _ = _text(profile, "target_audience")
    description, _, _ = _text(profile, "business_description")
    positioning, _, _ = _text(profile, "market_positioning")
    differentiators, _, _ = _text(profile, "differentiators")
    goals, _, _ = _text(profile, "business_goals")
    action, _, _ = _text(profile, "desired_user_action")
    product, _, _ = _text(profile, "products_services")
    constraints, _, _ = _text(profile, "brand_constraints")
    all_text = " ".join((model, audience, description, positioning, differentiators, goals, action, product))

    if any(word in model for word in ("marketplace", "platform", "multi-sided")) or any(word in all_text for word in ("partner catalog", "partner-provided", "multiple audiences", "organizations and individuals")):
        model_kind = "multi-sided platform"
    elif any(word in model for word in ("subscription", "saas", "software")):
        model_kind = "recurring software"
    elif any(word in model for word in ("ecommerce", "retail", "direct purchase", "transaction")):
        model_kind = "direct transaction"
    elif any(word in model for word in ("appointment", "booking", "consult")):
        model_kind = "appointment or consultation"
    elif any(word in model for word in ("service", "agency", "consulting")):
        model_kind = "service engagement"
    elif model:
        model_kind = "other stated model"
    else:
        model_kind = "business model unconfirmed"

    raw_audience = _attr(profile, "target_audience")
    audience_parts = raw_audience.value if raw_audience and isinstance(raw_audience.value, list) else [audience]
    if any(word in audience for word in ("individual learner", "individual learners")) and any(word in audience for word in ("employer", "university", "organization", "partner")):
        audience_mode = "multiple audiences including individual learners and organizations"
    elif len(audience_parts) == 1 and " and " in audience and any(word in audience for word in ("parent", "guardian", "child", "learner", "student", "caregiver", "buyer", "seller")):
        audience_mode = "multiple roles or audience routes"
    elif len(audience_parts) > 1 and any(word in audience for word in ("employer", "university", "organization", "partner")):
        audience_mode = "multiple audiences including organizational decision-makers"
    elif len(audience_parts) > 1 and any(word in audience for word in ("developer", "engineer", "technical evaluator")):
        audience_mode = "multiple audiences including technical practitioners"
    elif any(word in audience for word in ("developer", "engineer", "technical evaluator")):
        audience_mode = "technical practitioners"
    elif any(word in audience for word in ("executive", "procurement", "finance", "employer", "training manager")):
        audience_mode = "organizational decision-makers"
    elif any(word in audience for word in ("learner", "student", "homeowner", "consumer", "individual")) and not any(word in audience for word in ("team", "organization", "employer", "partner")):
        audience_mode = "individual end users"
    elif len(audience_parts) > 1 or any(word in audience for word in ("teams", "organizations", "employers", "partners")):
        audience_mode = "multiple roles or audience routes"
    elif audience:
        audience_mode = "one stated audience"
    else:
        audience_mode = "audience unconfirmed"

    if any(word in f"{action} {goals}" for word in ("buy", "purchase", "order", "subscribe", "start a trial", "try a lesson", "enrol", "enroll")):
        journey = "direct trial, enrollment, or purchase"
    elif any(word in f"{action} {goals}" for word in ("demo", "consult", "proposal", "contact", "enquiry", "inquiry", "request")):
        journey = "considered evaluation followed by contact"
    elif any(word in f"{action} {goals}" for word in ("explore", "understand", "find", "assess", "evaluate")):
        journey = "guided discovery before a next step"
    else:
        journey = "conversion journey unconfirmed"

    proof = "comparative or capability proof" if any(word in all_text for word in ("enterprise", "technical", "credential", "security", "integration", "reporting")) else "verified service, product, or process proof"
    if any(word in all_text for word in ("cross-functional", "across teams", "broad team use cases", "marketplace", "marketplace integrations", "partners", "multiple credential", "business learning", "organizations")):
        content = "routes across roles, use cases, or partner offers"
    elif any(word in f"{positioning} {differentiators}" for word in ("purpose-built", "team-specific", "specialist", "specialized", "focused")):
        content = "specialist workflow inspection and product depth"
    elif model_kind == "multi-sided platform" or audience_mode.startswith("multiple"):
        content = "structured pathways and comparison"
    else:
        content = "offer explanation and decision-critical details"
    if any(word in constraints for word in ("no proof", "no testimonials")):
        proof = "proof needs confirmation; omit unsupported claims"

    complexity = "multi-step or technical evaluation" if any(word in all_text for word in ("api", "integration", "infrastructure", "configuration", "multiple products", "platform", "workflow", "credentials", "degrees")) else "straightforward offer selection" if all_text else "product complexity unconfirmed"
    trust_need = "security, capability, or credential evidence" if any(word in all_text for word in ("security", "financial", "payment", "credential", "health", "clinical", "enterprise", "fraud")) else "scope, process, and fulfillment clarity"

    unknowns = [key for key in ("business_model", "target_audience", "market_positioning", "desired_user_action") if not _attr(profile, key) or _attr(profile, key).value is None]
    return WebsiteStrategy(
        business_model=_signal(model_kind, ["business_model", "business_description"], profile, "Classified from the supplied model and description; classification is a planning hypothesis."),
        audience_emphasis=_signal(audience_mode, ["target_audience", "business_description"], profile, "Derived from stated audiences and role language; audience needs are not independently validated."),
        journey=_signal(journey, ["desired_user_action", "business_goals"], profile, "Mapped from the stated goal and action; operational steps remain to be confirmed."),
        primary_conversion=_signal(action or "primary action unconfirmed", ["desired_user_action"], profile, "Uses the requested action when present; no action is invented.", direct=True),
        proof_need=_signal(proof, ["business_description", "market_positioning", "differentiators"], profile, "A content planning inference, not evidence that proof assets exist."),
        content_need=_signal(content, ["business_model", "target_audience", "products_services"], profile, "A hierarchy hypothesis based on the stated offers and audience structure."),
        product_complexity=_signal(complexity, ["business_description", "business_model", "products_services"], profile, "Complexity is inferred from supplied task and offer language, not measured product behavior."),
        trust_requirement=_signal(trust_need, ["business_description", "business_model", "market_positioning"], profile, "Identifies likely information needs; it does not assert that credentials or proof exist."),
        unknowns=unknowns,
    )
