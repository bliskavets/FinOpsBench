import argparse, os

from tools_augmented import (
    describe_quarter_by_end_date,
    list_months_for_quarter,
    total_shares_repurcased_for_month,
    floor_average,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the average number of shares repurchased per month "
            "for the 3-month period (quarter) ending 2016-12-31 using the "
            "high-level tools that operate on the augmented synthetic DB."
        )
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be stored as plain text."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the quarter that ended on 2016-12-31 and fetch its id
    # ------------------------------------------------------------------
    quarter_info = describe_quarter_by_end_date("2016-12-31")
    if quarter_info is None:
        raise RuntimeError("Quarter ending 2016-12-31 not found in DB – cannot proceed.")
    q_id = quarter_info["id"]

    # ------------------------------------------------------------------
    # 2) Enumerate the fiscal months that compose that quarter
    # ------------------------------------------------------------------
    months = list_months_for_quarter(q_id)
    if not months:
        raise RuntimeError("No fiscal months found for the target quarter – data corruption?")

    # ------------------------------------------------------------------
    # 3) For each fiscal month, obtain the *total* shares repurchased
    # ------------------------------------------------------------------
    shares_by_month = [
        total_shares_repurcased_for_month(m["id"]) for m in months
    ]

    # ------------------------------------------------------------------
    # 4) Compute the floor-average (integer) across the three months
    # ------------------------------------------------------------------
    avg_shares = floor_average(shares_by_month)

    # ------------------------------------------------------------------
    # 5) Persist result so the evaluation harness can compare outputs
    # ------------------------------------------------------------------
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as f:
        f.write(str(avg_shares))


if __name__ == "__main__":
    main()
