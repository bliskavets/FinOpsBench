import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute growth rate in net revenue for 2003 vs 2002 for Entergy Corporation.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # The relevant figures are contained in the table embedded in the scenario description
    # We reproduce the table here as a raw multi-line string so that the values can be extracted
    table_raw = """
    ||( in millions )|
    |-| -|
    |2002 net revenue|$ 4209.6|
    |base rate increases|66.2|
    |base rate decreases|-23.3 ( 23.3 )|
    |deferred fuel cost revisions|56.2|
    |asset retirement obligation|42.9|
    |net wholesale revenue|23.2|
    |march 2002 ark . settlement agreement|-154.0 ( 154.0 )|
    |other|-6.3 ( 6.3 )|
    |2003 net revenue|$ 4214.5|
    """

    # Strategy:
    # 1. Iterate over each line that looks like a row (starts with '|')
    # 2. Identify 2002 net revenue and 2003 net revenue rows
    # 3. Extract the numeric amount (strip $, commas, parentheses etc.)

    revenue_2002 = None
    revenue_2003 = None

    for line in table_raw.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue
        # Split by '|' and strip whitespace to get the cells
        cells = [c.strip() for c in line.strip('|').split('|') if c.strip()]
        if len(cells) < 2:
            continue
        label, value_cell = cells[0], cells[1]

        # Clean the value cell: remove $ and commas and anything after a space (to drop the repeated values like "( 23.3 )")
        cleaned = value_cell.replace('$', '').replace(',', '').strip()
        # Keep only the first token up to a space or parenthesis
        for sep in [' ', '(']:
            if sep in cleaned:
                cleaned = cleaned.split(sep)[0]
        try:
            value = float(cleaned)
        except ValueError:
            continue

        if label.lower().startswith('2002 net revenue'):
            revenue_2002 = value
        elif label.lower().startswith('2003 net revenue'):
            revenue_2003 = value

    if revenue_2002 is None or revenue_2003 is None:
        raise ValueError("Failed to locate both 2002 and 2003 net revenue figures in the table.")

    # Compute growth rate: (New - Old) / Old * 100
    growth_rate_pct = (revenue_2003 - revenue_2002) / revenue_2002 * 100

    # Round to one decimal place as per the expected answer format (0.1%)
    growth_rate_formatted = f"{growth_rate_pct:.1f}%"

    # Write the result
    with open(args.output, 'w') as f_out:
        f_out.write(growth_rate_formatted)

if __name__ == "__main__":
    main()
