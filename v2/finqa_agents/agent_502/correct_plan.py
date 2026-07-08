import argparse

# Importing the tools that were created in tools.py
from tools import (
    get_deferred_acquisition_payment,
    calculate_absolute_difference,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1 – fetch the two individual figures using the dedicated data-access tool
    payment_2019 = get_deferred_acquisition_payment(2019)
    payment_2020 = get_deferred_acquisition_payment(2020)

    # Step 2 – compute the absolute change between the two years
    change = calculate_absolute_difference(payment_2019, payment_2020)

    # Step 3 – write the numeric answer as a plain string
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(f"{change}")


if __name__ == "__main__":
    main()
