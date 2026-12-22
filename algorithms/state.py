MASTERY_LEVELS = ("low", "medium", "high")


def mastery_from_results(results):
    """Map up to five recent correctness values to a documented mastery band."""
    values = [bool(value) for value in list(results)[:5]]
    if not values:
        return "medium"
    rate = sum(values) / len(values)
    if rate < 0.40:
        return "low"
    if rate < 0.80:
        return "medium"
    return "high"


def state_key(mastery, difficulty):
    if mastery not in MASTERY_LEVELS:
        raise ValueError("无效掌握程度")
    if difficulty not in (1, 2, 3):
        raise ValueError("难度必须在 1—3 之间")
    return f"{mastery}:{difficulty}"


def split_state(value):
    mastery, difficulty = value.split(":", 1)
    return mastery, int(difficulty)

