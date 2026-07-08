import argparse
from tools_augmented import (
    list_report_ids,
    get_item_names_by_category,
    sum_items,
    get_debt_value,
    compute_total,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute 2017 ending total liquid assets as a percent of total senior & subordinated debt (augmented DB edition)"
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # ------------------------------
    # 1) Identify the right reports
    # ------------------------------
    #   – FY report will contain the balance-sheet items (liquid assets)
    #   – 12-31 period report will have the year-end debt lines
    #   There should be exactly one of each but we will be defensive and pick the
    #   first if multiple exist.
    # ------------------------------
    fy_reports = list_report_ids(2017, period="FY")
    if not fy_reports:
        raise RuntimeError("FY report for 2017 not found")
    fy_report_id = fy_reports[0]

    eoy_reports = list_report_ids(2017, period="12-31")
    if not eoy_reports:
        raise RuntimeError("12-31 report for 2017 not found")
    eoy_report_id = eoy_reports[0]

    # ------------------------------
    # 2) Compute total liquid assets
    # ------------------------------
    liquid_item_names = get_item_names_by_category("Liquid Asset")
    total_liquid_assets = sum_items(fy_report_id, liquid_item_names)

    # ------------------------------
    # 3) Fetch senior & subordinated debt values and sum them
    # ------------------------------
    senior_debt = get_debt_value(eoy_report_id, "Senior")
    subordinated_debt = get_debt_value(eoy_report_id, "Subordinated")
    total_debt = compute_total([senior_debt, subordinated_debt])

    # ------------------------------
    # 4) Express as a percentage (rounded to nearest whole number)
    # ------------------------------
    answer = compute_percentage(total_liquid_assets, total_debt, precision=0)

    # ------------------------------
    # 5) Persist result
    # ------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
