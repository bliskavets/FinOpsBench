import argparse

from tools import (
    get_total_senior_secured_transition_bonds_amount,
    sum_transition_bonds_amount_due_in_year,
)


def compute_percentage_for_year(year: int) -> float:
    """Return the percentage (rounded to one decimal) of bonds maturing in *year*."""
    total_amount = get_total_senior_secured_transition_bonds_amount()
    year_amount = sum_transition_bonds_amount_due_in_year(year)

    if total_amount == 0:
        raise ValueError("Total amount of transition bonds is zero – cannot compute percentage.")

    portion = 100 * year_amount / total_amount
    # Round to a single decimal place as required (e.g. 34.7)
    return round(portion, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute portion of bonds due in a given year.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    percentage_2022 = compute_percentage_for_year(2022)
    answer = f"{percentage_2022}%"  # format exactly as required, e.g. "34.7%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()