import argparse

from tools_augmented import (
    list_available_years,
    get_interest_components,
)


def compute_interest_expense(year: int) -> float:
    """Compute interest expense for a fiscal year using its components.

    Interest expense = interest_incurred – capitalized_interest
    """
    components = get_interest_components(year)
    return components["interest_incurred"] - components["capitalized_interest"]


def calculate_percentage_increase(base_year: int, compare_year: int) -> str:
    """Return YoY percentage increase for interest expense (two-decimal-string)."""

    base_expense = compute_interest_expense(base_year)
    compare_expense = compute_interest_expense(compare_year)

    if base_expense == 0:
        raise ZeroDivisionError("Base year interest expense is zero; cannot compute change.")

    pct = (compare_expense - base_expense) / base_expense * 100
    return f"{pct:.2f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Solve: What was the increase in the interest expenses during 2017 and 2018?"
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # Sanity-check that the required years exist in the DB.  This uses an extra
    # tool call (`list_available_years`) so the agent must chain more than one
    # function to arrive at the answer.
    years_available = list_available_years()
    if 2017 not in years_available or 2018 not in years_available:
        raise ValueError("Necessary fiscal years not present in the database.")

    answer = calculate_percentage_increase(2017, 2018)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
