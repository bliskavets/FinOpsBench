import argparse
import re

SCENARIO_TABLE = """
||september 30 2007|september 30 2008|september 30 2009|september 30 2010|september 30 2011|september 30 2012|
|-|-|-|-|-|-|-|
|apple inc .|$ 100|$ 74|$ 121|$ 185|$ 248|$ 437|
|s&p 500|$ 100|$ 78|$ 73|$ 80|$ 81|$ 105|
|s&p computer hardware|$ 100|$ 84|$ 99|$ 118|$ 134|$ 214|
|dow jones us technology|$ 100|$ 76|$ 85|$ 95|$ 98|$ 127|
"""

def parse_apple_values(table_str: str):
    """Extract numerical values for Apple Inc. from the markdown like table."""
    # find the line that starts with |apple inc .|
    apple_line = None
    for line in table_str.splitlines():
        if line.lower().startswith("|apple inc"):
            apple_line = line
            break
    if apple_line is None:
        raise ValueError("Apple Inc. row not found in the table.")

    # split the line by | and remove empty strings
    parts = [p.strip() for p in apple_line.split('|') if p.strip()]
    # The first part is the label, the rest are values like "$ 100"
    numeric_values = []
    money_pattern = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)")
    for p in parts[1:]:
        match = money_pattern.search(p)
        if match:
            numeric_values.append(float(match.group(1)))
        else:
            # Fallback if the dollar sign is missing
            try:
                numeric_values.append(float(p))
            except ValueError:
                pass
    if len(numeric_values) < 2:
        raise ValueError("Not enough numeric values parsed from Apple row.")
    return numeric_values


def compute_cumulative_return(values):
    """Compute cumulative total return given list of yearly cumulative totals.
    Return is final value minus initial value."""
    initial = values[0]
    final = values[-1]
    return final - initial


def main():
    parser = argparse.ArgumentParser(description="Compute the cumulative total return on Apple stock from the synthetic scenario.")
    parser.add_argument('--output', required=True, help='Path to save the answer')
    args = parser.parse_args()

    apple_values = parse_apple_values(SCENARIO_TABLE)
    cumulative_return = compute_cumulative_return(apple_values)

    # Convert to integer if it's effectively an int to match expected answer format
    if cumulative_return.is_integer():
        answer_str = str(int(cumulative_return))
    else:
        answer_str = str(cumulative_return)

    with open(args.output, 'w') as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
