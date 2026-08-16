from benchmark.baselines.evaluate import evaluate_exact_mappings


def test_external_baseline_metrics_include_no_match_and_extra_predictions() -> None:
    gold = [
        {"source_id": "s1", "gold_target_id": "t1"},
        {"source_id": "s2", "gold_target_id": "t2"},
        {"source_id": "s3", "gold_target_id": None},
    ]
    predictions = [
        {"source_id": "s1", "target_id": "t1"},
        {"source_id": "s2", "target_id": "wrong"},
    ]
    metrics = evaluate_exact_mappings(gold, predictions)
    assert metrics["true_positive"] == 1
    assert metrics["false_positive"] == 1
    assert metrics["false_negative"] == 1
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == 0.5
    assert metrics["f1"] == 0.5
    assert metrics["source_level_hit_rate"] == 2 / 3
