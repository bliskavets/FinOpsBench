import argparse

# Import required tools from tools.py
from tools import get_leasing_costs_amount, get_total_capital_expenditures


def compute_percentage(leasing_amount: int, total_amount: int) -> float:
    """Helper that converts two absolute numbers into a percentage with one
    decimal place rounding (e.g., 0.3026 -> 30.3)."""
    if total_amount == 0:
        raise ZeroDivisionError("Total amount is zero, cannot compute percentage.")
    return round(leasing_amount / total_amount * 100, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Gather the raw numbers for the target year (2002) using the
    #         domain-specific tools that abstract the underlying database.
    # ------------------------------------------------------------------
    YEAR = 2002
    leasing_costs_2002 = get_leasing_costs_amount(YEAR)
    total_capex_2002 = get_total_capital_expenditures(YEAR)

    # ------------------------------------------------------------------
    # Step-2: Convert the two numbers into the requested percentage.
    # ------------------------------------------------------------------
    percent_value = compute_percentage(leasing_costs_2002, total_capex_2002)

    # The expected answer format is something like "30.3%".
    answer_str = f"{percent_value}%"

    # ------------------------------------------------------------------
    # Step-3: Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()