import argparse

from tools import (
    list_available_measurement_dates,
    get_company_value_on_date,
    calculate_absolute_difference,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute cumulative total shareholder return for Apple Inc. between first and last measurement dates using provided tools."
    )
    parser.add_argument("--output", required=True, help="Path to save the answer")
    args = parser.parse_args()

    # 1. Discover all fiscal year-end measurement dates available for Apple.
    dates = list_available_measurement_dates("Apple Inc.")
    if not dates:
        raise RuntimeError("No measurement dates found for Apple Inc. in the database.")

    # 2. Identify the earliest and latest dates (list is already ordered by the SQL query).
    first_date = dates[0]
    last_date = dates[-1]

    # 3. Retrieve the cumulative total return figures on those dates.
    initial_value = get_company_value_on_date("Apple Inc.", first_date)
    final_value = get_company_value_on_date("Apple Inc.", last_date)

    # 4. Compute the absolute difference (cumulative return over the period).
    cumulative_return = calculate_absolute_difference(initial_value, final_value)

    # 5. Format answer – expectation is an integer string (e.g., "337").
    if float(cumulative_return).is_integer():
        answer = str(int(cumulative_return))
    else:
        answer = str(cumulative_return)

    # 6. Persist answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
