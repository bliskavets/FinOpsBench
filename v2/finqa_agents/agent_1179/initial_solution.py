import argparse
import re

SCENARIO_AND_TABLE = r"""
2 0 0 8 a n n u a l r e p o r t stock performance graph the following graph sets forth the performance of our series a common , series b common stock , and series c common stock for the period september 18 , 2008 through december 31 , 2008 as compared with the performance of the standard and poor 2019s 500 index and a peer group index which consists of the walt disney company , time warner inc. , cbs corporation class b common stock , viacom , inc .
class b common stock , news corporation class a common stock , and scripps network interactive , inc .
the graph assumes $ 100 originally invested on september 18 , 2006 and that all subsequent dividends were reinvested in additional shares .
september 18 , september 30 , december 31 , 2008 2008 2008 .

----
Table:

||september 18 2008|september 30 2008|december 31 2008|
|-|-|-|-|
|disca|$ 100.00|$ 103.19|$ 102.53|
|discb|$ 100.00|$ 105.54|$ 78.53|
|disck|$ 100.00|$ 88.50|$ 83.69|
|s&p 500|$ 100.00|$ 96.54|$ 74.86|
|peer group|$ 100.00|$ 92.67|$ 68.79|
----

s&p 500 peer group ."""


def parse_markdown_table(text: str):
    """Parses the markdown table appearing in the provided text and returns a
    list of rows, each row being a list of cell strings."""
    # Extract the part between the first pair of | lines after the word Table:
    # We locate the separator line (|-|-|-|-|) which marks header separator
    lines = text.splitlines()
    # Find index of line that starts with '|-' (separator)
    sep_idx = None
    for idx, line in enumerate(lines):
        if re.match(r"\|[- ]+\|", line.strip()):
            sep_idx = idx
            break
    if sep_idx is None or sep_idx + 1 >= len(lines):
        return []
    # Data rows follow until a line starting with '----'
    data_rows = []
    for line in lines[sep_idx + 1:]:
        if line.strip().startswith('----'):
            break
        if not line.strip():
            continue
        if not line.strip().startswith('|'):
            continue
        data_rows.append([cell.strip() for cell in line.strip().strip('|').split('|')])
    return data_rows


def extract_numeric(value: str) -> float:
    """Extracts a float number from strings like '$ 100.00'."""
    # Remove anything that is not digit or dot or minus
    cleaned = re.sub(r"[^0-9.\-]", "", value)
    return float(cleaned) if cleaned else float('nan')


def main():
    # Parse the markdown table rows
    rows = parse_markdown_table(SCENARIO_AND_TABLE)
    if not rows:
        raise ValueError("Failed to parse table from scenario text")

    # Build a dict: label -> list of numeric values according to dates order
    data = {}
    for row in rows:
        label = row[0].lower()
        numeric_values = [extract_numeric(v) for v in row[1:]]
        data[label] = numeric_values

    # Mapping: series c -> 'disck'
    series_c_key = 'disck'
    sp500_key = 's&p 500'

    if series_c_key not in data or sp500_key not in data:
        raise ValueError("Required rows not found in the table")

    # We assume first value corresponds to Sept 18 2008 and last value to Dec 31 2008
    series_c_initial, series_c_final = data[series_c_key][0], data[series_c_key][-1]
    sp_initial, sp_final = data[sp500_key][0], data[sp500_key][-1]

    # Compute total return (percentage change)
    series_c_return = (series_c_final - series_c_initial) / series_c_initial
    sp_return = (sp_final - sp_initial) / sp_initial

    answer = "yes" if series_c_return > sp_return else "no"

    # CLI interface
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file path')
    args = parser.parse_args()

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
