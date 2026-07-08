import argparse
import statistics

# Import tools from tools.py
from tools import (
    list_available_years_for_commercial_mortgage_obligations,
    get_dec31_commercial_mortgage_obligation_balance,
)

def fetch_required_balances():
    """Retrieve the December-31 balances for 2014 and 2013 using the helper tools.

    Returns
    -------
    list[float]
        List containing the balances for 2014 and 2013 (in that order).
    """
    # The question explicitly asks for 2014 and 2013, but we obtain the list of
    # available years first so our logic is not hard-coded to two specific
    # entries.  We then filter for the two target years.
    available_years = list_available_years_for_commercial_mortgage_obligations()

    target_years = [2014, 2013]
    missing = [y for y in target_years if y not in available_years]
    if missing:
        raise RuntimeError(f"Required year(s) {missing} not present in the database.")

    # Pull the balances for each target year.
    balances = [get_dec31_commercial_mortgage_obligation_balance(y) for y in target_years]
    return balances

def compute_average_balance(values):
    """Compute the arithmetic mean of two numeric balances."""
    return statistics.mean(values)

def main():
    parser = argparse.ArgumentParser(description="Correct plan: compute average December-31 balances for commercial mortgage recourse obligations (2014 & 2013).")
    parser.add_argument("--output", required=True, help="File path where the final answer will be written.")
    args = parser.parse_args()

    balances = fetch_required_balances()
    avg_balance = compute_average_balance(balances)

    # According to the scenario we need to report the answer as an integer with no
    # decimals (34).
    answer = str(int(round(avg_balance)))

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
