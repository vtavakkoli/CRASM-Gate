from benchmark.research.splits import grouped_unseen_template_split, leave_one_standard_out


def test_unseen_template_split_has_no_group_leakage() -> None:
    records = [
        {"id": f"r{i}", "template_id": template}
        for i, template in enumerate(["A", "A", "B", "B", "C", "C", "D", "D"])
    ]
    train, test = grouped_unseen_template_split(records, holdout_fraction=0.25, seed=7)
    assert train and test
    assert {row["template_id"] for row in train}.isdisjoint({row["template_id"] for row in test})


def test_leave_one_standard_out_never_exposes_held_out_standard() -> None:
    records = [
        {"id": "1", "source_standard": "AAS"},
        {"id": "2", "source_standard": "OPCUA"},
        {"id": "3", "source_standard": "IEEE1451"},
    ]
    folds = leave_one_standard_out(records)
    assert set(folds) == {"AAS", "OPCUA", "IEEE1451"}
    for held_out, (train, test) in folds.items():
        assert all(row["source_standard"] != held_out for row in train)
        assert all(row["source_standard"] == held_out for row in test)
