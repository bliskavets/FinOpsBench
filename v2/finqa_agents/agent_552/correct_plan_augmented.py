import argparse
from tools_augmented import (
    list_child_categories,
    get_loan_amount,
    sum_amounts,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File where the computed answer will be written"
    )
    args = parser.parse_args()

    INSTITUTION = "The Goldman Sachs Group, Inc."
    YEAR = 2016

    # ------------------------------------------------------------------
    # 1️⃣  Gather the component figures for the *part* of the ratio
    # ------------------------------------------------------------------
    # "Loans backed by commercial real estate" is *not* a leaf category in the
    # augmented DB.  Instead we must enumerate its direct children and aggregate
    # them.  This forces at least one extra reasoning hop for an agent.
    #
    # Step 1a – list direct sub-categories (leaf nodes)
    child_cats = list_child_categories("loans backed by commercial real estate")
    if not child_cats:
        raise RuntimeError("Expected child categories but none found – DB schema changed?")

    # Step 1b – sum their individual amounts to reconstruct the parent figure
    commercial_re_part = sum_amounts(INSTITUTION, child_cats, YEAR)

    # ------------------------------------------------------------------
    # 2️⃣  Obtain the *whole* (denominator): total loans receivable gross, 2016
    # ------------------------------------------------------------------
    total_loans_gross = get_loan_amount(
        INSTITUTION, "total loans receivable gross", YEAR
    )

    # ------------------------------------------------------------------
    # 3️⃣  Compute the percentage and format as an integer percent string
    # ------------------------------------------------------------------
    pct = compute_percentage(commercial_re_part, total_loans_gross, rounding="round")
    answer = f"{int(pct)}%"  # Expected to be "9%"

    # ------------------------------------------------------------------
    # 4️⃣  Persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()