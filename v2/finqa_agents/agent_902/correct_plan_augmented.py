import argparse
from pathlib import Path

# Import the higher-level abstractions that sit on top of the augmented DB
from tools_augmented import (
    list_plan_categories_by_status,
    get_metric_value,
    add_numbers,
)


FISCAL_YEAR = 2009  # The year referenced in the 10-K excerpt
APPROVAL_STATUS = "approved"  # We are only interested in plans that are approved


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the total number of equity compensation plans approved by security holders (augmented DB version)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Discover the relevant plan category (via an exploratory tool)
    # ------------------------------------------------------------------
    approved_categories = list_plan_categories_by_status(APPROVAL_STATUS)
    # According to the SEC filing there is only one approved category in 2009.
    # To keep the logic generic we still iterate and aggregate just in case.

    cumulative_total = 0

    for category in approved_categories:
        # --------------------------------------------------------------
        # Step 2 – Fetch the two numerical metrics we need for FY 2009.
        # --------------------------------------------------------------
        shares_to_be_issued = get_metric_value(
            plan_category=category,
            fiscal_year=FISCAL_YEAR,
            metric_name="shares_to_be_issued",
        )
        securities_remaining = get_metric_value(
            plan_category=category,
            fiscal_year=FISCAL_YEAR,
            metric_name="securities_remaining",
        )

        # --------------------------------------------------------------
        # Step 3 – Aggregate via the dedicated arithmetic tool. This
        #          enforces a multi-hop chain instead of in-line math.
        # --------------------------------------------------------------
        category_total = add_numbers(shares_to_be_issued, securities_remaining)
        cumulative_total = add_numbers(cumulative_total, category_total)

    # ------------------------------------------------------------------
    # Step 4 – Persist the final answer so the evaluation harness can read
    #          it later on.
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(cumulative_total), encoding="utf-8")


if __name__ == "__main__":
    main()
