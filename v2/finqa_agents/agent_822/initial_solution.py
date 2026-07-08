import argparse
import re
import sys

def parse_number(raw: str) -> int:
    """Convert a cell value like "$ 399928" or "$ 457,027" to int (millions)."""
    # remove dollar sign and commas and percentage signs and parentheses and spaces
    cleaned = re.sub(r'[^0-9\-]', '', raw)
    if cleaned == '':
        raise ValueError(f"Cannot parse number from '{raw}'")
    return int(cleaned)


def get_rwa_change(table_text: str) -> int:
    """Return difference 2012 - 2011 of risk-weighted assets (in millions)."""
    for line in table_text.splitlines():
        # We assume markdown style row starting with | risk-weighted assets |
        if line.lower().lstrip().startswith('|risk-weighted assets'):
            # split the markdown columns; ignore the first empty element after split
            cols = [c.strip() for c in line.split('|') if c.strip() != '']
            # Expected columns: ["risk-weighted assets", "$ 399928", "$ 457027"]
            if len(cols) < 3:
                raise ValueError("Unexpected column structure in the risk-weighted assets row.")
            val_2012 = parse_number(cols[1])
            val_2011 = parse_number(cols[2])
            return val_2012 - val_2011
    raise ValueError("Risk-weighted assets row not found.")


def main():
    parser = argparse.ArgumentParser(description="Compute change in risk-weighted assets between 2012 and 2011.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # The table extracted from the scenario description (markdown format)
    table_markdown = """
|$ in millions|as of december 2012|as of december 2011|
|-|-|-|
|tier 1 capital|$ 66977|$ 63262|
|tier 2 capital|$ 13429|$ 13881|
|total capital|$ 80406|$ 77143|
|risk-weighted assets|$ 399928|$ 457027|
|tier 1 capital ratio|16.7% ( 16.7 % )|13.8% ( 13.8 % )|
|total capital ratio|20.1% ( 20.1 % )|16.9% ( 16.9 % )|
|tier 1 leverage ratio|7.3% ( 7.3 % )|7.0% ( 7.0 % )|
"""

    change = get_rwa_change(table_markdown)

    # Write result
    with open(args.output, 'w') as f:
        f.write(str(change))

if __name__ == '__main__':
    main()