import argparse

# Import the richer, augmented toolset
from tools_augmented import (
    resolve_category_id,
    fetch_sensitivity_measure,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Derive the share of the 10% sensitivity amount that is equity-"
            "related for the year 2013 by orchestrating the augmented tools."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve human-readable names to internal `category_id`s.
    # ------------------------------------------------------------------
    equity_cat_id = resolve_category_id("equity")
    total_cat_id = resolve_category_id("total")

    # ------------------------------------------------------------------
    # 2. Fetch the 10% sensitivity amounts (in millions) for 2013.
    # ------------------------------------------------------------------
    equity_amount_2013 = fetch_sensitivity_measure(
        category_id=equity_cat_id, year=2013, measure="10pct"
    )
    total_amount_2013 = fetch_sensitivity_measure(
        category_id=total_cat_id, year=2013, measure="10pct"
    )

    # ------------------------------------------------------------------
    # 3. Compute the percentage (rounded to nearest integer).
    # ------------------------------------------------------------------
    answer = compute_percentage(equity_amount_2013, total_amount_2013)

    # ------------------------------------------------------------------
    # 4. Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
