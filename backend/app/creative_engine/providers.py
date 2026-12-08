from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class ProviderResult:
    payload: dict[str, Any]
    provider: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class LLMProvider(Protocol):
    name: str
    model: str

    def generate_structured(self, schema_name: str, payload: dict[str, Any]) -> ProviderResult: ...


class ProviderUnavailable(RuntimeError):
    pass


class MockLLMProvider:
    name = "mock"
    model = "deterministic-v1"

    def generate_structured(self, schema_name: str, payload: dict[str, Any]) -> ProviderResult:
        if schema_name != "brand_profile.v1":
            raise ValueError(f"Unsupported mock schema: {schema_name}")
        brand = payload["brand"]
        claims = [
            {"field": "name", "value": brand["name"], "origin": "user_provided", "user_confirmed": True},
            {"field": "business_description", "value": brand["business_description"], "origin": "user_provided", "user_confirmed": True},
        ]
        missing = []
        for field in ("target_audience", "objectives", "desired_action"):
            value = brand.get(field)
            if value:
                claims.append({"field": field, "value": value, "origin": "user_provided", "user_confirmed": True})
            else:
                missing.append(field)
        return ProviderResult({"claims": claims, "missing_information": missing, "assumptions": []}, self.name, self.model)
