"""Milestone 5 Test: Benchmark accuracy suite verifying precision and recall (Gate 5)."""

from scripts.run_benchmark import execute_full_benchmark


def test_benchmark_recall_and_precision():
    """Verify benchmark suite passes with high precision and recall."""
    results = execute_full_benchmark()
    assert "V01" in results
    assert "V05" in results
    assert "V08" in results

    for cls_name, metrics in results.items():
        assert metrics["precision"] >= 0.90, f"Precision below 90% for {cls_name}"
        assert metrics["recall"] >= 0.90, f"Recall below 90% for {cls_name}"
        assert metrics["f1"] >= 0.90, f"F1-score below 0.90 for {cls_name}"
