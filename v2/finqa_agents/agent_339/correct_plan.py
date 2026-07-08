import argparse
from pathlib import Path

from tools import (
    list_marketable_security_categories,
    get_security_cost,
    get_security_fair_value,
)


def compute_total_gain_or_loss() -> float:
    """Aggregate cost and fair-value of all securities and return the gain/loss."""
    total_cost = 0.0
    total_fair_value = 0.0

    # 1-hop: obtain every category, then 2-hop per category to fetch its cost and FV
    categories = list_marketable_security_categories()
    for cat in categories:
        total_cost += get_security_cost(cat)
        total_fair_value += get_security_fair_value(cat)

    gain_loss = total_fair_value - total_cost
    # Round to one decimal place, as the reporting convention in scenario
    return round(gain_loss, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_total_gain_or_loss()

    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
