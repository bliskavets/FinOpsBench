import argparse

def compute_percentage():
    """
    Compute the percentage of total future minimum lease payments that is due in 2016.

    The numbers are taken from the table embedded in the scenario description
    (all figures are in thousands of U.S. dollars).
    """
    # Values extracted from the table in the scenario description
    # All values are already in the correct units (thousands of USD)
    future_minimum_lease_payments_by_year = {
        "2012": 84715,
        "2013": 77893,
        "2014": 76296,
        "2015": 75970,
        "2016": 75970,
        "thereafter": 314269,
    }

    total_minimum_lease_payments = 705_113  # value presented in the table

    amount_due_2016 = future_minimum_lease_payments_by_year["2016"]

    percentage = (amount_due_2016 / total_minimum_lease_payments) * 100

    # Round to the nearest whole percentage for presentation purposes
    rounded_percentage = round(percentage)

    return f"{rounded_percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute answer for the scenario question.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_percentage()

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
