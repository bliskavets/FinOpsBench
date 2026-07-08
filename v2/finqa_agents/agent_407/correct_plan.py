import argparse
from tools import get_benefit_payment_amount


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step 1: pull expected payment amounts for the two consecutive years
    plan_name = "qualified defined benefit pension plans"
    amount_2016 = get_benefit_payment_amount(plan_name, 2016)
    amount_2017 = get_benefit_payment_amount(plan_name, 2017)

    if amount_2016 is None or amount_2017 is None:
        raise ValueError("Required payment information is missing from the database.")

    # Step 2: compute the change (increase/decrease) between the two years
    change = amount_2017 - amount_2016  # positive => increase, negative => decrease

    # Step 3: write the answer as a string to the designated output file
    with open(args.output, "w") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
