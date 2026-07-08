import argparse

from tools_augmented import (
    list_available_fiscal_years,
    get_category_id_by_name,
    get_report_details_by_year,
    get_line_item_amount,
)


TARGET_CATEGORY_NAME = "Pretax Pension Expense"
TARGET_YEARS = [2009, 2010]


def main(output_path: str):
    """Compute the year-over-year decrease in pretax pension expense between
    2009 and 2010 using the higher-level abstractions offered in
    tools_augmented.py.  The procedure intentionally chains several tools —
    discover fiscal years ➜ map category name to ID ➜ locate report IDs ➜ fetch
    individual line-item amounts — to emulate a multi-hop reasoning flow that
    an LLM-agent would have to reproduce.
    """

    # ------------------------------------------------------------------
    # 1️⃣  Confirm both fiscal years are present in the database
    # ------------------------------------------------------------------
    available_years = set(list_available_fiscal_years())
    if not set(TARGET_YEARS).issubset(available_years):
        missing = set(TARGET_YEARS) - available_years
        raise ValueError(f"Missing financial reports for years: {sorted(missing)}")

    # ------------------------------------------------------------------
    # 2️⃣  Translate the human-readable category name into its internal ID
    # ------------------------------------------------------------------
    category_id = get_category_id_by_name(TARGET_CATEGORY_NAME)

    # ------------------------------------------------------------------
    # 3️⃣  For each target year, locate the report ID then fetch the expense
    # ------------------------------------------------------------------
    expenses = {}
    for year in TARGET_YEARS:
        report_meta = get_report_details_by_year(year)  # {'report_id': int, ...}
        report_id = report_meta["report_id"]
        amount_million = get_line_item_amount(report_id, category_id)
        expenses[year] = amount_million

    # ------------------------------------------------------------------
    # 4️⃣  Compute the decrease from 2009 ➜ 2010 (positive number expected)
    # ------------------------------------------------------------------
    decrease = expenses[2009] - expenses[2010]

    # ------------------------------------------------------------------
    # 5️⃣  Persist answer to the designated output file
    # ------------------------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(decrease))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Derive the YoY decrease in pretax pension expense using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path to the output file for the answer.")
    args = parser.parse_args()

    main(args.output)
