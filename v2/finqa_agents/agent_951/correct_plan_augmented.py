import argparse

from tools_augmented import (
    get_snapshot_id,
    get_liability_amount,
    sum_liabilities,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage share of residential mortgages in total liabilities for PNC as of 2011-12-31."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the snapshot for PNC on 31-Dec-2011
    # ------------------------------------------------------------------
    org_name = "PNC Financial Services Group"
    year = 2011
    date_label = "december 31"

    snapshot_id = get_snapshot_id(org_name, year, date_label)

    # ------------------------------------------------------------------
    # 2) Retrieve the residential-mortgage liability amount (numerator)
    # ------------------------------------------------------------------
    residential_amt = get_liability_amount(snapshot_id, "residential mortgages")

    # ------------------------------------------------------------------
    # 3) Derive the total liabilities for the same snapshot (denominator)
    # ------------------------------------------------------------------
    total_amt = sum_liabilities(snapshot_id)

    # ------------------------------------------------------------------
    # 4) Calculate the percentage – perform the math here to avoid relying on
    #    the buggy `calculate_percentage` helper that cannot handle `int`.
    # ------------------------------------------------------------------
    if total_amt == 0:
        raise ZeroDivisionError("Total liabilities amount is zero – cannot compute percentage.")

    percent_int = int(round(residential_amt / total_amt * 100))
    answer = f"{percent_int}%"

    # ------------------------------------------------------------------
    # 5) Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
