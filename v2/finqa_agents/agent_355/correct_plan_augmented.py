import argparse
from tools_augmented import (
    list_allowance_type_codes,
    get_type_id,
    list_fiscal_years_for_type,
    get_allowance_balance,
    compute_average,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the average bad-debt allowance for the past three years "
            "using the augmented toolset."
        )
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the proper allowance code to work with.
    #    (We purposefully do not hard-code the ID so that we must use tools.)
    # ------------------------------------------------------------------
    available_codes = list_allowance_type_codes()
    if "BAD_DEBT" not in available_codes:
        raise RuntimeError("Expected 'BAD_DEBT' to exist among allowance types.")

    bad_debt_type_id = get_type_id("BAD_DEBT")

    # ------------------------------------------------------------------
    # 2. Discover all fiscal years that have BAD_DEBT balance entries, then
    #    pick the three most recent ones ("past three years").
    # ------------------------------------------------------------------
    years_desc = list_fiscal_years_for_type(bad_debt_type_id, descending=True)
    if len(years_desc) < 3:
        raise RuntimeError("Database must contain at least three years of BAD_DEBT data.")

    recent_three_years = years_desc[:3]

    # ------------------------------------------------------------------
    # 3. Fetch the year-end balance for each of those years.
    # ------------------------------------------------------------------
    balances = [
        get_allowance_balance(bad_debt_type_id, yr) for yr in recent_three_years
    ]

    # ------------------------------------------------------------------
    # 4. Compute the arithmetic mean (rounded to nearest integer) and output.
    # ------------------------------------------------------------------
    average_balance = compute_average(balances)

    with open(args.output, "w") as f:
        f.write(str(average_balance))


if __name__ == "__main__":
    main()