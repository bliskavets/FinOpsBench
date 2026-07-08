import argparse

from tools import list_available_benefit_types, get_payment_amount


def compute_total_payment(year: str) -> int:
    """Sum all recorded benefit payments for the supplied year.

    The function is generic: it discovers which benefit types are present in
    the database at runtime and then queries each one for the requested year.
    """
    total = 0
    for benefit_type in list_available_benefit_types():
        total += get_payment_amount(year, benefit_type)
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # The task is to determine the expected payment for all benefits in 2007.
    answer = compute_total_payment("2007")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
