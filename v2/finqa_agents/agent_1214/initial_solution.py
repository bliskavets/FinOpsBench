import argparse
import re

def extract_units(cell: str) -> float:
    """Extract the absolute number of units (in thousands) from the table cell.
    The cell can contain patterns like "-306 ( 306 )" or "-3 ( 3 )".
    We take the first positive integer we encounter, which represents the
    quantity of (thousand) units involved in the row.
    """
    # Find all integers (with possible sign) in the string
    numbers = re.findall(r"-?\d+", cell)
    # Convert to int and take the absolute first non-zero value we meet
    for num in numbers:
        value = abs(int(num))
        if value != 0:
            return value
    raise ValueError(f"No numeric value found in cell: {cell}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The relevant table information extracted from the scenario description
    table = [
        {"row": "non-vested at beginning of year", "units": "309", "fair_value": "25.08"},
        {"row": "granted", "units": "2014", "fair_value": "2014"},
        {"row": "vested", "units": "-306 ( 306 )", "fair_value": "25.04"},
        {"row": "forfeited", "units": "-3 ( 3 )", "fair_value": "28.99"},
        {"row": "non-vested at end of year", "units": "2014", "fair_value": "$ 2014"},
    ]

    # Locate the "forfeited" row
    forfeited_row = next(r for r in table if r["row"].lower().startswith("forfeited"))

    # Parse the number of units and weighted-average fair value
    units_thousands = extract_units(forfeited_row["units"])          # in thousands
    fair_value_per_unit = float(re.findall(r"\d+\.\d+", forfeited_row["fair_value"])[0])

    # Total value is (thousand units) * fair value, expressed in the same scale
    total_value = units_thousands * fair_value_per_unit

    # Format to two decimal places as appears in the reference answer
    result = f"{total_value:.2f}"

    # Write the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)

if __name__ == "__main__":
    main()
