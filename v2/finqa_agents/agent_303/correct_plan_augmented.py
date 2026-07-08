import argparse

from tools_augmented import (
    get_primary_collateral_category,
    fetch_collateral_record,
    convert_to_billions,
    calculate_percent_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent change in collateral (augmented DB/tools version)."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  Discover the relevant collateral category programmatically
    # ------------------------------------------------------------------
    target_category = get_primary_collateral_category()

    # ------------------------------------------------------------------
    # Step-2  Pull raw records for 2008 and 2009
    # ------------------------------------------------------------------
    amount_2008, unit_2008 = fetch_collateral_record(target_category, 2008)
    amount_2009, unit_2009 = fetch_collateral_record(target_category, 2009)

    # ------------------------------------------------------------------
    # Step-3  Normalise units so both numbers are in **billions** USD
    # ------------------------------------------------------------------
    collateral_2008_bln = convert_to_billions(amount_2008, unit_2008)
    collateral_2009_bln = convert_to_billions(amount_2009, unit_2009)

    # ------------------------------------------------------------------
    # Step-4  Compute percentage change (rounded to 1 decimal place)
    # ------------------------------------------------------------------
    pct_change = calculate_percent_change(collateral_2009_bln, collateral_2008_bln)

    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
