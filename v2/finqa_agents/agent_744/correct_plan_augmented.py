import argparse

# Import only the high-level abstractions exposed in tools_augmented.py
from tools_augmented import (
    get_snapshot_balance,     # point-in-time balance
    get_year_end_balance,     # 31-Dec convenience helper
    compute_absolute_difference,  # generic math helper
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the change in liability balance during fiscal-year 2014 using the augmented tool-set.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the liability type relevant to the question.
    #    From the narrative we know the metric is ‘exit_cost’ liabilities.
    # ------------------------------------------------------------------
    liability_type = "exit_cost"

    # ------------------------------------------------------------------
    # 2) Obtain the opening balance for 2014.
    #    The augmented DB stores 31-Dec snapshots of the prior year, which
    #    serve as the opening balance of the following year.
    #    Opening 2014 ≙ snapshot dated 2013-12-31.
    # ------------------------------------------------------------------
    opening_2014 = get_snapshot_balance(liability_type, "2013-12-31")

    # ------------------------------------------------------------------
    # 3) Obtain the closing balance for 2014 (31-Dec-2014 convenience helper).
    # ------------------------------------------------------------------
    closing_2014 = get_year_end_balance(liability_type, 2014)

    # ------------------------------------------------------------------
    # 4) Compute the absolute year-over-year change.
    # ------------------------------------------------------------------
    change_2014 = compute_absolute_difference(opening_2014, closing_2014)

    # ------------------------------------------------------------------
    # 5) Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(change_2014))


if __name__ == "__main__":
    main()
