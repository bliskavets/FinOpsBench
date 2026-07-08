import argparse

from tools import get_interest_expense


def calculate_percentage_increase(base_year: int, compare_year: int) -> str:
    """Calculate the percentage increase in interest expense from base_year to compare_year.

    The function fetches the interest expense for each year via the provided tools
    and then computes the relative change.

    Parameters
    ----------
    base_year : int
        The earlier fiscal year (denominator).
    compare_year : int
        The later fiscal year (numerator).

    Returns
    -------
    str
        The percentage increase formatted with two decimal places and a trailing "%".
    """

    base_expense = get_interest_expense(base_year)
    compare_expense = get_interest_expense(compare_year)

    if base_expense == 0:
        raise ZeroDivisionError("Interest expense for base year is zero; cannot compute percentage change.")

    increase = compare_expense - base_expense
    percent_increase = (increase / base_expense) * 100
    return f"{percent_increase:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the YoY percentage increase in interest expense using available tools.")
    parser.add_argument("--output", required=True, help="File where the answer string will be written.")
    args = parser.parse_args()

    # According to the question, we need the increase *during 2017 and 2018*,
    # which we interpret as the change from FY 2017 to FY 2018.
    answer = calculate_percentage_increase(2017, 2018)

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
