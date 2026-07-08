import argparse

# Import augmented tool layer
from tools_augmented import (
    fetch_company_id,
    fetch_year_id,
    fetch_option_pricing,
    compute_percent_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Deterministic script that computes the percent change in fair value per option granted from 2015 to 2016 for Visa Inc., using the *augmented* tool layer."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the final answer should be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Resolve entity & time-dimension identifiers via the toolkit.
    # ------------------------------------------------------------------
    company_name = "Visa Inc."
    company_id = fetch_company_id(company_name)

    year_2015_id = fetch_year_id(2015)
    year_2016_id = fetch_year_id(2016)

    # ------------------------------------------------------------------
    # Step-2: Pull the actual metric values.
    # ------------------------------------------------------------------
    fv_2015 = fetch_option_pricing(company_id, year_2015_id)
    fv_2016 = fetch_option_pricing(company_id, year_2016_id)

    # ------------------------------------------------------------------
    # Step-3: Compute the percent change.
    # ------------------------------------------------------------------
    pct_raw = compute_percent_change(fv_2015, fv_2016)
    pct_formatted = f"{round(pct_raw, 1)}%"  # One-decimal formatting as in the expected answer

    # ------------------------------------------------------------------
    # Step-4: Persist the result.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(pct_formatted)


if __name__ == "__main__":
    main()
