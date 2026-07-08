import argparse
from pathlib import Path

# Import the public abstractions over the augmented DB
from tools_augmented import (
    list_funded_years,
    list_unfunded_years,
    get_funded_contribution,
    get_unfunded_payment,
    add,
    percentage_increase,
)


TARGET_YEARS = (2012, 2013)

def main() -> None:
    """Derive the 2013 versus 2012 percentage increase using *only* the tools."""

    parser = argparse.ArgumentParser(
        description=(
            "Compute the % increase (2013 vs 2012) in the sum of cash "
            "contributions to funded plans and benefit payments for unfunded plans."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Verify that both tables contain the years we care about.
    # ---------------------------------------------------------------------
    funded_years   = set(list_funded_years())
    unfunded_years = set(list_unfunded_years())

    for yr in TARGET_YEARS:
        if yr not in funded_years:
            raise ValueError(f"Missing funded-plan figure for {yr} in DB.")
        if yr not in unfunded_years:
            raise ValueError(f"Missing unfunded-plan figure for {yr} in DB.")

    # ---------------------------------------------------------------------
    # 2. Retrieve the individual components for each year and build totals.
    # ---------------------------------------------------------------------
    totals = {}
    for yr in TARGET_YEARS:
        funded   = get_funded_contribution(yr)
        unfunded = get_unfunded_payment(yr)
        total    = add(funded, unfunded)  # combine via the provided arithmetic tool
        totals[yr] = total

    # ---------------------------------------------------------------------
    # 3. Calculate the percentage increase from 2012 → 2013.
    # ---------------------------------------------------------------------
    pct_increase = percentage_increase(totals[2013], totals[2012])

    # ---------------------------------------------------------------------
    # 4. Persist the answer in the expected string format (e.g., "293.71%").
    # ---------------------------------------------------------------------
    answer_str = f"{pct_increase}%"  # keep exactly two decimal places as returned by the tool
    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
