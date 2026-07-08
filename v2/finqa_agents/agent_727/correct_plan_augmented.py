import argparse

# Tools from the *augmented* toolkit
from tools_augmented import (
    list_capex_categories_by_bucket,
    get_capex_amount_usd,
)


def compute_percentage(numerator: int, denominator: int) -> float:
    """Return numerator / denominator as a percentage rounded to 1 decimal."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    return round(numerator / denominator * 100, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    YEAR = 2002
    BUCKET = "capital"  # We know the relevant CAPEX categories are stored under this bucket

    # ------------------------------------------------------------------
    # Step-1: Discover which categories are present for the chosen year & bucket.
    # ------------------------------------------------------------------
    categories = list_capex_categories_by_bucket(YEAR, BUCKET)

    # Sanity-check that we have the expected categories; bail early if not.
    if "leasing costs" not in [c.lower() for c in categories]:
        raise RuntimeError("'Leasing costs' category missing – DB content unexpected.")
    if "totals" not in [c.lower() for c in categories]:
        raise RuntimeError("'Totals' category missing – DB content unexpected.")

    # ------------------------------------------------------------------
    # Step-2: Retrieve the monetary figures (amounts are in *thousands of USD*).
    # ------------------------------------------------------------------
    leasing_amount = get_capex_amount_usd(YEAR, "leasing costs")
    total_amount = get_capex_amount_usd(YEAR, "totals")

    # ------------------------------------------------------------------
    # Step-3: Convert to percentage.
    # ------------------------------------------------------------------
    percent = compute_percentage(leasing_amount, total_amount)
    answer = f"{percent}%"  # Expected output format

    # ------------------------------------------------------------------
    # Step-4: Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
