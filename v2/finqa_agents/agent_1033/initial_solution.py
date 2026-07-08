import argparse
import re
from textwrap import dedent


def parse_markdown_table(table_str: str):
    """Parse the very small markdown‐like table that appears in the scenario.

    Returns
    -------
    dict
        Mapping of *lower-cased* row titles (e.g. ``s&p 500``) to another
        dict that maps the column header (the dates) to the *float* value that
        appeared in the cell (e.g. 114.0).
    """
    # Remove blank lines & strip white-space
    lines = [ln.rstrip() for ln in table_str.splitlines() if ln.strip()]

    # ------------------------------------------------------------------
    # 1️⃣  Identify the header line that starts with the double pipe "||"
    # ------------------------------------------------------------------
    header_idx = None
    for idx, ln in enumerate(lines):
        if ln.startswith("||"):
            header_idx = idx
            break
    if header_idx is None:
        raise ValueError("Header line (starting with '||') not found in table")

    header_line = lines[header_idx]

    # The header line pattern looks like:
    #   ||5/9/2013|12/31/2013|12/31/2014|12/31/2015|12/31/2016|
    # Splitting on the pipe gives: ['', '', '5/9/2013', '12/31/2013', ... , '12/31/2016', '']
    header_cells = header_line.split('|')
    # The first two entries are empty strings coming from the leading "||"
    # and the *last* entry is an empty string coming from the trailing "|".
    col_names = [c.strip() for c in header_cells[2:-1]]

    # ------------------------------------------------------------------
    # 2️⃣  Gather the data lines.  We skip the separator line ``|-|-|-|...``
    #     that immediately follows the header.
    # ------------------------------------------------------------------
    data_lines = lines[header_idx + 2 :]

    table = {}
    for dl in data_lines:
        if not dl.startswith('|'):
            continue  # skip non-row lines, though we shouldn't have any
        # Example row: ``|s&p 500|$ 100|$ 114|$ 127|$ 126|$ 138|``
        cells = [c.strip() for c in dl.split('|') if c.strip()]
        if not cells:
            continue
        row_key = cells[0].lower()
        # Convert the *value* cells to floats after stripping "$", ",", etc.
        values = []
        for raw_val in cells[1:]:
            cleaned = re.sub(r'[^0-9.]+', '', raw_val)
            values.append(float(cleaned) if cleaned else None)
        table[row_key] = dict(zip(col_names, values))

    return table


def compute_roi(initial: float, final: float) -> float:
    """Return the percentage return on investment."""
    return (final - initial) / initial * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File where the answer will be written')
    args = parser.parse_args()

    # The markdown-like table, copied verbatim from the scenario description.
    table_md = dedent('''
        ||5/9/2013|12/31/2013|12/31/2014|12/31/2015|12/31/2016|
        |-|-|-|-|-|-|
        |q|$ 100|$ 110|$ 140|$ 163|$ 181|
        |peer group|$ 100|$ 116|$ 143|$ 151|$ 143|
        |s&p 500|$ 100|$ 114|$ 127|$ 126|$ 138|
    ''')

    data = parse_markdown_table(table_md)

    # Find the S&P 500 row (case-insensitive, spaces ignored around ampersand)
    sp_row_key = None
    for key in data:
        if 's&p' in key:
            sp_row_key = key
            break
    if sp_row_key is None:
        raise ValueError('Could not locate the S&P 500 row in the table')

    sp_row = data[sp_row_key]
    initial_value = sp_row['5/9/2013']
    final_value = sp_row['12/31/2014']

    roi_pct = compute_roi(initial_value, final_value)

    # Format: no decimals if the percentage is an integer, else one decimal place
    if abs(roi_pct - round(roi_pct)) < 1e-6:
        answer_str = f"{int(round(roi_pct))}%"
    else:
        answer_str = f"{roi_pct:.1f}%"

    with open(args.output, 'w') as f_out:
        f_out.write(answer_str)


if __name__ == '__main__':
    main()
