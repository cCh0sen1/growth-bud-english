import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from algorithms.q_learning import INITIAL_Q_PRIORS, apply_action, choose_action
from algorithms.reward import calculate_reward
from algorithms.state import mastery_from_results
from database.models import ACTIONS


def q_or_prior(q_table, state, action):
    return q_table.get((state, action), INITIAL_Q_PRIORS[state[0]][action])


def simulate(seed, steps, policy):
    rng = random.Random(seed)
    q = {}
    history = []
    difficulty = 1 if policy == "q_learning" else 2
    total_reward = 0.0
    trace = []
    for index in range(steps):
        level = mastery_from_results(reversed(history[-5:]))
        state = (level, difficulty)
        if policy == "q_learning":
            values = {action: q_or_prior(q, state, action) for action in ACTIONS}
            action = choose_action(values, epsilon=.15, rng=rng)
            next_difficulty = apply_action(difficulty, action)
        else:
            action, next_difficulty = "stay", 2
        # Synthetic learner: ability improves slowly; harder questions reduce success probability.
        ability = min(2.55, 1.15 + index / steps * 1.15)
        probability = max(.12, min(.92, .72 + (ability - next_difficulty) * .22))
        correct = int(rng.random() < probability)
        r = calculate_reward(bool(correct), level, action, difficulty)
        new_history = history + [correct]
        next_state = (mastery_from_results(reversed(new_history[-5:])), next_difficulty)
        if policy == "q_learning":
            old = q_or_prior(q, state, action)
            next_max = max(q_or_prior(q, next_state, item) for item in ACTIONS)
            q[(state, action)] = old + .2 * (r + .9 * next_max - old)
        history = new_history
        difficulty = next_difficulty
        total_reward += r
        trace.append({"step": index + 1, "difficulty": difficulty, "correct": correct, "action": action, "reward": r})
    return {
        "policy": policy,
        "steps": steps,
        "correct_count": sum(history),
        "accuracy": round(sum(history) / steps, 4),
        "cumulative_reward": round(total_reward, 3),
        "average_difficulty": round(sum(item["difficulty"] for item in trace) / steps, 3),
        "final_difficulty": difficulty,
        "trace": trace,
    }


def run_experiment(seed=2026, steps=200):
    return {
        "metadata": {
            "data_type": "模拟数据",
            "disclaimer": "仅用于验证程序逻辑和策略行为，不代表真实儿童实验效果。",
            "seed": seed,
            "steps": steps,
        },
        "results": [simulate(seed, steps, "q_learning"), simulate(seed, steps, "fixed_difficulty")],
    }


def main():
    parser = argparse.ArgumentParser(description="运行可重复的模拟学习策略对照实验")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--steps", type=int, default=200)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_experiment(args.seed, args.steps)
    output = args.output or Path(__file__).resolve().parents[1] / "outputs" / f"simulation_seed_{args.seed}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("模拟实验完成（模拟数据，不代表真实儿童实验结果）")
    for item in result["results"]:
        print(f"{item['policy']}: 正确率={item['accuracy']:.1%}, 累计奖励={item['cumulative_reward']}, 平均难度={item['average_difficulty']}")
    print(f"结果已写入：{output}")


if __name__ == "__main__":
    main()
