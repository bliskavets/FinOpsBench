import argparse
import re
import sys

TABLE_TEXT = """
|( in millions )|december 31 2017|december 31 2016|
|-|-|-|
|cash and cash equivalents ( 1 )|$ 6894|$ 6091|
|cash and cash equivalents held by consolidated vres ( 2 )|-63 ( 63 )|-53 ( 53 )|
|subtotal|6831|6038|
|credit facility 2014 undrawn|4000|4000|
|total liquidity resources ( 3 )|$ 10831|$ 10038|
"""

def _extract_number(cell: str) -> int:
    """Extracts an integer from a table cell, removing any characters that are not digits or minus sign."""
    # keep minus for potential negatives, though we do not expect them here for cash and cash equivalents
    digits = re.findall(r"-?\d+", cell)
    if not digits:
        raise ValueError(f"No digits found in cell: {cell}")
    # the first group of digits represents the wanted number
    return int(digits[0])


def calculate_cash_difference(table_text: str) -> int:
    """Parses the markdown table text and returns the difference between 2017 and 2016 cash holdings."""
    for line in table_text.splitlines():
        # identify the row that contains the cash and cash equivalents entry
        if line.strip().lower().startswith("|cash and cash equivalents"):
            # the row is of the form |<label>|<2017>|<2016>| (ignoring trailing pipe which may be absent)
            parts = [part.strip() for part in line.strip().split("|") if part.strip()]
            if len(parts) < 3:
                raise ValueError(f"Unexpected row format: {line}")
            value_2017 = _extract_number(parts[1])
            value_2016 = _extract_number(parts[2])
            return value_2017 - value_2016
    raise ValueError("Could not find 'cash and cash equivalents' row in the provided table.")


def main():
    parser = argparse.ArgumentParser(description="Compute difference in cash held between 2017 and 2016.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    difference = calculate_cash_difference(TABLE_TEXT)

    # write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()
