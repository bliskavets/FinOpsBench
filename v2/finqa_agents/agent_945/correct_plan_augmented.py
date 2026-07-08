import argparse
from pathlib import Path
from tools_augmented import (
    get_recent_years,
    get_quarterly_catastrophe_losses,
)


def annual_total_from_quarters(year: int) -> float:
    """Helper: sum quarterly catastrophe losses to obtain the annual figure."""
    quarters = get_quarterly_catastrophe_losses(year)
    if not quarters:
        raise ValueError(f"No quarterly catastrophe loss data available for year {year}.")
    return sum(loss for _q, loss in quarters)


def compute_total_last_n_years_via_quarters(n: int = 3) -> float:
    """Compute total pre-tax catastrophe losses for the most-recent *n* years.

    The calculation purposefully follows a *multi-hop* path:
      1. Use `get_recent_years` to discover which calendar years are relevant.
      2. For each such year, invoke `get_quarterly_catastrophe_losses` and sum
         the four quarterly values to obtain the annual figure.
      3. Aggregate the annual figures across the *n* years.
    """
    years = get_recent_years(n)
    total = 0.0
    for yr in years:
        annual = annual_total_from_quarters(yr)
        total += annual
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute the answer using the augmented toolset.")
    parser.add_argument("--output", type=Path, required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    answer_value = compute_total_last_n_years_via_quarters(3)
    answer_str = f"{answer_value}"

    # Ensure parent dir exists and write answer
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(answer_str)


if __name__ == "__main__":
    main()