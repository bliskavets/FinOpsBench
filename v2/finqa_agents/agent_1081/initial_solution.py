import argparse
import re

SCENARIO_TEXT = """
republic services , inc .
notes to consolidated financial statements 2014 ( continued ) high quality financial institutions .
...
----
Table:

||2017|2016|2015|
|-|-|-|-|
|balance at beginning of year|$ 44.0|$ 46.7|$ 38.9|
|additions charged to expense|30.6|20.4|22.7|
|accounts written-off|-35.7 ( 35.7 )|-23.1 ( 23.1 )|-14.9 ( 14.9 )|
|balance at end of year|$ 38.9|$ 44.0|$ 46.7|
----
"""

def extract_beginning_balances(text: str):
    """Extract the beginning-of-year balances for 2017 and 2016 from the markdown style table."""
    # Find the line that contains the row of interest
    pattern = re.compile(r"\|\s*balance at beginning of year\s*\|([^\n]+)")
    match = pattern.search(text)
    if not match:
        raise ValueError("Cannot find the 'balance at beginning of year' row in the scenario text.")

    # Take the captured group and split by '|'
    row_content = match.group(1)  # this will be something like: '$ 44.0|$ 46.7|$ 38.9|'
    # ensure there is a trailing pipe to make split easier
    if not row_content.endswith('|'):
        row_content += '|'

    # Split and clean values
    cells = [c.strip() for c in row_content.split('|') if c.strip()]
    # According to the header, cells[0] -> 2017, cells[1] -> 2016
    def parse_currency(val: str) -> float:
        # remove any non-digit/decimal chars like '$' and ','
        cleaned = re.sub(r"[^0-9.\-]", "", val)
        return float(cleaned)

    try:
        bal_2017 = parse_currency(cells[0])
        bal_2016 = parse_currency(cells[1])
    except (IndexError, ValueError):
        raise ValueError("Unexpected table formatting when parsing balances.")

    return bal_2017, bal_2016

def compute_percent_decline(bal_2017: float, bal_2016: float) -> float:
    """Compute the percent decline from 2016 to 2017 (can be negative)."""
    return (bal_2017 - bal_2016) / bal_2016 * 100.0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    bal_2017, bal_2016 = extract_beginning_balances(SCENARIO_TEXT)
    percent_decline = compute_percent_decline(bal_2017, bal_2016)

    # Round to one decimal place as in the expected answer
    answer_str = f"{percent_decline:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()