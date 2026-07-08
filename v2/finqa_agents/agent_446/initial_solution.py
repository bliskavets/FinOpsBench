import re
import argparse
from decimal import Decimal, ROUND_HALF_UP


def parse_table(table_str: str):
    """Parses a Markdown-style table into a nested dict[row][year] = value (int).

    The header row is expected to contain the years (e.g., 2011, 2010, …).
    Any non-numeric row names and decorations (like $ or commas) are removed
    when converting the cell value to an integer.
    """
    # keep only lines that start with a table pipe
    data_lines = [ln.rstrip() for ln in table_str.splitlines() if ln.lstrip().startswith('|')]
    if len(data_lines) < 3:
        raise ValueError('Table looks incomplete – need header, separator and at least one data row.')

    # ------------------------------------------------------------------
    # 1️⃣  Identify the year columns & their positions in the header row
    # ------------------------------------------------------------------
    header_cells_raw = data_lines[0].split('|')  # keeps empty strings for leading / trailing pipes
    years: list[str] = []
    year_indices: list[int] = []
    for idx, cell in enumerate(header_cells_raw):
        cell_stripped = cell.strip()
        if re.fullmatch(r'\d{4}', cell_stripped):  # a 4-digit year like 2011
            years.append(cell_stripped)
            year_indices.append(idx)
    if not years:
        raise ValueError('Could not find any year columns in the header.')

    # ------------------------------------------------------------------
    # 2️⃣  Parse the remaining rows using the column indices identified
    # ------------------------------------------------------------------
    table: dict[str, dict[str, int]] = {}
    for row in data_lines[2:]:  # skip header and the |-|-|-| separator row
        row_cells_raw = row.split('|')
        if len(row_cells_raw) <= max(year_indices):
            # malformed row – skip
            continue
        row_name = row_cells_raw[1].strip().lower()  # first cell after leading pipe is the row name
        table[row_name] = {}
        for year, col_idx in zip(years, year_indices):
            if col_idx >= len(row_cells_raw):
                continue
            raw_val = row_cells_raw[col_idx].strip()
            # extract the *first* signed/unsigned integer in the cell
            m = re.search(r'-?\d[\d,]*', raw_val)
            if not m:
                continue
            num_str = m.group(0).replace(',', '')  # remove thousand separators if any
            table[row_name][year] = int(num_str)
    return table


def compute_growth_rate(beginning: int, ending: int) -> str:
    """Return growth rate (as a percentage string, 1 decimal place, HALF_UP)."""
    growth = (Decimal(ending) - Decimal(beginning)) / Decimal(beginning) * Decimal(100)
    rounded = growth.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    return f"{rounded}%"


def main(output_path: str):
    table_str = """
    ||2011|2010|
    |-|-|-|
    |beginning balance|$ 156925|$ 218040|
    |gross increases in unrecognized tax benefits 2013 prior year tax positions|11901|9580|
    |gross decreases in unrecognized tax benefits 2013 prior year tax positions|-4154 ( 4154 )|-7104 ( 7104 )|
    |gross increases in unrecognized tax benefits 2013 current year tax positions|32420|15108|
    |settlements with taxing authorities|-29101 ( 29101 )|-70484 ( 70484 )|
    |lapse of statute of limitations|-3825 ( 3825 )|-7896 ( 7896 )|
    |foreign exchange gains and losses|-559 ( 559 )|-319 ( 319 )|
    |ending balance|$ 163607|$ 156925|
    """

    parsed_table = parse_table(table_str)
    beginning_2011 = parsed_table['beginning balance']['2011']
    ending_2011 = parsed_table['ending balance']['2011']

    answer = compute_growth_rate(beginning_2011, ending_2011)

    with open(output_path, 'w') as fp:
        fp.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output answer file')
    args = parser.parse_args()
    main(args.output)