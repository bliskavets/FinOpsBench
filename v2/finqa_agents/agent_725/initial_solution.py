import argparse
import re

SCENARIO_TABLE = """
|( dollars in millions )|2013|2012|2011|
|-|-|-|-|
|net cash provided by operating activities|$ 1807|$ 1758|$ 1595|
|additions to properties|-637 ( 637 )|-533 ( 533 )|-594 ( 594 )|
|cash flow|$ 1170|$ 1225|$ 1001|
|year-over-year change|( 4.5 ) % (  % )|22.4% ( 22.4 % )||
"""

def extract_cash_flow_values(table_markdown: str):
    """Extract cash flow numbers for years 2013, 2012, 2011 from the markdown table."""
    # Find the line that starts with |cash flow|
    for line in table_markdown.splitlines():
        if line.strip().lower().startswith("|cash flow"):
            # split by '|' while keeping meaningful cells
            cells = [c.strip() for c in line.split('|') if c.strip()]
            # cells[0] should be 'cash flow', following cells the amounts for 2013, 2012, 2011 respectively
            values = []
            for cell in cells[1:4]:  # Expect exactly three cells after the label
                # remove any non-digit, non-minus, non-dot characters
                cleaned = re.sub(r'[^0-9\.-]', '', cell)
                if cleaned == '':
                    raise ValueError(f"Unable to parse numeric value from cell '{cell}'")
                # Convert to float then int (amounts are in millions, integers)
                values.append(int(float(cleaned)))
            if len(values) != 3:
                raise ValueError("Expected three cash flow values (2013, 2012, 2011)")
            return values
    raise ValueError("Cash flow row not found in the provided table.")

def compute_average(values):
    return sum(values) // len(values)  # integer division since values are ints in millions


def main():
    parser = argparse.ArgumentParser(description="Compute average cash flow from 2011 to 2013.")
    parser.add_argument('--output', required=True, help='Output file path to write the answer.')
    args = parser.parse_args()

    cash_flows = extract_cash_flow_values(SCENARIO_TABLE)
    # cash_flows correspond to 2013, 2012, 2011 in that order. Average across them.
    average_cash_flow = compute_average(cash_flows)

    # Write the result as plain string (no extra formatting)
    with open(args.output, 'w') as f:
        f.write(str(average_cash_flow))

if __name__ == "__main__":
    main()