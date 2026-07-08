import argparse
from tools import fetch_debt_maturity, calculate_relative_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Retrieve raw data from the database via the provided tool.
    # ------------------------------------------------------------------
    debt_2010 = fetch_debt_maturity(2010)
    debt_2006 = fetch_debt_maturity(2006)

    # ------------------------------------------------------------------
    # Step 2 – Compute the required percentage using the helper tool.
    # ------------------------------------------------------------------
    answer = calculate_relative_percentage(debt_2010, debt_2006)

    # ------------------------------------------------------------------
    # Step 3 – Persist the answer so the test harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
