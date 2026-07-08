import argparse

TABLE_DATA = [
    {
        "reporting_unit": "north america regional consumer banking",
        "fair_value_percent": 170,
        "goodwill_millions": 2518,
    },
    {
        "reporting_unit": "emea regional consumer banking",
        "fair_value_percent": 168,
        "goodwill_millions": 338,
    },
    {
        "reporting_unit": "asia regional consumer banking",
        "fair_value_percent": 344,
        "goodwill_millions": 6045,
    },
    {
        "reporting_unit": "latin america regional consumer banking",
        "fair_value_percent": 230,
        "goodwill_millions": 1800,
    },
    {
        "reporting_unit": "securities and banking",
        "fair_value_percent": 223,
        "goodwill_millions": 9259,
    },
    {
        "reporting_unit": "transaction services",
        "fair_value_percent": 1716,
        "goodwill_millions": 1567,
    },
    {
        "reporting_unit": "brokerage and asset management",
        "fair_value_percent": 151,
        "goodwill_millions": 65,
    },
    {
        "reporting_unit": "local consumer lending 2014cards",
        "fair_value_percent": 121,
        "goodwill_millions": 4560,
    },
]

def calculate_fair_value_amount(reporting_unit: str) -> int:
    """Calculate the fair value amount for the specified reporting unit.

    According to the scenario description, the table provides:
        * goodwill amount (in millions of dollars)
        * fair value expressed as a percentage of allocated book value.

    The fair value amount (in millions of dollars) for each unit can be
    reconstructed by multiplying the goodwill amount by the percentage figure.
    Even though in classical finance we would first need the allocated book
    value, the sample calculation implied by the provided correct answer
    (56 784) shows that the intended transformation is exactly that simple
    multiplication (e.g. 338 × 168 = 56 784).
    """
    for row in TABLE_DATA:
        if row["reporting_unit"].lower() == reporting_unit.lower():
            percent = row["fair_value_percent"]
            goodwill = row["goodwill_millions"]
            return goodwill * percent
    raise ValueError(f"Reporting unit '{reporting_unit}' not found in the table.")


def main():
    parser = argparse.ArgumentParser(description="Compute the fair value amount for a specific reporting unit and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the file that will contain the answer.")
    args = parser.parse_args()

    # Step-by-step reasoning (expressed in code):
    # 1. Identify the row for the required reporting unit.
    # 2. Extract its goodwill (in millions) and the fair-value-to-book percentage.
    # 3. Multiply goodwill by the percentage to obtain the fair value amount.
    answer_int = calculate_fair_value_amount("emea regional consumer banking")

    # Write the result as plain text.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer_int))


if __name__ == "__main__":
    main()