"""Conservative vocabulary shared by retrieval and recommendation."""
import re

ALIASES = {
    "b2b-saas": "saas",
    "software-as-a-service": "saas",
    "architecture-and-interior-design": "architecture",
    "architecture-interior-design": "architecture",
    "architectural-services": "architecture",
    "luxury-hospitality": "hospitality",
    "boutique-hotel": "hospitality",
    "e-commerce": "ecommerce",
    "e-commerce-retail": "ecommerce",
    "professional-service": "professional-services",
}


def normalize(value):
    key = "-".join(re.findall(r"[a-z0-9]+", (value or "").casefold()))
    return ALIASES.get(key, key)


WEIGHTS = {"categories": 6, "purposes": 6, "audiences": 3, "personalities": 2,
           "content": 2, "conversions": 4, "density": 1, "complexity": 1}


def contextual_score(parts, dimensions):
    """Bound each dimension's contribution regardless of vocabulary size."""
    return sum(WEIGHTS[p.dimension] * len(p.matched) / len(dimensions[p.dimension])
               for p in parts if dimensions[p.dimension])
