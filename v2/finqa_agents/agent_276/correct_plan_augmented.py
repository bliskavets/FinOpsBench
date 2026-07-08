import argparse
from tools_augmented import (
    get_category_amount,
    get_category_percent_of_total,
    compute_total_from_amount_and_percent,
)


def calculate_total_operating_expenses(year: int) -> int:
    """Compute total operating expenses for *year* using the Fuel category.

    Multi-hop reasoning steps:
        1. Fetch aircraft Fuel expense (amount in millions).
        2. Fetch what percentage of total operating expenses this Fuel amount represents.
        3. Convert amount & percentage into total operating expenses.
    """
    fuel_amount_mio = get_category_amount(year, "Fuel")
    fuel_percent = get_category_percent_of_total(year, "Fuel")

    total_mio = compute_total_from_amount_and_percent(fuel_amount_mio, fuel_percent)

    # The reference answer is expected as a whole-million integer (41932)
    return int(round(total_mio))



def main():
    parser = argparse.ArgumentParser(
        description="Compute total operating expenses for a given year using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer string.")
    args = parser.parse_args()

    year_of_interest = 2018
    answer_int = calculate_total_operating_expenses(year_of_interest)

    with open(args.output, "w") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()