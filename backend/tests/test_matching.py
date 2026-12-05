"""Unit tests for match scoring (no database)."""

import uuid
from decimal import Decimal

from app.services.matching import (
    describe_difference,
    propose,
    score_product,
    score_supplier,
    similarity,
)


def test_same_normalised_name_is_a_strong_but_unconfirmed_match():
    method, score, features = score_supplier(
        "tessaline trading", [("tessaline trading", "legal name")]
    )
    assert (method, score) == ("normalized_name", Decimal("0.950"))
    assert features["matched_via"] == "legal name"


def test_alias_can_match():
    result = score_supplier(
        "hornvik metall", [("hornvik metall ab x", "legal name"), ("hornvik metall", "alias")]
    )
    assert result is not None and result[0] == "normalized_name"
    assert result[2]["matched_via"] == "alias"


def test_similar_name_gives_its_ratio():
    method, score, features = score_supplier(
        "velmora precisions", [("velmora precision", "legal name")]
    )
    assert method == "similarity"
    # The raw ratio is 0.971, but a near name must rank below an identical one (0.95).
    assert features["ratio"] == 0.971
    assert score == Decimal("0.940")


def test_identical_name_beats_near_name_in_ranking():
    near = score_supplier("acme parts", [("acme partz", "legal name")])
    same = score_supplier("acme parts", [("acme parts", "legal name")])
    assert near[1] < same[1]


def test_different_names_give_nothing():
    assert score_supplier("quorvane components", [("tessaline trading", "legal name")]) is None


def test_exact_identifier_is_the_only_automatic_kind():
    method, score, features = score_product("VPLG500", [("SKU", "PRD2002"), ("MPN", "VPLG500")])
    assert (method, score, features["scheme"]) == ("exact_id", Decimal("1.000"), "MPN")


def test_near_identifier_explains_the_difference():
    method, score, features = score_product("TVPS4810B", [("MPN", "TVPS4810")])
    assert method == "similarity"
    assert score == Decimal("0.941")
    assert features["difference"] == "document has extra 'B'"


def test_describe_difference_both_ways():
    assert describe_difference("AB12", "AB13") == "document has extra '2'; record has '3'"
    assert describe_difference("AB1", "AB12") == "record has '2'"


def test_unrelated_part_numbers_are_not_proposed():
    assert score_product("QCBL6024", [("MPN", "QCPG10"), ("MPN", "TVPS4810")]) is None


def test_propose_keeps_the_best_three_in_order():
    ids = [uuid.uuid4() for _ in range(5)]
    entities = {
        ids[0]: [("legal name", "acme parts")],
        ids[1]: [("legal name", "acme part")],
        ids[2]: [("legal name", "acme partz")],
        ids[3]: [("legal name", "acme parts co")],
        ids[4]: [("legal name", "zzz")],
    }

    def scorer(mention, keys):
        return score_supplier(mention, [(name, via) for via, name in keys])

    proposals = propose("acme parts", entities, scorer)
    assert len(proposals) == 3
    assert proposals[0].entity_id == ids[0]
    assert [p.score for p in proposals] == sorted((p.score for p in proposals), reverse=True)


def test_similarity_is_symmetric_enough():
    assert similarity("abc", "abc") == 1.0
    assert similarity("abc", "xyz") == 0.0
