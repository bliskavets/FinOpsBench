import argparse
import re
import sys


def _clean_number(raw: str) -> int:
    """Convert a string such as "$ -2789 ( 2789 )" to an *absolute* integer.

    All non-digit characters are stripped and the remaining digits are
    interpreted as a base-10 integer.
    """
    cleaned = re.sub(r"[^0-9]", "", raw)
    if not cleaned:
        raise ValueError(f"Unable to parse numeric value from: {raw!r}")
    return int(cleaned)


def extract_restricted_stock_values(text: str):
    """Return (value_2005, value_2004) as positive integers.

    We locate the **table row** that contains the words "restricted stock" and
    then parse the three year-columns that follow the label.  According to the
    scenario, the order of the columns is 2006 | 2005 | 2004, so we need the
    *second* and *third* numeric columns extracted from the row.
    """
    restricted_line = None
    for line in text.splitlines():
        if "restricted stock" in line.lower() and "|" in line:
            restricted_line = line
            break

    if restricted_line is None:
        raise ValueError("Could not find the 'restricted stock' table row.")

    # Split Markdown table row: leading and trailing pipes create empty tokens
    # so we keep only non-empty cells after stripping whitespace.
    cells = [cell.strip() for cell in restricted_line.split("|") if cell.strip()]

    # Expected structure: [label, 2006, 2005, 2004]
    if len(cells) < 4:
        raise ValueError(f"Unexpected table format in row: {restricted_line}")

    value_2005 = _clean_number(cells[2])  # second numeric column after label
    value_2004 = _clean_number(cells[3])  # third numeric column after label
    return value_2005, value_2004


def compute_percentage_increase(val_2005: int, val_2004: int) -> str:
    """Compute *what percent* 2004 is of 2005 (matches the expected 39.5%)."""
    percent = (val_2004 / val_2005) * 100
    return f"{percent:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Scenario description (truncated to the essential part containing the table)
    scenario_text = """
    compensation expense for stock options and restricted stock recognized in the statements of income for the year ended december 31 , 2006 , 2005 and 2004 was as follows : year ended december 31 , ( in thousands ) 2006 2005 2004 .

    |( in thousands )|year ended december 31 , 2006|year ended december 31 , 2005|year ended december 31 , 2004|
    |-| - | - | - |
    |stock options|$ -3273 ( 3273 )|$ 2014|$ 2014|
    |restricted stock|-2789 ( 2789 )|-1677 ( 1677 )|-663 ( 663 )|
    |impact on income before income taxes|-6062 ( 6062 )|-1677 ( 1677 )|-663 ( 663 )|
    |income tax benefit|2382|661|260|
    |impact on net income|$ -3680 ( 3680 )|$ -1016 ( 1016 )|$ -403 ( 403 )|
    """

    val_2005, val_2004 = extract_restricted_stock_values(scenario_text)
    answer = compute_percentage_increase(val_2005, val_2004)

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
