import argparse
import re

SCENARIO_TABLE = """|( in millions )|2013|2012|2011|
|-|-|-|-|
|net cash provided by operating activities|$ 20776|$ 18884|$ 20963|
|net cash used for investing activities|-18073 ( 18073 )|-14060 ( 14060 )|-10301 ( 10301 )|
|net cash used for financing activities|-5498 ( 5498 )|-1408 ( 1408 )|-11100 ( 11100 )|
|effect of exchange rate fluctuations on cash and cash equivalents|-9 ( 9 )|-3 ( 3 )|5|
|net increase ( decrease ) in cash and cash equivalents|$ -2804 ( 2804 )|$ 3413|$ -433 ( 433 )|
"""


def extract_amount(text: str) -> int:
    """Convert a cash flow cell like "$ 20776" to an int 20776.
    The numbers are in millions so we keep the integer value."""
    # Remove anything that is not digit or minus sign
    cleaned = re.sub(r"[^0-9-]", "", text)
    if cleaned == "":
        raise ValueError(f"Cannot extract amount from cell: {text}")
    return int(cleaned)


def get_operating_cash_flows(table: str):
    """Parse the mini-markdown table and return a dict {year: amount}."""
    # Find the line that starts with |net cash provided by operating activities|
    target_line = None
    for line in table.splitlines():
        # remove leading/trailing whitespace
        stripped = line.strip()
        if stripped.lower().startswith("|net cash provided by operating activities"):
            target_line = stripped
            break
    if target_line is None:
        raise ValueError("Target row not found in the table")

    # Split by '|' and ignore the first empty entry due to leading pipe
    parts = [p.strip() for p in target_line.split('|')[1:]]
    # parts[0] is the row title, parts[1] -> 2013 value, parts[2] -> 2012, etc.
    years = [2013, 2012, 2011]
    values = {}
    for idx, year in enumerate(years, start=1):
        cell = parts[idx]
        values[year] = extract_amount(cell)
    return values


def calculate_percentage_increase(current: int, previous: int) -> float:
    """Return percentage increase from previous to current."""
    return (current - previous) / previous * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percentage increase in net cash provided by operating activities for 2013 vs 2012.")
    parser.add_argument('--output', required=True, help='Path to output file to write the answer')
    args = parser.parse_args()

    flows = get_operating_cash_flows(SCENARIO_TABLE)
    increase_pct = calculate_percentage_increase(flows[2013], flows[2012])

    # Round to nearest whole number to match "approximate" expectation
    approximate_pct = round(increase_pct)
    answer = f"{approximate_pct}%"

    # Write answer
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
