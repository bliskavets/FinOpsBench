import argparse, re, sys, textwrap

def parse_rate(rate_cell: str) -> float:
    """Extract the first floating number before a percent sign in the cell."""
    match = re.search(r"(\d+\.\d+|\d+)(?=\s*%)", rate_cell)
    if not match:
        raise ValueError(f"No percentage found in cell: {rate_cell}")
    return float(match.group(0))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario table embedded as it appears in the description
    table = textwrap.dedent(
        """
        |assumed health care cost trend rate for next year|7.50% ( 7.50 % )|6.75% ( 6.75 % )|
        |ultimate trend rate|5.00% ( 5.00 % )|5.00% ( 5.00 % )|
        |year in which ultimate trend rate is reached|2028|2024|
        """
    ).strip()

    # Split table into rows
    rows = [row for row in table.split("\n") if row.strip()]
    rate_2017 = rate_2016 = None

    for row in rows:
        cells = [cell.strip() for cell in row.strip('|').split('|')]
        if not cells:
            continue
        if cells[0].lower().startswith('assumed health care cost trend rate for next year'):
            # Expected format: [label, 2017-cell, 2016-cell]
            if len(cells) < 3:
                raise ValueError("Unexpected table format for rate row")
            rate_2017 = parse_rate(cells[1])
            rate_2016 = parse_rate(cells[2])
            break

    if rate_2017 is None or rate_2016 is None:
        raise ValueError("Could not find the necessary rates in the table")

    difference = round(rate_2017 - rate_2016, 2)  # Difference in percentage points

    with open(args.output, 'w') as f:
        f.write(str(difference))

if __name__ == "__main__":
    main()