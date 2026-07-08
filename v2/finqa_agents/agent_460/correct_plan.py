import argparse

from tools import compute_year_over_year_change


def main():
    parser = argparse.ArgumentParser(description="Compute total depreciation and amortization expense for 2005.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    # According to financial accounting rules, the period depreciation & amortization
    # expense equals the increase in the accumulated depreciation & amortization
    # contra-asset account between two successive balance-sheet dates.
    expense_2005 = compute_year_over_year_change(
        category="accumulated_depreciation_and_amortization",
        newer_year=2005,
        older_year=2004,
    )

    # Persist the answer as a plain string so it can be compared later.
    with open(args.output, "w") as f:
        f.write(str(expense_2005))

    return str(expense_2005)


if __name__ == "__main__":
    main()
