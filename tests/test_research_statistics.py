from benchmark.research.statistics import mean_ci


def test_student_t_ci_uses_replicates() -> None:
    ci = mean_ci([0.90, 0.92, 0.91, 0.93, 0.94])
    assert ci.n == 5
    assert ci.method == "student-t"
    assert ci.lower is not None and ci.lower < ci.mean < ci.upper
    assert round(ci.mean, 3) == 0.920


def test_single_replicate_does_not_fake_ci() -> None:
    ci = mean_ci([0.994])
    assert ci.lower is None
    assert ci.upper is None
    assert ci.method == "unavailable-single-replicate"
