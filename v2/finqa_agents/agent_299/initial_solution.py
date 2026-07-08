import argparse
import re
from decimal import Decimal, ROUND_HALF_UP

# Raw scenario text with the embedded table
SCENARIO_TEXT = """
|2008|$ 193101|
|-|-|
|2009|605762|
|2010|282138|
|2011|303191|
|2012|527221|
|thereafter|1436263|
|total maturities|3347676|
|unamortized fair value adjustment|19669|
|unamortized commission fees and discounts|-6846 ( 6846 )|
|senior notes payable and other debt|$ 3360499|
"""

def extract_numeric(value_raw: str) -> Decimal:
    """Convert string with $, commas, parentheses etc. to a Decimal number."""
    # remove dollar sign and commas and spaces
    cleaned = re.sub(r'[\$,]', '', value_raw)
    cleaned = cleaned.strip()
    # if the number is presented as negative inside parentheses, handle this
    if re.match(r'^-?\d+\s*\(.*\)$', cleaned):
        # pattern like -6846 ( 6846 )  -> take first number which already has sign
        cleaned = cleaned.split()[0]
    # also handle numbers like -6846 (6846) or similar
    # final clean: keep only leading sign and digits and optional decimal point
    cleaned_match = re.search(r'-?\d+(?:\.\d+)?', cleaned)
    if cleaned_match:
        num_str = cleaned_match.group()
        return Decimal(num_str)
    raise ValueError(f"Cannot parse numeric value from '{value_raw}'")

def parse_table(text: str):
    """Parse the markdown like table and return a mapping from row label to numeric value."""
    rows = {}
    # split lines that look like |label|value|
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('|') and line.endswith('|') and line.count('|') >= 2:
            # remove leading and trailing |
            content = line[1:-1]
            parts = [p.strip() for p in content.split('|')]
            if len(parts) >= 2:
                label, value_raw = parts[0].lower(), parts[1]
                try:
                    value = extract_numeric(value_raw)
                    rows[label] = value
                except ValueError:
                    # skip rows that don't parse
                    continue
    return rows

def calculate_percentage(rows):
    """Compute (total maturities / senior notes payable and other debt)*100 rounded to one decimal."""
    total_maturities = rows['total maturities']
    senior_notes = rows['senior notes payable and other debt']
    # According to the sample answer, the desired percentage is total / senior_notes * 100
    percentage = (total_maturities / senior_notes) * Decimal('100')
    # round to one decimal place using typical financial rounding
    percentage = percentage.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    return f"{percentage}%"

def main():
    parser = argparse.ArgumentParser(description="Compute answer for the synthetic environment question")
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    rows = parse_table(SCENARIO_TEXT)
    answer = calculate_percentage(rows)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()