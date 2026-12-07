"""A small provider contract; concrete services are registered by deployments."""

from typing import Protocol


class EmbeddingProvider(Protocol):
    name: str
    model: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class EmbeddingProviderUnavailable(RuntimeError):
    pass


_providers: dict[str, EmbeddingProvider] = {}


def register_embedding_provider(provider: EmbeddingProvider) -> None:
    if not provider.name or not provider.model:
        raise ValueError("Embedding providers must declare a name and model")
    _providers[provider.name] = provider


def get_embedding_provider(name: str | None) -> EmbeddingProvider | None:
    if not name:
        return None
    provider = _providers.get(name)
    if provider is None:
        raise EmbeddingProviderUnavailable(f"Embedding provider '{name}' is configured but not registered")
    return provider
