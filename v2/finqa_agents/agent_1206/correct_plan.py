import argparse
from tools import (
    get_fx_transaction_gain_loss,
    compute_change,
    list_years_with_fx_data,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    company = "AES Corporation"

    # Step 1 – discover which years we have data for (defensive programming)
    available_years = list_years_with_fx_data(company)
    if not {2014, 2015}.issubset(available_years):
        raise RuntimeError("Required years 2014 and 2015 are missing from the database for the target company.")

    # Step 2 – fetch the actual gain/loss values for the two years
    value_2014 = get_fx_transaction_gain_loss(company, 2014)
    value_2015 = get_fx_transaction_gain_loss(company, 2015)

    # Step 3 – compute the change (2015 – 2014)
    change_millions = compute_change(value_2014, value_2015)

    # Step 4 – persist the answer
    with open(args.output, "w") as f:
        f.write(str(change_millions))


if __name__ == "__main__":
    main()