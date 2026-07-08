import argparse
import re

TABLE = """|large market same store|$ 168872|$ 174957|$ -6085 ( 6085 )|( 3.5 ) % (  % )|
|secondary market same store|85008|86058|-1050 ( 1050 )|( 1.2 ) % (  % )|
|same store portfolio|253880|261015|-7135 ( 7135 )|( 2.7 ) % (  % )|
|non-same store and other|40640|40797|-157 ( 157 )|( 0.4 ) % (  % )|
|total|$ 294520|$ 301812|$ -7292 ( 7292 )|( 2.4 ) % (  % )|"""


def extract_percentage(row_line: str) -> float:
    """Extracts the (negative) percentage value from the percentage increase column."""
    # The percentage is inside parentheses like ( 3.5 ) % which actually represents -3.5%
    # We'll capture the numeric part
    match = re.search(r"\(\s*([\d\.]+)\s*\)\s*%", row_line)
    if not match:
        raise ValueError(f"No percentage found in line: {row_line}")
    value = float(match.group(1))
    # The presentation with parentheses indicates a decrease, so we make it negative
    return -value


def main(output_path: str):
    large_line = None
    secondary_line = None
    for line in TABLE.splitlines():
        if line.lower().startswith('|large market same store'):
            large_line = line
        elif line.lower().startswith('|secondary market same store'):
            secondary_line = line
    if large_line is None or secondary_line is None:
        raise RuntimeError("Required rows not found in the table.")

    pct_large = extract_percentage(large_line)
    pct_secondary = extract_percentage(secondary_line)

    variation = abs(pct_large - pct_secondary)  # difference in percentage points
    # Format with one decimal place to match expected answer
    answer = f"{variation:.1f}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute variation between percentage decreases.")
    parser.add_argument('--output', required=True, help='Output file path')
    args = parser.parse_args()
    main(args.output)
