"""Portable storage type for pgvector on PostgreSQL and JSON on SQLite."""

import json
import math
from typing import Any

from sqlalchemy import Dialect
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.types import Float, UserDefinedType


def validate_vector(value: Any) -> list[float]:
    if not isinstance(value, (list, tuple)) or not value:
        raise ValueError("An embedding must be a non-empty numeric vector")
    vector = [float(component) for component in value]
    if len(vector) > 16000:
        raise ValueError("Embedding exceeds pgvector's 16000-dimension limit")
    if not all(math.isfinite(component) for component in vector):
        raise ValueError("Embedding values must be finite numbers")
    if not any(component != 0 for component in vector):
        raise ValueError("Embedding vectors cannot be all zero because cosine distance is undefined")
    return vector


class VectorData(UserDefinedType[list[float]]):
    cache_ok = True

    def get_col_spec(self, **kw: Any) -> str:
        return "VECTOR"

    def bind_processor(self, dialect: Dialect):
        if dialect.name == "sqlite":
            return lambda value: json.dumps(validate_vector(value)) if value is not None else None
        return lambda value: "[" + ",".join(format(x, ".9g") for x in validate_vector(value)) + "]" if value is not None else None

    def result_processor(self, dialect: Dialect, coltype: Any):
        def process(value: Any) -> list[float] | None:
            if value is None:
                return None
            decoded = json.loads(value) if dialect.name == "sqlite" and isinstance(value, str) else value
            if isinstance(decoded, str):
                decoded = json.loads(decoded)
            return validate_vector(decoded)

        return process

    class Comparator(UserDefinedType.Comparator[list[float]]):
        def cosine_distance(self, other: list[float]):
            return self.op("<=>", return_type=Float)(other)

    comparator_factory = Comparator


@compiles(VectorData, "sqlite")
def compile_vector_for_sqlite(_type: VectorData, _compiler: Any, **_kw: Any) -> str:
    return "JSON"
