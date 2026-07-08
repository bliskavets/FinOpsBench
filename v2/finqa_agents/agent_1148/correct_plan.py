import argparse
from tools import get_commitment_for_category_period


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    category = "long-term debt including interest"

    # Fetch the 2019 amount and the total amount using the high-level tools
    amt_2019 = get_commitment_for_category_period(category, "2019")
    amt_total = get_commitment_for_category_period(category, "total")

    if amt_total == 0:
        raise ZeroDivisionError("Total commitment amount cannot be zero.")

    pct = round((amt_2019 / amt_total) * 100, 2)
    answer = f"{pct}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()