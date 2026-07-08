import argparse
import re

# Full scenario text (including the embedded markdown-style table)
SCENARIO_TEXT = """
marathon oil corporation notes to consolidated financial statements ( g ) this obligation relates to a lease of equipment at united states steel 2019s clairton works cokemaking facility in pennsylvania .
we are the primary obligor under this lease .
under the financial matters agreement , united states steel has assumed responsibility for all obligations under this lease .
this lease is an amortizing financing with a final maturity of 2012 .
( h ) these notes are senior secured notes of marathon oil canada corporation .
the notes are secured by substantially all of marathon oil canada corporation 2019s assets .
in january 2008 , we provided a full and unconditional guarantee covering the payment of all principal and interest due under the senior notes .
( i ) these obligations as of december 31 , 2009 include $ 36 million related to assets under construction at that date for which a capital lease will commence upon completion of construction .
the amounts currently reported are based upon the percent of construction completed as of december 31 , 2009 and therefore do not reflect future minimum lease obligations of $ 164 million related to the asset .
( j ) payments of long-term debt for the years 2010 - 2014 are $ 102 million , $ 246 million , $ 1492 million , $ 287 million and $ 802 million .
united steel is due to pay $ 17 million in 2010 , $ 161 million in 2011 , $ 19 million in 2012 , and $ 11 for year 2014 .
( k ) in the event of a change in control , as defined in the related agreements , debt obligations totaling $ 662 million at december 31 , 2009 , may be declared immediately due and payable .
( l ) see note 16 for information on interest rate swaps .
20 .
asset retirement obligations the following summarizes the changes in asset retirement obligations : ( in millions ) 2009 2008 .

----
Table:

|( in millions )|2009|2008|
|-|-|-|
|asset retirement obligations as of january 1|$ 965|$ 1134|
|liabilities incurred including acquisitions|14|30|
|liabilities settled|-65 ( 65 )|-94 ( 94 )|
|accretion expense ( included in depreciation depletion and amortization )|64|66|
|revisions to previous estimates|124|24|
|held for sale|-|-195 ( 195 )|
|asset retirement obligations as of december 31 ( a )|$ 1102|$ 965|
----

asset retirement obligations as of december 31 ( a ) $ 1102 $ 965 ( a ) includes asset retirement obligation of $ 3 and $ 2 million classified as short-term at december 31 , 2009 , and 2008. .
"""


###############################################################################
# Helpers
###############################################################################

def _clean_numeric(cell: str) -> float:
    """Convert a table cell like '$ 965' or '-65 ( 65 )' to a float.

    The function removes everything except digits, minus signs, and decimal
    points from the *first* numeric token it encounters.
    """
    # find the first occurrence of a number, including a possible minus sign
    match = re.search(r"-?\d+(?:\.\d+)?", cell)
    if not match:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return float(match.group())


def _extract_table_block(text: str) -> list[str]:
    """Return the lines belonging to the markdown table embedded in *text*."""
    lines = [ln.rstrip() for ln in text.splitlines()]

    # Find the first line that starts with the table header.
    start_idx = None
    for idx, ln in enumerate(lines):
        if ln.startswith('|( in millions )'):
            start_idx = idx
            break
    if start_idx is None:
        raise RuntimeError("Table header not found in scenario text.")

    # Collect table lines until we hit the closing '----' delimiter.
    table_lines = []
    for ln in lines[start_idx:]:
        if ln.startswith('----'):  # reached the end delimiter
            break
        if ln.startswith('|'):
            # keep only markdown table rows
            table_lines.append(ln)
    return table_lines


def _parse_table(table_lines: list[str]):
    """Return a dict mapping (row_label -> {year: value})."""
    # First row is header: |( in millions )|2009|2008|
    header_cells = [c.strip() for c in table_lines[0].strip('|').split('|')]
    year_columns = {year: idx for idx, year in enumerate(header_cells) if year.isdigit()}
    if '2008' not in year_columns:
        raise RuntimeError("Year 2008 column not found in header row.")

    data = {}
    for row in table_lines[1:]:  # subsequent rows
        # Skip separator rows like '|-|-|-|'
        if set(row.replace('|', '').strip()) <= {'-'}:
            continue
        cells = [c.strip() for c in row.strip('|').split('|')]
        label = cells[0].lower()
        for yr, col_idx in year_columns.items():
            # Guard against missing columns in malformed rows
            if col_idx < len(cells):
                try:
                    val = _clean_numeric(cells[col_idx])
                except ValueError:
                    continue
                data.setdefault(label, {})[int(yr)] = val
    return data


def compute_percentage_decrease(start_val: float, end_val: float) -> float:
    """Return percentage change from *start_val* to *end_val* (end-start)/start*100."""
    return (end_val - start_val) / start_val * 100.0


###############################################################################
# Main entry-point
###############################################################################

def main(output_path: str):
    table_lines = _extract_table_block(SCENARIO_TEXT)
    parsed = _parse_table(table_lines)

    # We need: start-of-year 2008 value (which is the Jan-1 figure) and the
    # end-of-year 2008 value (Dec-31 figure).
    jan1_2008 = parsed['asset retirement obligations as of january 1'][2008]
    dec31_2008 = parsed['asset retirement obligations as of december 31 ( a )'][2008]

    pct_change = compute_percentage_decrease(jan1_2008, dec31_2008)

    # Round to one decimal place as required in the example answer
    answer = f"{round(pct_change, 1)}%"

    with open(output_path, 'w') as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage decrease in ARO from 2007 to 2008.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    main(args.output)