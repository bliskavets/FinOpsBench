import argparse

SCENARIO_TEXT = """
|year|gallons|average price pergallon|aircraft fuel expense|percent of total mainline operating expenses|
|-|-|-|-|-|
|2015|3611|$ 1.72|$ 6226|21.6% ( 21.6 % )|
|2014|3644|2.91|10592|33.2% ( 33.2 % )|
"""


def extract_row_for_year(text: str, year: str):
    """Very small helper that scans a pipe-separated table inside *text*
    and returns the fields for the requested *year* as a list of strings."""
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        # split and discard the empty first & last caused by leading / trailing '|'
        parts = [p.strip() for p in line.split("|")[1:-1]]
        if parts and parts[0] == year:
            return parts
    raise ValueError(f"Year {year} not found in the table")


def main(output_file: str):
    # Extract 2014 data from the scenario table
    row_2014 = extract_row_for_year(SCENARIO_TEXT, "2014")

    # Columns according to table header
    (
        _year,
        _gallons,
        _avg_price,
        aircraft_fuel_expense_raw,
        percent_of_total_raw,
    ) = row_2014

    # Clean aircraft fuel expense – remove "$" and commas, convert to float (millions)
    aircraft_fuel_expense = float(
        aircraft_fuel_expense_raw.replace("$", "").replace(",", "").strip()
    )

    # Extract numeric part of percentage and convert to decimal fraction
    percent_numeric = percent_of_total_raw.split("%", 1)[0].strip()
    percent_of_total = float(percent_numeric) / 100.0

    # Compute total operating expenses (in millions)
    total_operating_expenses = aircraft_fuel_expense / percent_of_total

    # The expected answer format is an integer with no decimals
    answer = str(int(round(total_operating_expenses)))

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)