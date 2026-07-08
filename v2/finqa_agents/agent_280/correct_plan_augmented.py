import argparse

from tools_augmented import (
    get_fiscal_year_id,
    get_depreciation_category_id,
    get_depreciation_amount,
)


def compute_how_much_bigger_for_2009() -> str:
    """Return the percentage describing **how much bigger** the *additions*
    are in comparison with the *deductions* **during 2009**.

    The augmented schema stores the in-year movements (additions / deductions)
    **under the fiscal year immediately *preceding* the calendar year in
    question**.  Therefore, to get the 2009 movements we must look at the row
    keyed by fiscal year *2008*.
    """
    # -------------------------------------------------------
    # 1. Resolve business keys -> primary keys (2 tool hops)
    # -------------------------------------------------------
    fy_2008_id = get_fiscal_year_id(2008)  # movements *during 2009*
    additions_cat_id = get_depreciation_category_id("additions")
    deductions_cat_id = get_depreciation_category_id("deductions")

    # -------------------------------------------------------
    # 2. Fetch the monetary amounts (two more tool hops)
    # -------------------------------------------------------
    additions = get_depreciation_amount(fy_2008_id, additions_cat_id)
    deductions = get_depreciation_amount(fy_2008_id, deductions_cat_id)

    if deductions == 0:
        raise ZeroDivisionError("Deductions amount is zero – cannot compute percentage.")

    percent = int(((additions / deductions) - 1) * 100)
    return f"{percent}%"


# ---------------------------------------------------------------------------
# CLI entry-point (required by the evaluation harness)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the answer and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()

    answer = compute_how_much_bigger_for_2009()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()