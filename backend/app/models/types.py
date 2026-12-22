"""Dialect-aware custom SQLAlchemy column types."""

from typing import Any, List, Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, TypeDecorator


class EmbeddingVector(TypeDecorator):
    """Stores native pgvector(dim) on PostgreSQL and JSON array on fallback test dialects."""

    impl = JSON
    cache_ok = True

    def __init__(self, dim: int = 384) -> None:
        super().__init__()
        self.dim = dim

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Vector(self.dim))
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: Optional[List[float]], dialect: Any) -> Any:
        if value is None:
            return None
        return [float(x) for x in value]

    def process_result_value(self, value: Any, dialect: Any) -> Optional[List[float]]:
        if value is None:
            return None
        return [float(x) for x in value]
