import argparse

from tools import (
    get_unrecognized_tax_benefits,
    get_interest_and_penalties_liability,
)


def compute_percentage(part: float, whole: float) -> str:
    """Return percentage string rounded to nearest whole number, e.g. '18%'."""
    if whole == 0:
        raise ZeroDivisionError("Whole value for percentage computation is zero.")
    pct = (part / whole) * 100
    return f"{round(pct)}%"


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that utilises tools to compute requested percentage."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    # Step 1: obtain core figures for 2007-12-31 via provided tools
    as_of_date = "2007-12-31"
    total_unrecognized = get_unrecognized_tax_benefits(as_of_date)
    interest_penalties = get_interest_and_penalties_liability(as_of_date)

    # Step 2: compute the percentage share
    answer = compute_percentage(interest_penalties, total_unrecognized)

    # Step 3: persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()