import argparse

from tools_augmented import (
    search_investments_by_substring,
    list_years_available,
    get_metric_value_millions,
    compute_ratio,
)

# ---------------------------------------------------------------------------
# correct_plan_augmented.py
# ---------------------------------------------------------------------------
# Implements the *reference* multi-hop solution for the augmented environment.
# The logic intentionally chains several tool calls so that evaluators can
# verify that every necessary capability is exposed through the public API.
# ---------------------------------------------------------------------------

TARGET_INVESTMENT_KEY = "bm&fbovespa"  # lowercase substring uniquely identifies target
TARGET_YEAR = 2012


def find_canonical_investment_name() -> str:
    """Locate the stored investment name that matches the key substring."""
    matches = search_investments_by_substring(TARGET_INVESTMENT_KEY)
    if not matches:
        raise ValueError("Target investment not found via substring search.")
    # In this synthetic data set the substring is unique, so we take the first.
    return matches[0]


def ensure_year_available(name: str, year: int):
    years = list_years_available(name)
    if year not in years:
        raise ValueError(f"Year {year} not available for investment '{name}'.")


def get_required_metrics(name: str, year: int):
    cost_basis = get_metric_value_millions(name, year, "cost_basis")
    fair_value = get_metric_value_millions(name, year, "fair_value")
    if cost_basis is None or fair_value is None:
        raise ValueError("Required metric missing in database.")
    return cost_basis, fair_value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Identify the canonical investment name.
    investment_name = find_canonical_investment_name()

    # Step 2: Verify data exists for the target year.
    ensure_year_available(investment_name, TARGET_YEAR)

    # Step 3: Pull the two numeric inputs.
    cost_basis, fair_value = get_required_metrics(investment_name, TARGET_YEAR)

    # Step 4: Compute and *format* the ratio with two-decimal precision.
    answer_str = compute_ratio(fair_value, cost_basis, precision=2)

    # Step 5: Persist result for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
