import argparse
import re

# Initial solution that parses the scenario table and calculates the requested percentage change
TABLE_STR = """
|$ in millions|as of december 2014|as of december 2013|
|-|-|-|
|common shareholders 2019 equity|$ 73597|$ 71267|
|deductions for goodwill and identifiable intangible assets net of deferred tax liabilities|-3196 ( 3196 )|-3468 ( 3468 )|
|deductions for investments in nonconsolidated financial institutions|-4928 ( 4928 )|-9091 ( 9091 )|
|other adjustments|-1213 ( 1213 )|-489 ( 489 )|
|cet1|$ 64260|$ 58219|
|basel iii advanced rwas|$ 577869|$ 594662|
|basel iii advanced cet1 ratio|11.1% ( 11.1 % )|9.8% ( 9.8 % )|
|standardized rwas|$ 627444|$ 635092|
|standardized cet1 ratio|10.2% ( 10.2 % )|9.2% ( 9.2 % )|
"""


def extract_numbers(row: str):
    """Extract two numeric values from the markdown table row."""
    # Split by vertical bar and strip spaces
    parts = [p.strip() for p in row.split('|') if p.strip()]
    if len(parts) < 3:
        raise ValueError("Unexpected table format for row: " + row)

    # The 2nd and 3rd elements should contain the numeric strings for 2014 and 2013
    def parse_numeric(s: str):
        # Remove $, commas, parentheses, percentage signs, and extra spaces
        cleaned = re.sub(r'[\$,()%]', '', s).strip()
        # Sometimes numbers could be negative with leading minus
        try:
            return float(cleaned)
        except ValueError:
            # If still fails, try to capture first numeric pattern
            m = re.search(r'-?\d+(?:\.\d+)?', cleaned)
            if m:
                return float(m.group())
            raise

    val_2014 = parse_numeric(parts[1])
    val_2013 = parse_numeric(parts[2])
    return val_2014, val_2013


def compute_percentage_change(new_val: float, old_val: float) -> float:
    return (new_val - old_val) / old_val * 100.0


def main(output_path: str):
    # Locate the row for "common shareholders 2019 equity"
    target_row = None
    for line in TABLE_STR.splitlines():
        if line.lower().startswith('|common shareholders 2019 equity'):
            target_row = line
            break
    if target_row is None:
        raise RuntimeError("Target row not found in the table.")

    val_2014, val_2013 = extract_numbers(target_row)
    pct_change = compute_percentage_change(val_2014, val_2013)

    # Round to one decimal place as in the expected answer
    answer = f"{pct_change:.1f}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Calculate percentage change in common shareholders 2019 equity.")
    parser.add_argument('--output', required=True, help='Output file to write the answer')
    args = parser.parse_args()
    main(args.output)