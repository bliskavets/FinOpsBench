import argparse

from tools import (
    fetch_year_end_unrecognized_tax_balance,
    compute_percentage_change,
)


def main():
    """Derive the required percentage change using the exposed tools."""
    parser = argparse.ArgumentParser(
        description="Compute percentage change of unrecognized tax benefits at year end between 2017 and 2018 by orchestrating available tools."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be stored.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Obtain the year-end balances through the database abstraction.
    # ------------------------------------------------------------------
    balance_2017 = fetch_year_end_unrecognized_tax_balance(2017)
    balance_2018 = fetch_year_end_unrecognized_tax_balance(2018)

    # ------------------------------------------------------------------
    # Step 2: Calculate the percentage change using the dedicated helper.
    # ------------------------------------------------------------------
    answer = compute_percentage_change(balance_2017, balance_2018)

    # ------------------------------------------------------------------
    # Step 3: Persist the answer for evaluation.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)

    # Return the answer so that it can be used programmatically if needed.
    return answer


if __name__ == "__main__":
    main()