import argparse
from typing import List

# Import tools from tools.py
from tools import (
    get_available_rate_years,
    get_weighted_avg_risk_free_rate,
)

def calculate_percentage_change(new: float, old: float) -> float:
    """Return the percentage change from old to new (can be negative)."""
    return (new - old) / old * 100.0


def choose_years(years: List[int]):
    """Helper that ensures both 2007 and 2008 are present in the DB."""
    required = {2007, 2008}
    missing = required.difference(years)
    if missing:
        raise ValueError(f"Database is missing required years: {sorted(missing)}")


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage change in the weighted average risk-free interest rate from 2007 to 2008.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Discover which years are available (first hop)
    available_years = get_available_rate_years()
    choose_years(available_years)

    # 2. Retrieve the rates for the two years of interest (second + third hop)
    rate_2008 = get_weighted_avg_risk_free_rate(2008)
    rate_2007 = get_weighted_avg_risk_free_rate(2007)

    # 3. Calculate percentage change
    pct_change = calculate_percentage_change(rate_2008, rate_2007)

    # 4. Format as a percentage with one decimal place, retaining the sign
    answer = f"{pct_change:.1f}%"

    # 5. Persist answer
    with open(args.output, "w") as f:
        f.write(answer)

    # For debugging convenience, also print to stdout (harmless for evaluation scripts)
    print(answer)


if __name__ == "__main__":
    main()
