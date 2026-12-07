import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.dialects import postgresql
from sqlalchemy import select

from app.db import Base
from app.main import update_knowledge
from app.models import KnowledgeEmbedding, KnowledgeFacet, KnowledgeItem
from app.retrieval.evaluation import evaluate_ranking
from app.retrieval.service import generate_item_embeddings, search_knowledge
from app.retrieval.types import validate_vector
from app.schemas import KnowledgeRead, KnowledgeUpdate


class TestProvider:
    name = "test-provider"
    model = "test-2d"

    def __init__(self) -> None:
        self.calls = 0

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        return [[1.0, 0.0] if any(word in text.casefold() for word in ("leather", "premium", "craft")) else [0.0, 1.0] for text in texts]


class RetrievalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.provider = TestProvider()
        self.item = KnowledgeItem(
            title="Handmade leather direction",
            normalized_title="handmade leather direction",
            knowledge_type="curated",
            category="brand",
            summary="Material and craft guidance.",
            review_status="approved",
        )
        self.pending = KnowledgeItem(
            title="Pending premium recommendation",
            normalized_title="pending premium recommendation",
            knowledge_type="ai_draft",
            category="brand",
            summary="Pending research only.",
            review_status="pending_review",
        )
        self.item.facets.extend(
            [
                KnowledgeFacet(facet_type="industry", value="Fashion", normalized_value="fashion"),
                KnowledgeFacet(facet_type="technology", value="Three.js", normalized_value="three.js"),
            ]
        )
        self.db.add_all([self.item, self.pending])
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def test_unapproved_item_cannot_be_embedded(self) -> None:
        with self.assertRaisesRegex(PermissionError, "Only approved"):
            generate_item_embeddings(self.db, self.pending.id, self.provider)
        self.assertEqual(self.provider.calls, 0)

    def test_approved_item_can_be_embedded_and_search_is_filtered(self) -> None:
        created = generate_item_embeddings(self.db, self.item.id, self.provider, "admin")
        self.assertEqual(created["dimensions"], 2)
        self.assertEqual(created["chunks"], 1)
        self.assertEqual(self.provider.calls, 1)

        lexical, lexical_mode = search_knowledge(self.db, "leather", category="brand")
        self.assertEqual(lexical_mode, "keyword")
        self.assertEqual(lexical[0]["match_type"], "keyword")

        results, mode = search_knowledge(
            self.db,
            "premium artisan elegance",
            category="brand",
            industry="FASHION",
            technology="three.js",
            provider=self.provider,
        )
        self.assertEqual(mode, "semantic")
        self.assertEqual([result["item"].id for result in results], [self.item.id])
        self.assertEqual(results[0]["match_type"], "semantic")
        self.assertEqual(KnowledgeRead.model_validate(results[0]["item"]).review_status, "approved")

        hybrid, hybrid_mode = search_knowledge(self.db, "leather premium", provider=self.provider)
        self.assertEqual(hybrid_mode, "hybrid")
        self.assertEqual(hybrid[0]["match_type"], "hybrid")

        blocked, _ = search_knowledge(self.db, "premium artisan elegance", industry="healthcare", provider=self.provider)
        self.assertEqual(blocked, [])

    def test_embedding_generation_is_idempotent(self) -> None:
        generate_item_embeddings(self.db, self.item.id, self.provider)
        result = generate_item_embeddings(self.db, self.item.id, self.provider)
        self.assertTrue(result["already_current"])
        self.assertEqual(self.provider.calls, 1)

    def test_editing_approved_content_invalidates_its_embeddings(self) -> None:
        generate_item_embeddings(self.db, self.item.id, self.provider)
        updated = update_knowledge(self.item.id, KnowledgeUpdate(summary="Changed source-backed summary."), self.db, "admin")
        self.assertEqual(updated.review_status, "pending_review")
        self.assertEqual(updated.chunks, [])
        results, _ = search_knowledge(self.db, "leather craft", provider=self.provider)
        self.assertEqual(results, [])

    def test_vector_validation_rejects_non_finite_and_dimension_mismatch(self) -> None:
        with self.assertRaises(ValueError):
            validate_vector([float("nan")])
        with self.assertRaises(ValueError):
            validate_vector([0.0, 0.0])
        with self.assertRaises(ValueError):
            from app.retrieval.service import cosine_similarity
            cosine_similarity([1.0], [1.0, 0.0])

    def test_postgres_query_uses_pgvector_cosine_operator(self) -> None:
        query = select(KnowledgeEmbedding.id).order_by(KnowledgeEmbedding.vector_data.cosine_distance([1.0, 0.0]))
        self.assertIn("<=>", str(query.compile(dialect=postgresql.dialect())))

    def test_offline_ranking_metrics(self) -> None:
        metrics = evaluate_ranking(["irrelevant", "expected"], {"expected"}, k=2)
        self.assertEqual(metrics["precision_at_2"], 0.5)
        self.assertEqual(metrics["recall_at_2"], 1.0)
        self.assertEqual(metrics["reciprocal_rank"], 0.5)


if __name__ == "__main__":
    unittest.main()
