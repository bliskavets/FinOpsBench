import argparse, re, json, sys, math

def extract_row_for_year(scenario_text: str, year: str):
    """Return the table row that starts with the given year."""
    pattern = rf"\|\s*{year}\s*\|.*?\|\s*.*?\|\s*.*?\|\s*.*?\|"
    match = re.search(pattern, scenario_text)
    if not match:
        raise ValueError(f"Row for year {year} not found")
    return match.group(0)

def parse_numeric(value: str):
    """Strip any currency symbols, commas, percentage signs and return float."""
    value = value.replace("$", "").replace(",", "").replace("%", "").strip()
    if value == "":
        return None
    return float(value)

def get_operating_expenses_2018(scenario_text: str) -> int:
    row = extract_row_for_year(scenario_text, "2018")
    # split by '|', keep non-empty cells
    cells = [c.strip() for c in row.strip('|').split('|')]
    # Expected order: year, gallons, avg price per gallon, aircraft fuel expense, percent of total operating expenses
    if len(cells) < 5:
        raise ValueError("Unexpected table structure")
    fuel_expense_raw = cells[3]
    percent_raw = cells[4]

    # fuel expense is in millions already
    fuel_expense = parse_numeric(fuel_expense_raw)

    # percent may have parentheses part, take first number before space or parenthesis
    percent_match = re.match(r"([0-9]+\.?[0-9]*)", percent_raw)
    if not percent_match:
        raise ValueError("Could not parse percent value")
    percent = float(percent_match.group(1))

    # Convert percent to fraction
    fraction = percent / 100.0

    total_operating_expenses = fuel_expense / fraction  # in millions
    # As the table contains whole numbers for fuel expense, round to nearest integer million
    return int(round(total_operating_expenses))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer')
    args = parser.parse_args()

    # Embed the scenario text (including table) directly. In real setting, this would be provided.
    scenario_text = """
    the following table shows annual aircraft fuel consumption and costs , including taxes , for our mainline and regional operations for 2018 , 2017 and 2016 ( gallons and aircraft fuel expense in millions ) .
    year gallons average price per gallon aircraft fuel expense percent of total operating expenses .

    ----
    Table:

    |year|gallons|average priceper gallon|aircraft fuelexpense|percent of totaloperating expenses|
    |-|-|-|-|-|
    |2018|4447|$ 2.23|$ 9896|23.6% ( 23.6 % )|
    |2017|4352|1.73|7510|19.6% ( 19.6 % )|
    |2016|4347|1.42|6180|17.6% ( 17.6 % )|
    ----
    """

    answer = get_operating_expenses_2018(scenario_text)

    # Write answer as string
    with open(args.output, 'w') as f:
        f.write(str(answer))

if __name__ == '__main__':
    main()