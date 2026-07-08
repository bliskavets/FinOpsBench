import argparse

from tools_augmented import compute_year_end_balance, compute_percentage_change


def main():
    """Derive the % decrease in valuation allowance from 2011 to 2012 using
    the higher-level abstractions that operate on the augmented DB.
    """
    parser = argparse.ArgumentParser(description="Compute valuation-allowance percentage change (augmented path)")
    parser.add_argument("--output", required=True, help="Destination file for the final answer")
    args = parser.parse_args()

    # STEP 1: Obtain the year-end balances for the two relevant years via the DB-backed tool.
    balance_2011 = compute_year_end_balance(2011)
    balance_2012 = compute_year_end_balance(2012)

    # STEP 2: Translate the two raw balances into a percentage change value.
    pct_change = compute_percentage_change(balance_2011, balance_2012)

    # STEP 3: Format exactly as in the ground-truth answer (one decimal place, explicit sign for negatives)
    answer = f"{pct_change:.1f}%"
    if pct_change < 0 and not answer.startswith("-"):
        answer = "-" + answer  # ensure minus sign when formatting yields something like "0.0%"

    # STEP 4: Persist the result for the evaluation harness.
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
