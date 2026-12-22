import random

import pytest

from algorithms.q_learning import apply_action, choose_action, get_q_values, update_q_value
from algorithms.reward import calculate_reward
from algorithms.state import mastery_from_results, split_state, state_key
from database.models import create_user


@pytest.mark.parametrize(
    "values, expected",
    [([], "medium"), ([0], "low"), ([1, 0, 0, 0, 0], "low"), ([1, 1, 0, 0, 0], "medium"), ([1, 1, 1, 1, 0], "high"), ([1], "high")],
)
def test_mastery_state_boundaries(values, expected):
    assert mastery_from_results(values) == expected


def test_state_key_round_trip():
    assert split_state(state_key("high", 3)) == ("high", 3)


def test_greedy_action_chooses_maximum():
    action = choose_action({"decrease": 0.1, "stay": 0.8, "increase": -0.2}, 0, random.Random(4))
    assert action == "stay"


def test_epsilon_one_explores_reproducibly():
    first = choose_action({"decrease": 10, "stay": 0, "increase": 0}, 1, random.Random(7))
    second = choose_action({"decrease": 10, "stay": 0, "increase": 0}, 1, random.Random(7))
    assert first == second


@pytest.mark.parametrize(
    "difficulty,action,expected",
    [(1, "decrease", 1), (1, "increase", 2), (2, "stay", 2), (3, "increase", 3), (3, "decrease", 2)],
)
def test_difficulty_boundaries(difficulty, action, expected):
    assert apply_action(difficulty, action) == expected


def test_reward_rewards_consistent_adjustment():
    assert calculate_reward(True, "high", "increase", 2) == 1.5
    assert calculate_reward(False, "low", "decrease", 2) == -0.5
    assert calculate_reward(True, "medium", "stay", 2) == 1.3
    assert calculate_reward(True, "high", "decrease", 2) == 0.6


def test_boundary_action_has_penalty():
    assert calculate_reward(True, "high", "increase", 3) == 1.3


def test_q_update_formula_and_persistence(app):
    with app.app_context():
        user_id = create_user("算法测试")
        old, new = update_q_value(user_id, "numbers", ("medium", 1), "stay", 1.3, ("high", 1), alpha=.2, gamma=.9)
        assert old == pytest.approx(.2)
        assert new == pytest.approx(.456)
        assert get_q_values(user_id, "numbers", "medium", 1)["stay"] == pytest.approx(.456)


def test_cold_start_priors_make_progression_explainable(app):
    with app.app_context():
        user_id = create_user("先验测试")
        assert max(get_q_values(user_id, "numbers", "low", 2), key=get_q_values(user_id, "numbers", "low", 2).get) == "decrease"
        assert max(get_q_values(user_id, "numbers", "medium", 2), key=get_q_values(user_id, "numbers", "medium", 2).get) == "stay"
        assert max(get_q_values(user_id, "numbers", "high", 2), key=get_q_values(user_id, "numbers", "high", 2).get) == "increase"


def test_q_values_are_isolated_by_user_and_category(app):
    with app.app_context():
        user_a = create_user("甲")
        user_b = create_user("乙")
        update_q_value(user_a, "numbers", ("medium", 1), "stay", 1, ("medium", 1))
        assert get_q_values(user_a, "numbers", "medium", 1)["stay"] != 0
        assert get_q_values(user_b, "numbers", "medium", 1)["stay"] == pytest.approx(.2)
        assert get_q_values(user_a, "language", "medium", 1)["stay"] == pytest.approx(.2)

