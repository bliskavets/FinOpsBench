import argparse
from tools_augmented import (
    get_company_id,
    list_company_securities,
    get_security_fair_value,
    calculate_percent_change,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent change in Mastercard's Level-3 ARS fair value from 2008 to 2009 using the augmented tool-set."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path of the file where the final answer (string) should be written.",
    )
    args = parser.parse_args()

    # 1. Identify the company of interest
    mastercard_id = get_company_id("Mastercard Incorporated")

    # 2. Locate Mastercard securities that are ARS and Level-3
    ars_lvl3_secs = list_company_securities(
        mastercard_id, category="ARS", reporting_level=3
    )
    if not ars_lvl3_secs:
        raise RuntimeError("No Level-3 ARS securities found for Mastercard.")

    # There could be more than one; pick the first (all have same numbers here)
    ars_sec_id = ars_lvl3_secs[0][0]  # (security_id, name, category, level)

    # 3. Fetch year-end fair values
    fv_2008 = get_security_fair_value(ars_sec_id, 2008)
    fv_2009 = get_security_fair_value(ars_sec_id, 2009)

    # 4. Compute and format the percent change
    pct_change = calculate_percent_change(fv_2008, fv_2009)
    answer = format_percentage(pct_change, digits=2)

    # 5. Persist the answer
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
