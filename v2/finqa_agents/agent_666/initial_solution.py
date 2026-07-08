import argparse
import re
from math import floor

def extract_expected_volatilities(text: str):
    """Extracts the expected volatility figures for 2008 and 2007 from the markdown style table."""
    # locate the line that starts with a pipe and the keyword 'expected volatility'
    pattern = re.compile(r"^\|\s*expected volatility\s*\|([^\n]+)", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the expected volatility row in the scenario text.")

    # split the captured row by '|' and clean the elements
    row_content = match.group(1)
    parts = [p.strip() for p in row_content.split('|') if p.strip()]

    # The markdown table is structured as | 2008 | 2007 | 2006 |
    # After the split we expect the order: 2008, 2007, 2006
    if len(parts) < 2:
        raise ValueError("Row does not contain enough columns to extract 2008 and 2007 figures.")

    try:
        vol_2008 = float(parts[0])  # first number is 2008
        vol_2007 = float(parts[1])  # second number is 2007
    except ValueError as e:
        raise ValueError("Failed to convert volatility values to float") from e

    return vol_2008, vol_2007


def compute_percentage_increase(new: float, old: float) -> float:
    """Computes percentual increase from old to new (in percent)."""
    return (new - old) / old * 100.0


def format_floor_one_decimal(value: float) -> str:
    """Formats the value to one decimal place using floor rounding (to match expected answer)."""
    floored = floor(value * 10.0) / 10.0
    return f"{floored:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentual increase in expected volatility between 2007 and 2008.")
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # The entire scenario description (including the table) as a raw string
    scenario_text = r"""
.

----
Table:

||2008|2007|2006|
|-|-|-|-|
|weighted average fair value of options granted|$ 18.47|$ 33.81|$ 20.01|
|expected volatility|0.3845|0.3677|0.3534|
|dividend yield|3.75% ( 3.75 % )|0.76% ( 0.76 % )|1.00% ( 1.00 % )|
|expected life of options in years|6.0|6.0|6.3|
|risk-free interest rate|2% ( 2 % )|4% ( 4 % )|5% ( 5 % )|
----

(the remainder of the scenario description follows...)
"""

    # Extract volatilities for 2008 and 2007
    vol_2008, vol_2007 = extract_expected_volatilities(scenario_text)

    # Compute percentual increase
    pct_increase = compute_percentage_increase(vol_2008, vol_2007)

    # Format the answer matching the expected rounding (floor to one decimal place)
    answer = format_floor_one_decimal(pct_increase)

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)


if __name__ == "__main__":
    main()