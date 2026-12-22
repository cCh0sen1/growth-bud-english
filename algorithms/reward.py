ACTION_BY_MASTERY = {
    "low": "decrease",
    "medium": "stay",
    "high": "increase",
}


def calculate_reward(is_correct, mastery, action, difficulty_before):
    """Reward correctness and a pedagogically consistent adjustment.

    Correctness supplies +1/-1. A matching adjustment adds 0.5 for low/high
    mastery or 0.3 for medium mastery. An inconsistent direction loses 0.4.
    Trying to move beyond a boundary loses 0.2 because it has no effect.
    """
    if mastery not in ACTION_BY_MASTERY:
        raise ValueError("无效掌握程度")
    if action not in ("decrease", "stay", "increase"):
        raise ValueError("无效动作")
    reward = 1.0 if is_correct else -1.0
    expected = ACTION_BY_MASTERY[mastery]
    if action == expected:
        reward += 0.3 if mastery == "medium" else 0.5
    else:
        reward -= 0.4
    if (difficulty_before == 1 and action == "decrease") or (
        difficulty_before == 3 and action == "increase"
    ):
        reward -= 0.2
    return round(reward, 3)

