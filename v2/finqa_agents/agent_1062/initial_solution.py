import argparse
import re
import sys
from decimal import Decimal, ROUND_HALF_UP

def parse_table_from_text(text: str):
    """Very small markdown‐like table parser that returns a dict of rows.
    Keys will be the row description in lower case, values will be dict year->number.
    """
    # collect lines that look like table rows (start and end with '|')
    table_lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith('|') and ln.strip().endswith('|')]
    if not table_lines:
        raise ValueError("No markdown table detected in supplied text")

    # remove possible separator line (---)
    header = table_lines[0]
    header_cols = [c.strip().lower() for c in header.split('|')[1:-1]]  # skip empty leading/trailing

    # Build list of rows
    rows = {}
    for ln in table_lines[2:]:  # skip header and separator
        cols = [c.strip() for c in ln.split('|')[1:-1]]
        if not cols or len(cols) < 2:
            continue
        row_name = cols[0].lower()
        year_values = {}
        for idx, year in enumerate(header_cols[1:], start=1):  # skip first header col which is row label
            # clean number cells like "$ 4920" or "2955"
            raw_val = cols[idx] if idx < len(cols) else ''
            num_match = re.search(r"[-\d,.]+", raw_val.replace('$', '').replace(',', ''))
            if num_match:
                try:
                    year_values[int(year)] = float(num_match.group())
                except ValueError:
                    pass
        rows[row_name] = year_values
    return rows


def compute_ratio(table_rows: dict, numerator_row_key: str, denominator_row_key: str, year: int, rounding: int = 2):
    numerator = table_rows[numerator_row_key][year]
    denominator = table_rows[denominator_row_key][year]
    ratio = numerator / denominator
    # round using bankers rounding as typical financial rounding (half up)
    ratio_rounded = Decimal(ratio).quantize(Decimal('1.' + '0'*rounding), rounding=ROUND_HALF_UP)
    return float(ratio_rounded)


def main(output_path: str):
    # Embedding the scenario text including the table.
    scenario_text = """
new accounting pronouncements information regarding new accounting pronouncements is included in note 1 to the consolidated financial statements .
financial condition and liquidity the company generates significant ongoing cash flow .
increases in long-term debt have been used , in part , to fund share repurchase activities and acquisitions .
on november 15 , 2007 , 3m ( safety , security and protection services business ) announced that it had entered into a definitive agreement for 3m 2019s acquisition of 100 percent of the outstanding shares of aearo holding corp .
e83a a global leader in the personal protection industry that manufactures and markets personal protection and energy absorbing products e83a for approximately $ 1.2 billion .
the sale is expected to close towards the end of the first quarter of 2008 .
at december 31 .

----
Table:

|( millions )|2007|2006|2005|
|-|-|-|-|
|total debt|$ 4920|$ 3553|$ 2381|
|less : cash cash equivalents and marketable securities|2955|2084|1072|
|net debt|$ 1965|$ 1469|$ 1309|
----

cash , cash equivalents and marketable securities at december 31 , 2007 totaled approximately $ 3 billion , helped by strong cash flow generation and by the timing of debt issuances .
    """

    table_rows = parse_table_from_text(scenario_text)

    ratio = compute_ratio(table_rows,
                          numerator_row_key='total debt',
                          denominator_row_key='less : cash cash equivalents and marketable securities',
                          year=2007,
                          rounding=2)

    # Write the answer
    with open(output_path, 'w') as f:
        f.write(str(ratio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the ratio of total debt to cash equivalents for 2007")
    parser.add_argument('--output', required=True, help='Path to output file where the answer will be written')
    args = parser.parse_args()

    main(args.output)
