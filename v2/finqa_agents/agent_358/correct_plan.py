import argparse
import sys

from tools import get_asset_allocation_percent, calculate_percent_change

def main(output_path: str, db_path: str = "synthetic_finance.db"):
    """Derive the percent increase in the pension plan's debt-securities allocation
    from 2017 to 2018 using the helper tools that abstract database access.
    The result is written to *output_path* as a plain string such as "75%".
    """
    # Step 1: retrieve the two percentages via the abstraction layer.
    pct_2018 = get_asset_allocation_percent(2018, "debt securities", db_path=db_path)
    pct_2017 = get_asset_allocation_percent(2017, "debt securities", db_path=db_path)

    # Step 2: compute the percentage change.
    increase = calculate_percent_change(pct_2018, pct_2017)

    # Step 3: round to the nearest integer — the statements use whole percents.
    answer = f"{round(increase)}%"

    # Persist the answer so the evaluation harness can read it.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the percent increase in debt-securities allocation.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    # Allow overriding DB path for testing, though the default points to the synthetic DB.
    parser.add_argument("--db_path", default="synthetic_finance.db", help="Path to the synthetic finance SQLite DB.")
    args = parser.parse_args()

    try:
        main(args.output, db_path=args.db_path)
    except Exception as exc:
        # Propagate errors so the CI harness notices issues.
        sys.stderr.write(str(exc) + "\n")
        sys.exit(1)