import argparse
from typing import Dict, List

# Import the abstractions that are exposed to an agent / to this plan
from tools import (
    list_all_investments,
    get_investment_value,
    calculate_percentage_return,
)

START_DATE = "2010-12-31"
END_DATE = "2011-12-31"


def compute_first_year_returns() -> Dict[str, float]:
    """Return a mapping investment -> first-year percentage return."""
    returns: Dict[str, float] = {}

    for inv in list_all_investments():
        start_val = get_investment_value(inv, START_DATE)
        end_val = get_investment_value(inv, END_DATE)
        pct = calculate_percentage_return(start_val, end_val)
        returns[inv] = pct
    return returns


def pick_highest_return(pct_map: Dict[str, float]) -> float:
    """Given a mapping of returns, pick the numeric highest percentage value."""
    if not pct_map:
        raise ValueError("No returns were computed; database might be empty.")
    # Only the numeric value is needed for the final answer.
    return max(pct_map.values())


def format_percentage(value: float) -> str:
    """Turn a numeric percentage into a human-readable string like '62%'."""
    if value.is_integer():
        return f"{int(value)}%"
    # Keep one decimal place if it is not a whole number, strip trailing zeros.
    return f"{value:.1f}%".rstrip("0").rstrip(".") + "%"


def main(output_path: str):
    first_year_returns = compute_first_year_returns()
    highest = pick_highest_return(first_year_returns)
    answer = format_percentage(highest)

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Determine the highest first-year return across investments.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
