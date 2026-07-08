import argparse

# Import the abstractions (tools) that read from the synthetic DB
from tools import (
    get_unrecognized_compensation_musd,
    get_nonvested_shares_thousand,
    convert_musd_to_usd,
    convert_thousand_to_units,
)


REPORT_DATE = "2009-12-31"
AWARD_TYPE = "performance_retention"


def main():
    parser = argparse.ArgumentParser(description="Compute remaining compensation expense per share.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # Step 1: fetch the total un-recognized compensation (in millions of USD)
    unrec_comp_musd = get_unrecognized_compensation_musd(REPORT_DATE, AWARD_TYPE)

    # Step 2: convert it to plain USD
    unrec_comp_usd = convert_musd_to_usd(unrec_comp_musd)

    # Step 3: fetch the count of non-vested shares (in thousands)
    shares_thousand = get_nonvested_shares_thousand(REPORT_DATE, AWARD_TYPE)

    # Step 4: convert it to individual share units
    shares_units = convert_thousand_to_units(shares_thousand)

    if shares_units == 0:
        raise ZeroDivisionError("Number of shares is zero – cannot compute per-share amount.")

    # Step 5: compute the per-share remaining compensation expense
    per_share_usd = unrec_comp_usd / shares_units

    # Round to two decimal places to match typical financial presentation
    answer = f"{per_share_usd:.2f}"

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
