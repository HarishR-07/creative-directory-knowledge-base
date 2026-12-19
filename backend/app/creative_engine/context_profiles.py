"""Provisional design hypotheses for explicitly identified brief contexts."""
import re


PROFILES = {
    "architecture": {
        "accent": "#70513C",
        "accent_reason": "A restrained earth tone can frame material photography without competing with it.",
        "display": "Source Serif 4",
        "layout": "Pair a large project image with a labelled project index and a plan/detail sequence.",
        "imagery": "Sequence verified exterior, interior and material details; label drawings and renders.",
        "interaction": "Offer explicit project-gallery controls and a static sequence; keep enquiry separate from image navigation.",
    },
    "saas": {
        "accent": "#315B68",
        "accent_reason": "A restrained blue-green action token can separate product controls from neutral workflow content.",
        "display": "Source Sans 3",
        "layout": "Lead with the stated workflow, then labelled product views, capabilities and the demo action.",
        "imagery": "Use verified product screens with non-sensitive sample data and text describing the workflow.",
        "interaction": "Use inline form errors, explicit demo-request confirmation and immediate static state feedback.",
    },
    "hospitality": {
        "accent": "#28634B",
        "accent_reason": "A restrained green accent can support a calm property presentation while keeping booking controls distinct.",
        "display": "Source Serif 4",
        "layout": "Introduce the property, compare confirmed room types, then expose dates and booking entry.",
        "imagery": "Use authorized property-specific room and setting photography with accurate room labels.",
        "interaction": "Keep date and guest selections visible, explain booking errors and confirm only successful reservations.",
    },
}


def brief_profile(brand):
    text = (brand.industry or "").casefold()
    if re.search(r"\b(architecture|architectural|interior design)\b", text):
        return PROFILES["architecture"]
    if re.search(r"\b(saas|software)\b", text):
        return PROFILES["saas"]
    if re.search(r"\b(hospitality|resort|hotel)\b", text):
        return PROFILES["hospitality"]
    return None
