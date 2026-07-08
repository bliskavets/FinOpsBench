import argparse
from tools import get_beginning_balance, get_ending_balance


def compute_percentage_change(beginning: int, ending: int) -> str:
    """Return percentage change from beginning to ending rounded to one decimal place as a string with a percent sign."""
    if beginning == 0:
        raise ZeroDivisionError("Beginning balance is zero; cannot compute percentage change.")
    pct = (ending - beginning) / beginning * 100.0
    # round to one decimal place
    return f"{round(pct, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Calculate percentage change in valuation allowance roll-forward for 2017 using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    target_year = 2017

    beginning_balance = get_beginning_balance(target_year)
    ending_balance = get_ending_balance(target_year)

    if beginning_balance is None or ending_balance is None:
        raise ValueError(f"Balances for year {target_year} not found in the database. Beginning: {beginning_balance}, Ending: {ending_balance}")

    answer = compute_percentage_change(beginning_balance, ending_balance)

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
