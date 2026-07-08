import argparse
import os
from tools_augmented import (
    get_balances_across_years,
    calculate_average,
)

# ---------------------------------------------------------------------------
# Constants describing the task at hand
# ---------------------------------------------------------------------------
CONTRACT_NAME = "interest rate swaps"  # Human-readable contract label stored in DB
METRIC = "aocl"                        # Accumulated Other Comprehensive Loss
YEARS_OF_INTEREST = [2009, 2008]        # Years we need to average (order irrelevant)


def main():
    parser = argparse.ArgumentParser(
        description="Compute average AOCL balance for interest rate swaps (2009 & 2008) using augmented tools.")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve AOCL balances *for all available years* for the contract.
    # ------------------------------------------------------------------
    year_to_balance = get_balances_across_years(CONTRACT_NAME, metric=METRIC)

    # ------------------------------------------------------------------
    # 2. Extract the balances pertaining only to the requested years.
    # ------------------------------------------------------------------
    try:
        balances_needed = [year_to_balance[yr] for yr in YEARS_OF_INTEREST]
    except KeyError as e:
        raise KeyError(f"Missing AOCL balance for year {e.args[0]} in the DB.")

    # ------------------------------------------------------------------
    # 3. Compute the arithmetic average via the provided helper.
    # ------------------------------------------------------------------
    average_balance = calculate_average(balances_needed)

    # ------------------------------------------------------------------
    # 4. Persist the result as a plain string (exact format required by tests).
    # ------------------------------------------------------------------
    # Ensure output directory exists if a path like 'results/output.txt' is passed
    output_dir = os.path.dirname(args.output)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    with open(args.output, "w") as f:
        f.write(str(average_balance))


if __name__ == "__main__":
    main()
