"""Deterministic, provisional industry and business-model planning heuristics.

These archetypes are design hypotheses, not evidence about a particular business.
Confirmed brief attributes and approved retrieved knowledge remain separate inputs.
"""

from __future__ import annotations

import re


INDUSTRY_ALIASES = {
    "healthcare": ("healthcare", "medical", "clinic", "hospital", "dental", "patient"),
    "education": ("education", "learning", "school", "course", "tutor", "training", "student"),
    "hospitality": ("hospitality", "restaurant", "cafe", "café", "hotel", "food", "dining"),
    "premium_products": ("luxury", "premium", "bespoke"),
    "consumer_ecommerce": ("ecommerce", "e-commerce", "retail", "retailer", "consumer product", "online store"),
    "b2b_technology": ("saas", "software", "technology", "cybersecurity", "enterprise", "b2b"),
    "professional_services": ("professional service", "consulting", "consultant", "law firm", "accounting", "advisory"),
    "real_estate": ("real estate", "property", "realtor", "estate agent", "housing"),
    "nonprofit": ("nonprofit", "non-profit", "charity", "conservation", "social impact", "fundraising"),
    "creative_studio": ("creative agency", "design studio", "creative studio", "branding agency", "production studio"),
    "local_service": ("local service", "plumber", "electrician", "home service", "repair service"),
    "subscription": ("subscription", "membership", "recurring delivery"),
}

# Page/section choices are intentionally small and serve different user tasks.
# Content requirements ask for business-supplied facts; none are asserted here.
INDUSTRY_PLANS = {
    "healthcare": {
        "page": ("Care and services", "/care", "Help people understand available services and how to access care."),
        "sections": [("Care options", "Compare only confirmed services, eligibility and access details."), ("Preparing for a visit", "Explain practical steps using clinic-confirmed instructions."), ("Care team", "Include practitioner biographies and credentials only after verification.")],
        "trust": "Prioritize clear service boundaries, verified credentials and accessible contact routes; make no clinical outcome claims.",
    },
    "education": {
        "page": ("Programs and learning paths", "/programs", "Help learners or decision-makers compare the supplied learning options."),
        "sections": [("Program structure", "Show curriculum, level and format only when supplied."), ("Learning format", "Clarify live, self-paced or blended participation when confirmed."), ("Enrollment requirements", "State eligibility, schedule and support details after confirmation.")],
        "trust": "Separate learner and purchaser needs when the supplied audience requires it; do not promise outcomes.",
    },
    "hospitality": {
        "page": ("Visit and offerings", "/visit", "Let guests understand the offering, location and booking steps."),
        "sections": [("Menu or experience", "Present current offerings, prices and dietary information only when confirmed."), ("Plan a visit", "Provide verified location, hours, access and reservation details."), ("Reservations", "Explain availability and booking expectations without inventing capacity.")],
        "trust": "Put practical visit information before decorative storytelling; do not infer dietary or accessibility claims.",
    },
    "premium_products": {
        "page": ("Collection and product details", "/collection", "Support considered product discovery and an informed purchase or enquiry."),
        "sections": [("Collection", "Organize the confirmed products around useful customer choices."), ("Product detail", "Show supplied specifications, materials and price without filling missing facts."), ("Service and care", "Include authenticity, warranty, repair or care information only when verified.")],
        "trust": "Use spacious, editorial pacing only if it supports product inspection; craftsmanship and provenance require proof.",
    },
    "consumer_ecommerce": {
        "page": ("Shop and compare", "/shop", "Help shoppers find, compare and understand available products."),
        "sections": [("Product discovery", "Group products by confirmed categories and filters."), ("Compare choices", "Compare only attributes present in reliable product data."), ("Delivery and returns", "Expose verified fulfillment and return policies before purchase.")],
        "trust": "Make price, availability and fulfillment legible; avoid urgency or scarcity claims without a verified source.",
    },
    "b2b_technology": {
        "page": ("Product and use cases", "/product", "Explain the supplied product, workflows and fit for intended buyers."),
        "sections": [("Product workflow", "Show a real or clearly illustrative workflow; do not imply unverified capabilities."), ("Use cases", "Connect confirmed capabilities to buyer tasks."), ("Technical and security details", "Publish integrations, compliance and security only when verified."), ("Evaluation path", "Clarify demo, trial or procurement steps that actually exist.")],
        "trust": "Support technical and commercial evaluation; distinguish implemented capabilities from roadmap ideas.",
    },
    "professional_services": {
        "page": ("Expertise and approach", "/expertise", "Help prospective clients assess service fit and next steps."),
        "sections": [("Service areas", "Define confirmed scope and exclusions."), ("Working method", "Explain actual engagement steps and responsibilities."), ("Experience", "Use case studies, qualifications and outcomes only after verification."), ("Consultation", "Set expectations for an initial conversation once confirmed.")],
        "trust": "Make expertise inspectable without inventing credentials, clients or results.",
    },
    "real_estate": {
        "page": ("Properties and search", "/properties", "Help people find relevant properties and arrange a next step."),
        "sections": [("Property search", "Offer filters only for accurate, available property data."), ("Property details", "Present verified price, status, dimensions and disclosures."), ("Viewing and enquiry", "Explain confirmed viewing and contact steps.")],
        "trust": "Keep listing status and material property information clear; do not fabricate listings or availability.",
    },
    "nonprofit": {
        "page": ("Programs and participation", "/programs", "Explain confirmed work and ways people can participate."),
        "sections": [("Programs", "Describe current activities separately from planned work."), ("Impact and transparency", "Provide outcomes only with methods, dates and sources."), ("Participate", "Clarify donation, volunteering or advocacy routes that exist.")],
        "trust": "Separate goals, activities and measured results; never invent impact statistics.",
    },
    "creative_studio": {
        "page": ("Selected work and capabilities", "/work", "Help prospective clients assess relevant work and working fit."),
        "sections": [("Selected projects", "Use only authorized work and accurately describe the studio's role."), ("Capabilities", "List supplied services and boundaries."), ("Working together", "Explain actual collaboration and delivery steps.")],
        "trust": "Use a portfolio-led presentation only where approved work exists; do not imply ownership or client endorsement.",
    },
    "local_service": {
        "page": ("Services and service area", "/services", "Let nearby customers assess service fit and request help."),
        "sections": [("Service scope", "State confirmed services and exclusions."), ("Coverage area", "List locations only when supplied and current."), ("Request service", "Collect only details needed to route a real request.")],
        "trust": "Prioritize service area, availability and next-step expectations; do not imply licenses or response times.",
    },
    "subscription": {
        "page": ("Plans and membership", "/plans", "Help visitors compare recurring offers and understand commitment."),
        "sections": [("Plan comparison", "Compare supplied price, inclusions and billing cadence."), ("How it works", "Explain the real delivery or membership lifecycle."), ("Manage or cancel", "State verified renewal, pause and cancellation terms.")],
        "trust": "Make recurring charges and cancellation conditions prominent; do not invent trial or renewal terms.",
    },
}


def classify_industry(industry: str | None, description: str = "") -> tuple[str | None, str]:
    """Return a heuristic category and whether it came from a supplied field."""
    explicit = (industry or "").casefold().strip()
    if explicit in INDUSTRY_PLANS:
        return explicit, "user_provided"
    description_text = description.casefold()
    # More specific categories take precedence over broad overlapping aliases.
    ordered = ("healthcare", "education", "hospitality", "premium_products", "real_estate", "nonprofit",
               "creative_studio", "b2b_technology", "professional_services", "local_service", "subscription", "consumer_ecommerce")
    for text, provenance in ((explicit, "user_provided"), (description_text, "system_inference")):
        if not text:
            continue
        for category in ordered:
            for alias in INDUSTRY_ALIASES[category]:
                if re.search(r"(?<!\w)" + re.escape(alias) + r"s?(?!\w)", text):
                    return category, provenance
    return None, "unknown"


def business_model_kind(value: str | None, description: str = "") -> str | None:
    text = f"{value or ''} {description}".casefold()
    for kind, terms in {
        "self_service_saas": ("self-service saas", "self service saas", "product-led saas"),
        "patient_portal": ("patient portal", "patient_portal"),
        "appointment": ("appointment", "booking", "consultation"),
        "subscription": ("subscription", "membership", "recurring"),
        "ecommerce": ("ecommerce", "e-commerce", "online store", "direct to consumer", "purchase", "retail"),
        "enterprise_sales": ("enterprise", "b2b", "procurement", "sales team"),
        "local_service": ("local service", "service area", "nearby", "home service"),
        "donation": ("donation", "fundraising", "donor"),
        "education": ("course", "learning", "enroll", "enrol", "tuition"),
        "booking": ("reservation", "stay", "room booking"),
    }.items():
        if any(term in text for term in terms):
            return kind
    return None


def resolve_industry_plan(industry: str | None, description: str = "") -> dict | None:
    category, provenance = classify_industry(industry, description)
    if category is None:
        return None
    return {"category": category, "provenance": provenance, **INDUSTRY_PLANS[category]}
