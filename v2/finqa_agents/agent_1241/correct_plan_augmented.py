import argparse

from tools_augmented import (
    get_fiscal_year_id,
    get_award_category_id,
    get_action_id,
    get_award_shares_thousands,
    action_aliases,
    calculate_percentage_change,
    format_as_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the final answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve all surrogate IDs that will be required to query the
    #    fact table.  This explicit resolution step – although not strictly
    #    necessary (a higher-level helper exists) – illustrates how an agent
    #    could chain the low-level lookup tools together.
    # ------------------------------------------------------------------
    fiscal_year = 2013
    fy_id = get_fiscal_year_id(fiscal_year)

    category_name = "non-vested performance awards"
    cat_id = get_award_category_id(category_name)

    action_begin_id = get_action_id(action_aliases["beginning"])
    action_end_id = get_action_id(action_aliases["end"])

    # ------------------------------------------------------------------
    # 2) With the IDs in hand, pull the *shares_thousands* balances for both
    #    the beginning and the end of FY-2013.
    # ------------------------------------------------------------------
    shares_begin = get_award_shares_thousands(fy_id, cat_id, action_begin_id)
    shares_end = get_award_shares_thousands(fy_id, cat_id, action_end_id)

    # ------------------------------------------------------------------
    # 3) Compute the percent change and format it according to the reporting
    #    style used in the original annual-report excerpt.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(shares_begin, shares_end)
    answer = format_as_percentage(pct_change, round_to=0)

    # Persist the result so the evaluation harness can pick it up
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
