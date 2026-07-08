import argparse

from tools_augmented import (
    get_fiscal_year_id,
    get_balance_thousands,
    calculate_percentage_change,
)


def main():
    """Derive the required answer through the augmented-tool API."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve the internal row id for fiscal-year 2011 (multi-hop step)
    # ------------------------------------------------------------------
    fy_id = get_fiscal_year_id(2011)

    # --------------------------------------------------------------
    # 2. Fetch opening and closing balances via the surrogate key
    # --------------------------------------------------------------
    opening_thousands = get_balance_thousands(fy_id, "opening")
    closing_thousands = get_balance_thousands(fy_id, "closing")

    # ----------------------------------------------
    # 3. Compute the percentage change (one decimal)
    # ----------------------------------------------
    pct_change = calculate_percentage_change(opening_thousands, closing_thousands)

    # ----------------------------------------------------
    # 4. Format exactly as required and persist to output
    # ----------------------------------------------------
    answer = f"{pct_change}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
