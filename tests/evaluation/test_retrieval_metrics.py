import pytest

from scripts.evaluate_memory import retrieval_metrics


def test_retrieval_metrics_with_graded_relevance():
    grades = {
        "incident-1": 3,
        "incident-2": 3,
        "incident-4": 1,
    }

    result = retrieval_metrics(
        ["incident-1", "incident-4", "incident-2"],
        grades,
    )

    assert result["precision_at_5"] == 0.6
    assert result["recall_at_5"] == 1.0
    assert result["mrr_at_5"] == 1.0
    assert result["ndcg_at_5"] == 0.9341
    assert result["relevant_retrieved"] == 3
    assert result["relevant_expected"] == 3


def test_duplicate_incidents_do_not_inflate_metrics():
    grades = {
        "incident-1": 3,
        "incident-2": 3,
    }

    result = retrieval_metrics(
        ["incident-1", "incident-1", "incident-2"],
        grades,
    )

    assert result["precision_at_5"] == 0.4
    assert result["recall_at_5"] == 1.0
    assert result["relevant_retrieved"] == 2


def test_relevant_result_at_rank_two():
    result = retrieval_metrics(
        ["irrelevant", "incident-1"],
        {"incident-1": 3},
    )

    assert result["mrr_at_5"] == 0.5
    assert result["recall_at_5"] == 1.0


def test_no_relevant_results():
    result = retrieval_metrics(
        ["incident-1", "incident-2"],
        {"incident-3": 3},
    )

    assert result["precision_at_5"] == 0.0
    assert result["recall_at_5"] == 0.0
    assert result["mrr_at_5"] == 0.0
    assert result["ndcg_at_5"] == 0.0


def test_empty_ground_truth():
    result = retrieval_metrics(["incident-1"], {})

    assert result["precision_at_5"] == 0.0
    assert result["recall_at_5"] is None
    assert result["mrr_at_5"] == 0.0
    assert result["ndcg_at_5"] is None


def test_duplicate_and_missing_ids_are_ignored():
    result = retrieval_metrics(
        [None, "incident-1", None, "incident-1", "incident-2"],
        {"incident-1": 3, "incident-2": 1},
    )

    assert result["relevant_retrieved"] == 2
    assert result["recall_at_5"] == 1.0


def test_k_must_be_positive():
    with pytest.raises(ValueError):
        retrieval_metrics([], {}, k=0)
