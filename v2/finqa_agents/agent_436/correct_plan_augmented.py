import argparse
from tools_augmented import (
    get_plan_id_by_category,
    list_available_years,
    fetch_shares,
    fetch_weighted_price,
    compute_plan_dollar_value,
    convert_to_millions,
)

# ---------------------------------------------------------------------------
# Constants for the financial disclosure we are analysing
# ---------------------------------------------------------------------------
PLAN_CATEGORY = "equity compensation plans approved by security holders"
TARGET_DISCLOSURE_YEAR = 2014  # per Form 10-K excerpt


def main(output_path: str):
    """Derive the answer (value in millions) using the *augmented* tool set."""

    # ------------------------------------------------------------------
    # 1. Locate the relevant plan row and obtain its internal ID.
    # ------------------------------------------------------------------
    plan_id = get_plan_id_by_category(PLAN_CATEGORY)
    if plan_id is None:
        raise RuntimeError(f"Plan category '{PLAN_CATEGORY}' not found in database.")

    # ------------------------------------------------------------------
    # 2. Confirm that the disclosure year we need (2014) exists.
    #    If the year is missing we surface an error so that the failure
    #    is explicit rather than silently returning an incorrect answer.
    # ------------------------------------------------------------------
    available_years = list_available_years(plan_id)
    if TARGET_DISCLOSURE_YEAR not in available_years:
        raise RuntimeError(
            f"Year {TARGET_DISCLOSURE_YEAR} not available for plan '{PLAN_CATEGORY}'."
        )

    # ------------------------------------------------------------------
    # 3. Fetch the granular metrics for that year.
    # ------------------------------------------------------------------
    shares = fetch_shares(plan_id, TARGET_DISCLOSURE_YEAR)
    if shares is None:
        raise RuntimeError("Missing 'shares' metric – cannot proceed.")

    price = fetch_weighted_price(plan_id, TARGET_DISCLOSURE_YEAR)
    if price is None:
        raise RuntimeError("Missing 'weighted price' metric – cannot proceed.")

    # ------------------------------------------------------------------
    # 4. Perform financial computations.
    # ------------------------------------------------------------------
    dollar_value = compute_plan_dollar_value(shares, price)
    value_millions = convert_to_millions(dollar_value, decimals=1)

    # ------------------------------------------------------------------
    # 5. Persist the final answer.
    # ------------------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(f"{value_millions}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute equity plan value (augmented version)")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)
