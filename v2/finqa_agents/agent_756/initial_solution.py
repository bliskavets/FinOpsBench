import argparse
import re

def extract_rates(scenario_text):
    """Extract 2008 and 2007 weighted average risk-free interest rates as floats."""
    # Find the table row that starts with a pipe followed by the row header
    pattern = re.compile(r"\|\s*weighted average risk[- ]free interest rate\s*\|(.*?)\n", re.IGNORECASE)
    match = pattern.search(scenario_text)
    if not match:
        raise ValueError("Row for weighted average risk-free interest rate not found in scenario text.")

    row_content = match.group(1)  # All text after the header up to newline

    # The row contains the cells for 2008, 2007 and 2006 separated by '|'
    # Split by '|' and strip spaces
    cells = [c.strip() for c in row_content.split('|') if c.strip()]
    if len(cells) < 2:
        raise ValueError("Could not parse enough cells from the rate row.")

    # cells[0] -> 2008 value, cells[1] -> 2007 value (according to table header order)
    # Extract the numeric percentage before the '%' sign
    def to_float(cell):
        num_match = re.search(r"([0-9]+(?:\.[0-9]+)?)%", cell)
        if not num_match:
            raise ValueError(f"Cannot parse percentage from cell: {cell}")
        return float(num_match.group(1))

    rate_2008 = to_float(cells[0])
    rate_2007 = to_float(cells[1])
    return rate_2008, rate_2007


def calculate_percentage_change(new, old):
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # Full scenario description copied here (excerpt including the table)
    scenario_text = """
american tower corporation and subsidiaries notes to consolidated financial statements 2014 ( continued ) from december 1 through may 31 of each year .
<omitted lines>
----
Table:

||2008|2007|2006|
|-|-|-|-|
|range of risk free interest rates|1.99% ( 1.99 % ) 20143.28% ( 20143.28 % )|4.98% ( 4.98 % ) 20145.05% ( 20145.05 % )|5.01% ( 5.01 % ) 20145.17% ( 20145.17 % )|
|weighted average risk-free interest rate|2.58% ( 2.58 % )|5.02% ( 5.02 % )|5.08% ( 5.08 % )|
|expected life of the shares|6 months|6 months|6 months|
|range of expected volatility of underlying stock price|27.85% ( 27.85 % ) 201428.51% ( 201428.51 % )|27.53% ( 27.53 % ) 201428.74% ( 201428.74 % )|29.60% ( 29.60 % )|
|weighted average expected volatility of underlying stock price|28.51% ( 28.51 % )|28.22% ( 28.22 % )|29.60% ( 29.60 % )|
|expected annual dividends|n/a|n/a|n/a|
----
"""

    rate_2008, rate_2007 = extract_rates(scenario_text)
    pct_change = calculate_percentage_change(rate_2008, rate_2007)

    # Format to one decimal place with sign, e.g., -48.6%
    answer = f"{pct_change:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()