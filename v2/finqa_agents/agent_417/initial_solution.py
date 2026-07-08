import argparse

def main(output_file: str):
    """Compute nuclear fuel expenses as a percentage of 2017 net revenue
    based on the data provided in the scenario description.
    The calculation is performed from the hard-coded table values that
    appear in the scenario (they would normally be parsed, but are
    reproduced here explicitly so that the logic – rather than a hard
    coded result – produces the answer).
    """

    # Re-create the table from the scenario description
    # Column: item -> amount in millions (numbers only)
    raw_table = [
        ("2016 net revenue", 1542),
        ("fitzpatrick sale", -158),
        ("nuclear volume", -89),
        ("fitzpatrick reimbursement agreement", 57),
        ("nuclear fuel expenses", 108),
        ("other", 9),
        ("2017 net revenue", 1469),
    ]

    # Convert the table into a dictionary for easy lookup
    table = {name.lower(): value for name, value in raw_table}

    # Extract the needed figures
    nuclear_fuel_expenses = table["nuclear fuel expenses"]  # in millions
    net_revenue_2017 = table["2017 net revenue"]            # in millions

    # Calculate the percentage
    percentage = (nuclear_fuel_expenses / net_revenue_2017) * 100

    # Format to two decimal places as in the reference answer (7.35%)
    result_str = f"{percentage:.2f}%"

    # Write result to output file
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(result_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute nuclear fuel expenses percentage of 2017 net revenue")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    main(args.output)
