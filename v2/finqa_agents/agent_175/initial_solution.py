import argparse
import re
import sys

# Full scenario text copied from the prompt so that the code can reason over it
SCENARIO = """
2022 expand client relationships - the overall market we serve continues to gravitate beyond single-application purchases to multi-solution partnerships .
as the market dynamics shift , we expect our clients and prospects to rely more on our multidimensional service offerings .
our leveraged solutions and processing expertise can produce meaningful value and cost savings for our clients through more efficient operating processes , improved service quality and convenience for our clients' customers .
2022 build global diversification - we continue to deploy resources in global markets where we expect to achieve meaningful scale .
revenues by segment the table below summarizes our revenues by reporting segment ( in millions ) : .

----
Table:

||2017|2016|2015|
|-|-|-|-|
|ifs|$ 4630|$ 4525|$ 3809|
|gfs|4138|4250|2361|
|corporate and other|355|466|426|
|total consolidated revenues|$ 9123|$ 9241|$ 6596|
----

integrated financial solutions ( "ifs" ) the ifs segment is focused primarily on serving north american regional and community bank and savings institutions for transaction and account processing , payment solutions , channel solutions , digital channels , fraud , risk management and compliance solutions , lending and wealth and retirement solutions , and corporate liquidity , capitalizing on the continuing trend to outsource these solutions .
clients in this segment include regional and community banks , credit unions and commercial lenders , as well as government institutions , merchants and other commercial organizations .
these markets are primarily served through integrated solutions and characterized by multi-year processing contracts that generate highly recurring revenues .
"""


def extract_numeric(value: str) -> float:
    """Convert a cell value like '$ 9,241' or '4250' into a float."""
    # Remove dollar sign, commas and spaces
    cleaned = re.sub(r"[^0-9.]+", "", value)
    return float(cleaned) if cleaned else 0.0


def parse_table(text: str):
    """Parse the markdown-style table into a dict of rows -> {year: value}."""
    # Locate the table lines between the markdown separators
    in_table = False
    table_lines = []
    for line in text.splitlines():
        if line.strip().startswith("||2017"):
            in_table = True
        if in_table:
            table_lines.append(line.rstrip())
        # stop when we encounter '----' after starting
        if in_table and line.strip().startswith("----"):
            break
    # Remove header lines we don't need
    # Expect format like: |gfs|4138|4250|2361|
    data = {}
    for line in table_lines:
        if not line.startswith("|"):
            continue
        # Split by '|' but ignore first empty cell and last empty due to trailing |
        parts = [p.strip() for p in line.split('|')[1:-1]]
        # Header line with years has non-numeric first cell (empty for header) so skip
        if not parts or parts[0].lower() in {'2017', 'ifs', '-'}:
            # we'll handle rows individually; but the above check may skip wrongly; better approach below
            pass
        # We actually want all rows except markdown formatting line of dashes

    # Let's re-iterate properly
    for line in table_lines:
        if re.match(r"^\|[- ]+\|", line):
            continue  # skip separator row
        if not line.startswith('|'):
            continue
        parts = [p.strip() for p in line.split('|')[1:-1]]
        if not parts:
            continue
        row_name = parts[0].lower()
        # If first item is empty (header row) skip
        if row_name == '':
            continue
        # Expect three year columns after the name
        if len(parts) >= 4:
            year_values = {
                '2017': extract_numeric(parts[1]),
                '2016': extract_numeric(parts[2]),
                '2015': extract_numeric(parts[3]),
            }
            data[row_name] = year_values
    return data


def compute_percentage(table_dict, segment_row: str, year: str = '2016') -> str:
    segment_val = table_dict[segment_row][year]
    total_val = table_dict['total consolidated revenues'][year]
    percentage = (segment_val / total_val) * 100
    # Round to nearest whole number as appears in sample answer
    rounded = round(percentage)
    return f"{rounded}%"


def main(output_path: str):
    tbl = parse_table(SCENARIO)
    answer = compute_percentage(tbl, segment_row='gfs', year='2016')
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()
    main(args.output)
