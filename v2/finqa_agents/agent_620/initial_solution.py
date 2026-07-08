import argparse
import re

SCENARIO = r"""
on october 21 , 2004 , the hartford declared a dividend on its common stock of $ 0.29 per share payable on january 3 , 2005 to shareholders of record as of december 1 , 2004 .
... (full scenario text shortened) ...
----
Table:

|cash flow|2004|2003|2002|
|-|-|-|-|
|net cash provided by operating activities|$ 2634|$ 3896|$ 2577|
|net cash used for investing activities|$ -2401 ( 2401 )|$ -8387 ( 8387 )|$ -6600 ( 6600 )|
|net cash provided by financing activities|$ 477|$ 4608|$ 4037|
|cash 2014 end of year|$ 1148|$ 462|$ 377|
----
"""

# Keys we are interested in and the sign logic is embedded in the number
TARGET_ROWS = {
    "net cash provided by operating activities": None,
    "net cash used for investing activities": None,
    "net cash provided by financing activities": None,
}


def _extract_table_block(text: str) -> str:
    """Return the substring representing the markdown table."""
    # Find the first line that starts the markdown table (header with |cash flow|)
    lines = text.splitlines()
    inside = False
    collected = []
    for line in lines:
        if '|cash flow' in line.lower():
            inside = True
        if inside:
            collected.append(line)
            # table ends when we hit a line that does not start with '|' but after we already started
            if inside and (line.strip() == '----' or (line and not line.strip().startswith('|'))):
                break
    return '\n'.join(collected)


def _clean_number(cell: str) -> int:
    """Convert a cell like '$ -2401 ( 2401 )' or '$ 2634' to int (e.g., -2401 or 2634)."""
    # remove $ , commas and parentheses info after number
    # we only care about the first number which carries the sign
    # find first signed/unsigned integer in the string
    match = re.search(r'[-+]?[0-9,]+', cell)
    if not match:
        raise ValueError(f"Could not parse number from cell: {cell}")
    num_str = match.group(0).replace(',', '')
    return int(num_str)


def compute_net_change_2004(scenario: str) -> int:
    table_block = _extract_table_block(scenario.lower())
    rows = [row for row in table_block.split('\n') if row.strip().startswith('|')]

    for row in rows:
        # split ignoring leading and trailing | if present
        parts = [p.strip() for p in row.strip('|').split('|')]
        if len(parts) < 2:
            continue
        row_name = parts[0]
        if row_name in TARGET_ROWS:
            value_cell = parts[1]  # 2004 column
            TARGET_ROWS[row_name] = _clean_number(value_cell)

    if None in TARGET_ROWS.values():
        missing = [k for k, v in TARGET_ROWS.items() if v is None]
        raise ValueError(f"Missing values for rows: {missing}")

    operating = TARGET_ROWS["net cash provided by operating activities"]
    investing = TARGET_ROWS["net cash used for investing activities"]
    financing = TARGET_ROWS["net cash provided by financing activities"]

    net_change = operating + investing + financing
    return net_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer to.')
    args = parser.parse_args()

    answer = compute_net_change_2004(SCENARIO)

    with open(args.output, 'w') as f:
        f.write(str(answer))


if __name__ == '__main__':
    main()
