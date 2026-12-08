from app.creative_engine.providers import LLMProvider, MockLLMProvider
from app.creative_engine.schemas import BrandProfile, CreativeBriefRequest


def understand_brand(request: CreativeBriefRequest, provider: LLMProvider | None = None) -> BrandProfile:
    selected = provider or MockLLMProvider()
    result = selected.generate_structured(
        "brand_profile.v1",
        {"brand": request.brand.model_dump(mode="json"), "locale": request.locale},
    )
    return BrandProfile.model_validate(result.payload)
