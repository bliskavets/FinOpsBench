import argparse
from typing import List, Tuple
from tools_augmented import (
    fetch_commitment_breakdown,
    fetch_commitment_summary,
)


def year_total(amounts: List[Tuple[str, float]]) -> float:
    """Helper: sum the component amounts for a fiscal year."""
    return sum(amt for _comp, amt in amounts)


def compute_percentage(year: str = "2016") -> str:
    """Compute the percentage of purchase commitments due in *year* over total.

    1. Retrieve the component-level breakdown for the requested *year*.
    2. Sum those components to obtain the year's obligation.
    3. Fetch the pre-calculated grand total from the summary table.
    4. Compute and round the percentage, returning it as a string like "31%".
    """
    # Step 1 & 2 – year obligation
    breakdown = fetch_commitment_breakdown(year)
    year_amount = year_total(breakdown)

    # Step 3 – grand total
    grand_total = fetch_commitment_summary("total")
    if grand_total == 0:
        raise ZeroDivisionError("Total commitments amount is zero; cannot compute percentage.")

    # Step 4 – percentage, rounded to nearest whole number
    pct = round(year_amount / grand_total * 100)
    return f"{int(pct)}%"


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) for: What percentage of total purchase commitments are due in 2016?"
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()