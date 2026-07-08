import argparse
import re

table_str = """
|net earnings ( loss ) attributable to devon|2017 $ 898|change +185% ( +185 % )|2016* $ -1056 ( 1056 )|change +92% ( +92 % )|2015* $ -12896 ( 12896 )|
|net earnings ( loss ) per diluted share attributable to devon|$ 1.70|+181% ( +181 % )|$ -2.09 ( 2.09 )|+93% ( +93 % )|$ -31.72 ( 31.72 )|
|core earnings ( loss ) attributable to devon ( 1 )|$ 427|+217% ( +217 % )|$ -367 ( 367 )|- 430% ( 430 % )|$ 111|
|core earnings ( loss ) per diluted share attributable to devon ( 1 )|$ 0.81|+210% ( +210 % )|$ -0.73 ( 0.73 )|- 382% ( 382 % )|$ 0.26|
|retained production ( mboe/d )|541|- 4% ( 4 % )|563|- 3% ( 3 % )|580|
|total production ( mboe/d )|543|- 11% ( 11 % )|611|- 10% ( 10 % )|680|
|realized price per boe ( 2 )|$ 25.96|+39% ( +39 % )|$ 18.72|- 14% ( 14 % )|$ 21.68|
|operating cash flow|$ 2909|+94% ( +94 % )|$ 1500|- 69% ( 69 % )|$ 4898|
|capitalized expenditures including acquisitions|$ 2937|- 25% ( 25 % )|$ 3908|- 32% ( 32 % )|$ 5712|
|shareholder and noncontrolling interests distributions|$ 481|- 8% ( 8 % )|$ 525|- 19% ( 19 % )|$ 650|
|cash and cash equivalents|$ 2673|+36% ( +36 % )|$ 1959|- 15% ( 15 % )|$ 2310|
|total debt|$ 10406|+2% ( +2 % )|$ 10154|- 22% ( 22 % )|$ 13032|
|reserves ( mmboe )|2152|+5% ( +5 % )|2058|- 6% ( 6 % )|2182|
"""

def clean_number(cell: str) -> float:
    """Convert a cell like '$ 1500' to float(1500). Handles commas and parentheses."""
    # remove dollar sign, commas, percentage signs, asterisks and spaces
    cell = cell.replace('$', '').replace(',', '').replace('*', '').strip()
    # pick only first token before space if necessary (e.g., "1500", or "-1056")
    # extract numeric with optional minus and decimals
    m = re.search(r'-?\d+(?:\.\d+)?', cell)
    if not m:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return float(m.group(0))

def extract_value(row_name: str) -> float:
    for line in table_str.strip().split('\n'):
        if not line.strip().startswith('|'):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if cells[0].lower() == row_name.lower():
            if len(cells) < 4:
                raise ValueError('Unexpected table format for row')
            return clean_number(cells[3])  # 2016 value is in the 4th column (index 3)
    raise ValueError(f"Row '{row_name}' not found in table")

def main(output_path: str):
    # Extract 2016 operating cash flow and total debt
    ocf_2016 = extract_value('operating cash flow')
    debt_2016 = extract_value('total debt')

    # According to the sample, the desired ratio is total debt divided by operating cash flow
    ratio = debt_2016 / ocf_2016 if ocf_2016 != 0 else float('inf')

    # Round to two decimals to match the provided correct answer format
    answer = f"{ratio:.2f}"

    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Compute ratio of total debt to operating cash flow for 2016.')
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)