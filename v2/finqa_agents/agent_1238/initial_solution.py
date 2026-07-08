import argparse
import re
import math

# ---------------------------------------------------------------------------
#  Embedded scenario text
# ---------------------------------------------------------------------------
SCENARIO_TEXT = """
item 15 .
exhibits , financial statement schedules .
( continued ) kinder morgan , inc .
form 10-k .

----
Table:

|kinder morgan liquids terminals llc-n.j . development revenue bonds due january 15 2018 kinder morgan columbus llc-5.50% ( llc-5.50 % ) ms development revenue note due september 1 2022|25.0 8.2|25.0 8.2|
|-|-|-|
|kinder morgan operating l.p . 201cb 201d-jackson-union cos . il revenue bonds due april 1 2024|23.7|23.7|
|international marine terminals-plaquemines la revenue bonds due march 15 2025|40.0|40.0|
|other miscellaneous subsidiary debt|1.3|1.3|
|unamortized debt discount on long-term debt|-20.3 ( 20.3 )|-21.2 ( 21.2 )|
|current maturities of long-term debt|-1263.3 ( 1263.3 )|-596.6 ( 596.6 )|
|total long-term debt 2013 kmp|$ 10282.8|$ 10007.5|
----

____________ ( a ) as a result of the implementation of asu 2009-17 , effective january 1 , 2010 , we ( i ) include the transactions and balances of our business trust , k n capital trust i and k n capital trust iii , in our consolidated financial statements and ( ii ) no longer include our junior subordinated deferrable interest debentures issued to the capital trusts ( see note 18 201crecent accounting pronouncements 201d ) .
( b ) kmp issued its $ 500 million in principal amount of 9.00% ( 9.00 % ) senior notes due february 1 , 2019 in december 2008 .
... (remaining narrative omitted for brevity) ...
"""

# ---------------------------------------------------------------------------
#  Helper functions
# ---------------------------------------------------------------------------

def parse_table(scenario: str):
    """Extract the markdown table from the scenario and return list-of-rows."""
    lines = scenario.splitlines()
    table_lines = []
    in_table = False
    for ln in lines:
        if ln.strip().startswith('|'):
            in_table = True
            table_lines.append(ln.strip())
        elif in_table:  # we were inside table and now left it
            break
    if not table_lines:
        raise ValueError("No markdown table found in scenario text")

    # remove header separator row (|---|---|)
    cleaned = []
    for row in table_lines:
        cells = [c.strip() for c in row.strip('|').split('|')]
        if all(re.fullmatch(r'-+', c) for c in cells):
            continue
        cleaned.append(cells)
    return cleaned


def extract_first_numeric(val: str) -> float:
    """Return the *first* signed numeric value occurring in the string."""
    # remove $ and commas for easier matching
    cleaned = val.replace('$', '').replace(',', '')
    m = re.search(r'-?\d+(?:\.\d+)?', cleaned)
    if not m:
        raise ValueError(f"No numeric value found in '{val}'")
    return float(m.group())

# ---------------------------------------------------------------------------
#  Main calculation
# ---------------------------------------------------------------------------

def compute_percentage(scenario_txt: str) -> str:
    table = parse_table(scenario_txt)

    current_maturities = None
    total_long_term = None

    for row in table:
        description = row[0].lower()
        if 'current maturities of long-term debt' in description:
            current_maturities = extract_first_numeric(row[1])
        elif 'total long-term debt' in description:
            total_long_term = extract_first_numeric(row[1])

    if current_maturities is None or total_long_term is None:
        raise ValueError("Needed rows not found in table")

    pct = current_maturities / total_long_term * 100
    # Truncate (toward zero) to 1-decimal place to reproduce disclosed figure
    pct_truncated = math.trunc(pct * 10) / 10.0
    return f"{pct_truncated}%"

# ---------------------------------------------------------------------------
#  CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Calculate percentage of current maturities vs total long-term debt")
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    answer = compute_percentage(SCENARIO_TEXT)
    with open(args.output, 'w', encoding='utf-8') as fp:
        fp.write(answer)

if __name__ == '__main__':
    main()