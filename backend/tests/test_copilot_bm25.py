import math
import os
import unicodedata
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.copilot import knowledge
from app.copilot.lexical import _index, bm25_ranking, tokenize, weighted_rrf
from app.core.config import Settings
from pydantic import ValidationError
from sqlalchemy import create_engine, text


def test_lucene_bm25_scores_match_formula_over_full_corpus():
    docs = (("a", "rare common"), ("b", "common common"), ("c", "common other"))
    model = _index("formula", docs, 1.2, .75)
    # BM25S Lucene uses tf/(tf + k1*length_norm); the alternative (k1+1)
    # multiplier is constant across this query's results and is not included.
    expected = math.log(1 + (3 - 1 + .5) / (1 + .5)) / (1 + 1.2)
    assert float(model.get_scores(["rare"])[0]) == pytest.approx(expected, rel=1e-6)
    assert bm25_ranking("formula", docs, "rare") == ["a"]


def test_bm25_rewards_rare_terms_and_normalizes_document_length():
    docs = (("a", "generic generic"), ("b", "generic special"),
            ("c", "generic generic"), ("d", "generic generic"))
    assert bm25_ranking("rare", docs, "generic special")[0] == "b"
    docs = (("long", "merchant " + "other " * 40), ("short", "merchant"))
    assert bm25_ranking("length", docs, "merchant") == ["short", "long"]


def test_vietnamese_unicode_and_identifiers_use_same_analyzer():
    phrase = "XÁC MINH giao_dich 123"
    assert tokenize(phrase) == tokenize(unicodedata.normalize("NFD", phrase))
    assert "giao_dich" in tokenize(phrase) and "123" in tokenize(phrase)
    assert bm25_ranking("vn", (("a", "xác minh"), ("b", "số tiền")),
                        unicodedata.normalize("NFD", "XÁC MINH")) == ["a"]


@pytest.mark.parametrize("query", ["", "!!!", "outofvocabulary"])
def test_empty_and_unknown_queries_never_contribute_zero_score_hits(query):
    assert bm25_ranking("oov", (("a", "merchant"), ("b", "amount")), query) == []


def test_corpus_and_parameters_are_part_of_cache_identity():
    first = (("a", "merchant"), ("b", "amount"))
    changed = (("a", "amount"), ("b", "merchant"))
    assert bm25_ranking("same-id", first, "merchant") == ["a"]
    assert bm25_ranking("same-id", changed, "merchant") == ["b"]
    assert _index("same-id", first, 1.2, .75) is not _index("same-id", first, 1.5, .75)
    assert bm25_ranking("empty", (("a", ""), ("b", "!!!")), "merchant") == []


def test_weighted_rrf_respects_weights_and_does_not_duplicate_contributions():
    assert weighted_rrf([(.8, ["vector"]), (.2, ["lexical"])]) == ["vector", "lexical"]
    assert weighted_rrf([(.2, ["vector"]), (.8, ["lexical"])]) == ["lexical", "vector"]
    assert weighted_rrf([(1, ["a", "a", "b"]), (1, ["b", "a"])]) == ["a", "b"]
    assert weighted_rrf([(0, ["a"]), (1, ["b"])]) == ["b"]


def test_reciprocal_rank_fusion_emphasizes_top_ranks_without_offset():
    # Cookbook: a=.8, b=.4, f=.8/6+.2/1, c=.8/3, d=.8/4, e=.8/5.
    # With a +60 denominator, f would incorrectly jump ahead of a and b.
    assert weighted_rrf([(.8, ["a", "b", "c", "d", "e", "f"]), (.2, ["f"])]) == [
        "a", "b", "f", "c", "d", "e"]


@pytest.mark.parametrize("values", [
    {"rag_bm25_k1": 0}, {"rag_bm25_b": 1.1}, {"rag_vector_weight": -1},
    {"rag_bm25_weight": float("nan")}, {"rag_vector_weight": float("inf")},
    {"rag_vector_weight": 0, "rag_bm25_weight": 0},
])
def test_invalid_retrieval_parameters_fail_fast(values):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **values)


def test_real_pgvector_and_bm25_fusion_uses_only_active_index(monkeypatch):
    url = os.getenv("RAG_EVAL_DATABASE_URL")
    if not url:
        pytest.skip("Set RAG_EVAL_DATABASE_URL to the isolated evaluation database")
    engine = create_engine(url, connect_args={"options": "-csearch_path=rag_eval,public"})
    assert engine.url.database == "fraudtriage_rag_eval", "Never run against application DB"
    config = Settings(_env_file=None)
    # Equal weights make the rare lexical match win over dense-only matches.
    monkeypatch.setattr(knowledge, "settings", lambda: SimpleNamespace(
        **{**config.model_dump(), "rag_bm25_weight": 1., "rag_vector_weight": 1.}))
    monkeypatch.setattr(knowledge, "embed", lambda queries: [[1.] + [0.] * 767])
    active, inactive = "bm25-test-" + uuid4().hex, "inactive-test-" + uuid4().hex
    metadata = '{"embedding_model":"gemini-embedding-2","embedding_provider":"vertex",' \
               '"playbook_version":"demo-v3"}'
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(text("UPDATE knowledge_builds SET active=false WHERE active"))
            for index_id, enabled in [(active, True), (inactive, False)]:
                connection.execute(text("INSERT INTO knowledge_builds(index_id,active,metadata) "
                    "VALUES (:id,:active,CAST(:meta AS jsonb))"),
                    {"id": index_id, "active": enabled, "meta": metadata})
            for name, content, direction, index_id in [
                ("dense", "general review", 1., active),
                ("lexical", "uniquemerchant", -1., active),
                ("other", "general policy", 0., active),
                ("hidden", "uniquemerchant uniquemerchant", 1., inactive),
            ]:
                vector = [direction, 1. if direction == 0 else 0.] + [0.] * 766
                connection.execute(text("INSERT INTO knowledge_chunks "
                    "(chunk_id,index_id,document_id,source,heading,content,embedding) VALUES "
                    "(:id,:index,'test','test.md','test',:content,CAST(:vector AS vector))"),
                    {"id": active + name, "index": index_id, "content": content,
                     "vector": knowledge.vector_literal(vector)})
            from sqlalchemy.orm import Session

            with Session(bind=connection) as session:
                index_id, hits = knowledge.retrieve(session, "uniquemerchant", limit=2)
                assert index_id == active
                assert [hit["chunk_id"] for hit in hits] == [active + "lexical", active + "dense"]
        finally:
            transaction.rollback()
    engine.dispose()
