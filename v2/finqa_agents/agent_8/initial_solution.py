import argparse


def main(output_path: str):
    """Compute percentage decrease from 2011 to 2012 for deferred acquisition payments.
    The values are taken from the provided table in the scenario description.
    The percentage decrease is calculated as:
        ((value_2011 - value_2012) / value_2011) * 100
    The result is rounded to two decimal places and expressed as a percentage string.
    """

    # Values for Deferred Acquisition Payments taken from the scenario's table
    deferred_acquisition_payments = {
        "2010": 20.5,
        "2011": 34.8,
        "2012": 1.2,
        "2013": 1.1,
        "2014": 2.1,
        "thereafter": 0.3,
    }

    value_2011 = deferred_acquisition_payments["2011"]
    value_2012 = deferred_acquisition_payments["2012"]

    percentage_decrease = ((value_2011 - value_2012) / value_2011) * 100

    # Round to two decimal places as shown in the expected answer (96.55%)
    answer = f"{percentage_decrease:.2f}%"

    # Write the answer to the specified output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for percentage decrease calculation.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)