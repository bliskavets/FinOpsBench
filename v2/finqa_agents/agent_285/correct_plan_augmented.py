import argparse
from tools_augmented import list_years_with_receivable_data, get_receivable_balance


def compute_combined_receivable_balance(start_year: int, end_year: int) -> int:
    """Compute the combined *Receivables* money-pool balance (in thousands)
    for fiscal years between *start_year* and *end_year* inclusive, using only
    the higher-level helper tools exposed in *tools_augmented.py*.

    The function purposefully follows a multi-hop approach:
    1. Discover which fiscal years inside the requested window actually have
       receivable data recorded (discovery hop).
    2. Fetch each year's balance individually (second hop per year).
    3. Aggregate the amounts to produce the final answer.
    """
    # 1. Discovery step – find all relevant years first.
    years_with_data = list_years_with_receivable_data(start_year, end_year)
    if not years_with_data:
        raise ValueError("No receivable data found in the specified interval.")

    # 2. Retrieve and sum the balances.
    total = 0
    for yr in years_with_data:
        balance = get_receivable_balance(yr)
        total += balance
    return total


def main():
    parser = argparse.ArgumentParser(
        description="Compute combined Receivables money-pool balance (in thousands) for 2013-2016 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File path to write the computed answer")
    args = parser.parse_args()

    combined_balance = compute_combined_receivable_balance(2013, 2016)

    # Write the answer as a plain string (no extra whitespace/newline)
    with open(args.output, "w") as f:
        f.write(str(combined_balance))


if __name__ == "__main__":
    main()
