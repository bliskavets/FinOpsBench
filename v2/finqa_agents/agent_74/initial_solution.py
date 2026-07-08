import argparse
import re

SCENARIO_TEXT = """
entergy louisiana , inc .
management's financial discussion and analysis setting any of entergy louisiana's rates .
therefore , to the extent entergy louisiana's use of the proceeds would ordinarily have reduced its rate base , no change in rate base shall be reflected for ratemaking purposes .
the sec approval for additional return of equity capital is now expired .
entergy louisiana's receivables from or ( payables to ) the money pool were as follows as of december 31 for each of the following years: .

----
Table:

|2004|2003|2002|2001|
|-|-|-|-|
|( in thousands )|( in thousands )|( in thousands )|( in thousands )|
|$ 40549|( $ 41317 )|$ 18854|$ 3812|
----

money pool activity used $ 81.9 million of entergy louisiana's operating cash flow in 2004 , provided $ 60.2 million in 2003 , and used $ 15.0 million in 2002 .
see note 4 to the domestic utility companies and system energy financial statements for a description of the money pool .
investing activities the decrease of $ 25.1 million in net cash used by investing activities in 2004 was primarily due to decreased spending on customer service projects , partially offset by increases in spending on transmission projects and fossil plant projects .
the increase of $ 56.0 million in net cash used by investing activities in 2003 was primarily due to increased spending on customer service , transmission , and nuclear projects .
financing activities the decrease of $ 404.4 million in net cash used by financing activities in 2004 was primarily due to : 2022 the net issuance of $ 98.0 million of long-term debt in 2004 compared to the retirement of $ 261.0 million in 2022 a principal payment of $ 14.8 million in 2004 for the waterford lease obligation compared to a principal payment of $ 35.4 million in 2003 ; and 2022 a decrease of $ 29.0 million in common stock dividends paid .
the decrease of $ 105.5 million in net cash used by financing activities in 2003 was primarily due to : 2022 a decrease of $ 125.9 million in common stock dividends paid ; and 2022 the repurchase of $ 120 million of common stock from entergy corporation in 2002 .
the decrease in net cash used in 2003 was partially offset by the following : 2022 the retirement in 2003 of $ 150 million of 8.5% ( 8.5 % ) series first mortgage bonds compared to the net retirement of $ 134.6 million of first mortgage bonds in 2002 ; and 2022 principal payments of $ 35.4 million in 2003 for the waterford 3 lease obligation compared to principal payments of $ 15.9 million in 2002 .
see note 5 to the domestic utility companies and system energy financial statements for details of long-term debt .
uses of capital entergy louisiana requires capital resources for : 2022 construction and other capital investments ; 2022 debt and preferred stock maturities ; 2022 working capital purposes , including the financing of fuel and purchased power costs ; and 2022 dividend and interest payments. .
"""

def extract_table_lines(text: str):
    """Return list of lines that belong to the markdown table."""
    in_table = False
    table_lines = []
    for line in text.splitlines():
        if line.strip().startswith('|') and line.strip().endswith('|'):
            # likely a markdown table line
            table_lines.append(line.strip())
        elif table_lines and line.strip() == '----':
            # reached the end separator
            break
    return table_lines


def parse_markdown_table(table_lines):
    """Very small markdown table parser -> returns a list of rows (each row is list of cell strings)."""
    rows = []
    for ln in table_lines:
        # remove leading and trailing '|', then split
        parts = ln.strip('|').split('|')
        cells = [p.strip() for p in parts]
        rows.append(cells)
    return rows


def to_number(cell: str) -> float:
    """Convert a monetary cell like '$ 40549' or '( $ 41317 )' into signed float"""
    cell = cell.replace(',', '')  # remove thousands separators if any
    # detect negative using parentheses
    negative = '(' in cell and ')' in cell
    # extract the digits
    digits = re.findall(r"[-]?\d+\.?\d*", cell)
    if not digits:
        raise ValueError(f"No numeric value found in cell: {cell}")
    value = float(digits[0])
    if negative:
        value *= -1
    return value


def compute_percent_change(old: float, new: float) -> float:
    return (new - old) / abs(old) * 100 if old != 0 else float('inf')


def main(output_path: str):
    # 1. Extract table lines
    table_lines = extract_table_lines(SCENARIO_TEXT)
    if not table_lines:
        raise RuntimeError("Failed to locate the markdown table in the scenario text.")

    # 2. Parse table rows
    rows = parse_markdown_table(table_lines)
    header_row = rows[0]

    # 3. Identify the row that contains the monetary values (the one containing '$')
    data_row = None
    for r in rows:
        if any('$' in cell for cell in r):
            data_row = r
            break
    if data_row is None:
        raise RuntimeError("Could not find the monetary values row in the table.")

    # 4. Build mapping year -> value
    year_to_value = {}
    for idx, cell in enumerate(header_row):
        year = cell.strip()
        if not year.isdigit():
            continue
        value_cell = data_row[idx] if idx < len(data_row) else None
        if value_cell is None:
            continue
        year_to_value[int(year)] = to_number(value_cell)

    # 5. Percent change from 2001 to 2002
    old = year_to_value[2001]
    new = year_to_value[2002]
    pct_change = compute_percent_change(old, new)

    # Round to nearest whole number and format with % sign
    answer = f"{round(pct_change)}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)