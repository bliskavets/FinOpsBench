import argparse
import re


def is_separator_line(line: str) -> bool:
    """Return True if the line is the markdown separator row (dashes only)."""
    # Strip leading/trailing pipes and spaces, then see if only dashes remain
    inner = line.strip().strip('|').strip()
    return inner != '' and set(inner.replace(' ', '')) <= {'-'}


def parse_table(table_str: str):
    """Parse a simple pipe (|) separated markdown-like table into a nested dict.

    Returns
    -------
    Dict[str, Dict[int, float]]
        { entity_name -> { year: value } }
    """
    # Remove empty lines and trim whitespace
    raw_lines = [ln for ln in (ln.strip() for ln in table_str.splitlines()) if ln]

    # Exclude the separator line (all dashes)
    data_lines = [ln for ln in raw_lines if not is_separator_line(ln)]

    # ------------------------------------------------------------------
    # Header processing – expected form: ||2007|2008|...|
    # ------------------------------------------------------------------
    header_line = data_lines[0]
    # Remove outer pipes and split
    header_cells = [c.strip() for c in header_line.strip().strip('|').split('|')]
    # The very first cell is expected to be an empty placeholder (for row labels)
    years = [int(cell) for cell in header_cells if cell]  # skip the empty one

    # ------------------------------------------------------------------
    # Data rows
    # ------------------------------------------------------------------
    table = {}
    for row_line in data_lines[1:]:
        cells = [c.strip() for c in row_line.strip().strip('|').split('|')]
        entity = cells[0].lower()  # store as lower-case for easy lookup
        # Convert monetary strings like "$ 55" or "55" to float
        values = {}
        for year, cell in zip(years, cells[1:]):
            numeric_str = cell.replace('$', '').replace(',', '').strip()
            values[year] = float(numeric_str)
        table[entity] = values

    return table


def compute_roi(start_val: float, end_val: float) -> float:
    """Return ROI percentage given start and end value."""
    return (end_val - start_val) / start_val * 100.0


def main(output_path: str):
    # The table copied from the scenario description
    table_md = """
    ||2007|2008|2009|2010|2011|2012|
    |-|-|-|-|-|-|-|
    |state street corporation|$ 100|$ 49|$ 55|$ 58|$ 52|$ 61|
    |s&p 500 index|100|63|80|92|94|109|
    |s&p financial index|100|45|52|59|49|63|
    """

    parsed = parse_table(table_md)
    state_street = parsed['state street corporation']
    start_val = state_street[2007]
    end_val = state_street[2009]

    roi_pct = round(compute_roi(start_val, end_val), 1)  # one decimal place
    answer = f"{roi_pct}%"  # formatted as percentage string

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()
    main(args.output)