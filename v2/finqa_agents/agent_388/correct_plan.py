import argparse
from tools import (
    get_uncertain_tax_balance_start,
    get_uncertain_tax_balance_end,
)

def compute_percentage_change(start: float, end: float) -> float:
    """Return percent change from start -> end (positive means increase)."""
    if start == 0:
        raise ZeroDivisionError("Start value cannot be zero when computing percentage change.")
    return (end - start) / start * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute the 2015 percentage change in uncertain tax positions.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Retrieve the beginning and ending balances for 2015
    year = 2015
    start_balance = get_uncertain_tax_balance_start(year)
    end_balance = get_uncertain_tax_balance_end(year)

    # Step 2: Compute percentage change
    pct_change = compute_percentage_change(start_balance, end_balance)

    # Step 3: Format answer to one decimal place followed by percent sign
    answer_str = f"{pct_change:.1f}%"

    # Step 4: Persist answer
    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()