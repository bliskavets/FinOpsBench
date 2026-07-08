import argparse
import re

# Full scenario description including the table. In a real setting this would be given
SCENARIO = """
morgan stanley notes to consolidated financial statements 2014 ( continued ) consumer price index ) .
senior debt also may be structured to be callable by the company or extendible at the option of holders of the senior debt securities .
debt containing provisions that effectively allow the holders to put or extend the notes aggregated $ 1175 million at december 31 , 2013 and $ 1131 million at december 31 , 2012 .
in addition , separate agreements are entered into by the company 2019s subsidiaries that effectively allow the holders to put the notes aggregated $ 353 million at december 31 , 2013 and $ 1895 million at december 31 , 2012 .
subordinated debt and junior subordinated debentures generally are issued to meet the capital requirements of the company or its regulated subsidiaries and primarily are u.s .
dollar denominated .
senior debt 2014structured borrowings .
...
----
Table:

||2013|2012|2011|
|-|-|-|-|
|weighted average coupon of long-term borrowings at period-end ( 1 )|4.4% ( 4.4 % )|4.4% ( 4.4 % )|4.0% ( 4.0 % )|
|effective average borrowing rate for long-term borrowings after swaps at period-end ( 1 )|2.2% ( 2.2 % )|2.3% ( 2.3 % )|1.9% ( 1.9 % )|
----

( 1 ) included in the weighted average and effective average calculations are non-u.s .
"""


def _extract_percentage(text: str) -> float:
    """Given a cell like '4.4% ( 4.4 % )' return 4.4 as float"""
    match = re.search(r"([0-9]+\.?[0-9]*)\s*%", text)
    if not match:
        raise ValueError(f"Cannot extract percentage from {text}")
    return float(match.group(1))


def parse_table_for_2012_values(scenario: str):
    coupon_2012 = None
    effective_2012 = None
    for line in scenario.splitlines():
        line = line.strip()
        # identify the two rows of interest
        if line.startswith("|weighted average coupon"):
            # split by '|' and ignore the first two empty/label parts
            parts = [p.strip() for p in line.split('|') if p != '']
            # parts now: [row_name, 2013_cell, 2012_cell, 2011_cell]
            coupon_2012 = _extract_percentage(parts[2])  # index 2 -> 2012 column
        elif line.startswith("|effective average borrowing rate"):
            parts = [p.strip() for p in line.split('|') if p != '']
            effective_2012 = _extract_percentage(parts[2])  # index 2 -> 2012 column
    if coupon_2012 is None or effective_2012 is None:
        raise ValueError("Failed to locate required data in scenario table")
    return coupon_2012, effective_2012


def compute_difference(coupon: float, effective: float) -> float:
    """Return the difference coupon - effective rounded to one decimal place"""
    diff = round(coupon - effective, 1)
    return diff


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write answer to')
    args = parser.parse_args()

    coupon_2012, effective_2012 = parse_table_for_2012_values(SCENARIO)
    diff = compute_difference(coupon_2012, effective_2012)
    answer = f"{diff}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()