from benchmark.research.seeding import make_seed_plan


def test_seed_plan_is_reproducible_and_streams_are_distinct() -> None:
    first = make_seed_plan(master_seed=2026, replicates=30)
    second = make_seed_plan(master_seed=2026, replicates=30)
    assert first == second
    assert len(first) == 30
    assert len({item.generation_seed for item in first}) == 30
    assert len({item.hard_negative_seed for item in first}) == 30
    assert len({item.llm_seed for item in first}) == 30
    for item in first:
        assert len({item.generation_seed, item.hard_negative_seed, item.llm_seed, item.split_seed}) == 4
