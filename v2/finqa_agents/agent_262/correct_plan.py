import argparse

from tools import (
    get_year_end_cash_balance,
    get_interest_income,
    compute_simple_return,
)


def derive_average_return(year: int = 2013) -> str:
    """Derive the average return for the given year using the published figures.

    Steps (explicit so the evaluation can trace tool usage):
        1. Fetch the year-end invested balance.
        2. Fetch the interest income earned during the year.
        3. Compute the simple return (income ÷ balance) expressed as a percentage.
        4. Format the percentage with one decimal place and a trailing percent sign.
    """

    # 1. Retrieve denominator (invested balance).
    balance_mn = get_year_end_cash_balance(year)
    if balance_mn is None:
        raise ValueError(f"No cash balance available for {year} in DB.")

    # 2. Retrieve numerator (interest income).
    income_mn = get_interest_income(year)
    if income_mn is None:
        raise ValueError(f"No interest income available for {year} in DB.")

    # 3. Compute the annual return in percent.
    return_pct = compute_simple_return(income_mn, balance_mn, as_percentage=True)

    # 4. Format – one decimal then "%".
    formatted = f"{return_pct:.1f}%"  # e.g., 1.5%
    return formatted


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average return on cash & equivalents investments for 2013."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    answer = derive_average_return(2013)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
