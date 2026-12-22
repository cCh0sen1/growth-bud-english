from scripts.simulate_experiment import run_experiment


def test_simulation_is_reproducible():
    first = run_experiment(seed=2026, steps=80)
    second = run_experiment(seed=2026, steps=80)
    assert first == second
    assert first["metadata"]["data_type"] == "模拟数据"
    assert {item["policy"] for item in first["results"]} == {"q_learning", "fixed_difficulty"}

