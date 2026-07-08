import argparse

from tools import get_maturity_amount


def main():
    parser = argparse.ArgumentParser(description="Compute the increase in scheduled long-term debt payments from 2019 to 2024 and thereafter.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Retrieve needed amounts via the provided tools
    amount_2019 = get_maturity_amount("2019")
    amount_2024_plus = get_maturity_amount("2024 and thereafter")

    if amount_2019 is None or amount_2024_plus is None:
        raise ValueError("Could not retrieve necessary maturity amounts from the database.")

    increase = amount_2024_plus - amount_2019  # still in thousands
    answer_str = f"{increase} thousand"

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()