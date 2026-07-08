import argparse
from tools_augmented import (
    list_report_types,
    list_years,
    get_annual_report_id,
    get_balance_sheet_amount,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover what kinds of reports exist – we expect to see 'annual'
    # ------------------------------------------------------------------
    available_report_types = list_report_types()
    if "annual" not in available_report_types:
        raise RuntimeError("The database does not contain annual reports – cannot proceed.")

    # ------------------------------------------------------------------
    # 2) Enumerate the years for which ANNUAL reports are available and
    #    confirm that both 2008 and 2009 are present.
    # ------------------------------------------------------------------
    annual_years = list_years("annual")
    for yr in (2008, 2009):
        if yr not in annual_years:
            raise RuntimeError(f"Required annual report for year {yr} is missing from the DB.")

    # ------------------------------------------------------------------
    # 3) Retrieve the report_id for each year's annual filing.
    # ------------------------------------------------------------------
    rid_2008 = get_annual_report_id(2008)
    rid_2009 = get_annual_report_id(2009)

    # ------------------------------------------------------------------
    # 4) Extract the dollar amounts of the Redeemable Non-controlling
    #    Interests (RNCI) line item from each report.
    # ------------------------------------------------------------------
    item_name = "redeemable_noncontrolling_interests"
    balance_2008 = get_balance_sheet_amount(rid_2008, item_name)
    balance_2009 = get_balance_sheet_amount(rid_2009, item_name)

    # ------------------------------------------------------------------
    # 5) Compute the year-over-year percentage change.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(balance_2008, balance_2009)

    # ------------------------------------------------------------------
    # 6) Format to one decimal place followed by a percent sign and persist.
    # ------------------------------------------------------------------
    answer = f"{pct_change:.1f}%"
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
