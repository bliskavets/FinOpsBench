import argparse
from tools import (
    get_accumulated_amortisation_balance,
    sum_amortisation_expenses,
)


def compute_accumulated_amortisation_end_2007() -> float:
    """Compute accumulated amortisation balance at 31-Dec-2007 (in millions)."""
    # 1. Opening accumulated amortisation balance at 31-Dec-2005.
    opening_balance_2005_m = get_accumulated_amortisation_balance(2005)

    # 2. Amortisation expenses for 2006 and 2007.
    amortisation_2006_2007_m = sum_amortisation_expenses([2006, 2007])

    # 3. Closing accumulated amortisation at 31-Dec-2007.
    closing_balance_2007_m = opening_balance_2005_m + amortisation_2006_2007_m

    # Round to a single decimal place as required.
    return round(closing_balance_2007_m, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Calculate accumulated amortisation at year-end 2007 (in millions)."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer_value = compute_accumulated_amortisation_end_2007()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()
