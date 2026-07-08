import argparse
import re
import sys
from pathlib import Path

def extract_amount(line: str) -> float:
    """Helper to extract the numeric amount (millions) from a table cell string like '$ 185' or '160'."""
    # remove dollar sign, commas, spaces, and any letters
    cleaned = re.sub(r'[^0-9.\-]', '', line)
    if cleaned == '':
        raise ValueError(f"Could not extract numeric value from '{line}'.")
    return float(cleaned)


def compute_percentage(table_text: str) -> str:
    """Parses the markdown table contained in table_text and returns the percentage of total commitments\n    represented by the 'other purchase commitments' total. The result is rounded to the nearest integer\n    and formatted with a percent sign, e.g. '46%'."""
    other_total = None
    grand_total = None

    for raw_line in table_text.splitlines():
        line = raw_line.strip()
        if not line.startswith('|'):
            # skip non-table lines
            continue

        # Split markdown row on '|', ignore first and last empty due to leading/trailing pipe
        parts = [p.strip() for p in line.split('|')[1:-1]]  # drop empty strings at ends
        if not parts:
            continue
        row_name = parts[0].lower()

        if row_name.startswith('other purchase commitments'):
            other_total = extract_amount(parts[1])
        elif row_name == 'total':
            grand_total = extract_amount(parts[1])

    if other_total is None or grand_total is None:
        raise ValueError("Could not locate required rows in the provided table text.")

    percentage = round(other_total / grand_total * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute answer for financial question.")
    parser.add_argument('--output', required=True, help='Path to write the answer to.')
    args = parser.parse_args()

    # The relevant excerpt containing the markdown table from the scenario description.
    table_text = """
||total|2012|2013-14|2015-16|later|
|-|-|-|-|-|-|
|noncancelable operating leases|$ 185|$ 31|$ 63|$ 57|$ 34|
|other purchase commitments|160|112|38|10|-|
|total|$ 345|$ 143|$ 101|$ 67|$ 34|
"""

    answer = compute_percentage(table_text)

    # Write the answer to the specified output file.
    Path(args.output).write_text(answer)


if __name__ == '__main__':
    main()