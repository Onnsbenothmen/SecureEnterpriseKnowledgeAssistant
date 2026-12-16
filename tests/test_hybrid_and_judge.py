from src.evaluation.check_judge import cohen_kappa
from src.evaluation.judge import faithfulness
from src.ingestion.hybrid import bm25_search, reciprocal_rank_fusion
from src.ingestion.store import SearchHit


def _hit(chunk_id, text):
    return SearchHit(chunk_id=chunk_id, doc_id=chunk_id, title="", version="1.0", section="",
                     text=text, score=0.0, distance=1.0, metadata={})


def test_bm25_finds_exact_terms_and_drops_unrelated_chunks():
    hits = [_hit("a", "Les congés payés sont de 27 jours."), _hit("b", "Le VPN est obligatoire.")]
    assert [h.chunk_id for h in bm25_search("configuration VPN", hits, 5)] == ["b"]


def test_rrf_matches_course_example():
    dense = [_hit(c, "") for c in ("c3", "c1", "c7", "c2", "c9")]
    sparse = [_hit(c, "") for c in ("c2", "c5", "c3", "c8", "c1")]
    fused = reciprocal_rank_fusion([dense, sparse], 5)
    assert [h.chunk_id for h in fused] == ["c3", "c2", "c1", "c5", "c7"]


def test_faithfulness_counts_supported_claims():
    class Judge:
        def generate(self, messages):
            return '{"claims": [{"supported": true}, {"supported": false}]}'

    assert faithfulness(Judge(), "réponse", "contexte") == 0.5


def test_cohen_kappa_is_zero_for_a_constant_judge():
    assert cohen_kappa([1, 1, 1, 0], [1, 1, 1, 1]) == 0
