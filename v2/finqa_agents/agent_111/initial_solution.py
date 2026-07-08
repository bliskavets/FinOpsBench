import argparse
import re

table_str = """
|( in millions )|2013|2012|2011|
|-|-|-|-|
|average u.s . short-duration advances|$ 2356|$ 1972|$ 1994|
|average non-u.s . short-duration advances|1393|1393|1585|
|average total short-duration advances|$ 3749|$ 3365|$ 3579|
"""

def parse_table(markdown_table: str):
    """Parse a GitHub-style markdown table and return the rows as lists.

    We purposely filter-out the separator row (the one made of dashes).
    """
    rows = []
    for raw_line in markdown_table.strip().splitlines():
        line = raw_line.strip()
        if not line.startswith('|'):
            # Ignore any narrative lines that do not start with a pipe
            continue

        # Split the line into cells (trim the leading & trailing pipe first)
        cells = [cell.strip() for cell in line.strip('|').split('|')]

        # Skip the header-separator line (e.g., |-|-|-|) — detect cells that are ONLY dashes
        if all(re.fullmatch(r"-+", c) for c in cells):
            continue

        rows.append(cells)
    return rows

def extract_values(rows):
    """Convert parsed rows into a nested dict: {row_title: {year: value}}

    Example output for the `average total short-duration advances` row::
        {
            'average total short-duration advances': {2013: 3749.0, 2012: 3365.0, 2011: 3579.0}
        }
    """
    if not rows:
        raise ValueError("Parsed table is empty — cannot extract values.")

    header = rows[0]  # first row contains the column names / years

    # Map year string -> column index (we only care about numeric years)
    year_to_idx = {int(col): idx for idx, col in enumerate(header) if col.isdigit()}

    data = {}
    for row in rows[1:]:
        key = row[0].lower()
        yearly_vals = {}
        for year, idx in year_to_idx.items():
            if idx >= len(row):
                continue  # malformed row
            raw_val = row[idx]
            # Remove $, commas, spaces, etc., leave digits and optional decimal point / minus sign
            cleaned = re.sub(r"[^0-9.\-]", "", raw_val)
            if cleaned == "":
                continue
            yearly_vals[year] = float(cleaned)
        data[key] = yearly_vals
    return data

def compute_growth_rate(values_dict, row_keyword: str, start_year: int, end_year: int) -> float:
    """Return the percentage growth (as a float, e.g., 11.4) for the specified row."""
    # Locate the row whose key contains the desired keyword (case-insensitive)
    target_key = None
    row_keyword = row_keyword.lower()
    for k in values_dict.keys():
        if row_keyword in k:
            target_key = k
            break
    if target_key is None:
        raise KeyError(f"Row containing '{row_keyword}' not found in table.")

    row_vals = values_dict[target_key]
    if start_year not in row_vals or end_year not in row_vals:
        raise KeyError("Requested years not present in the data.")

    start_val = row_vals[start_year]
    end_val = row_vals[end_year]
    growth_pct = (end_val - start_val) / start_val * 100.0
    return growth_pct

def main(output_path: str):
    rows = parse_table(table_str)
    values_dict = extract_values(rows)
    growth = compute_growth_rate(values_dict, "average total short-duration advances", 2012, 2013)
    # Format with one decimal place, followed by a percent sign
    answer = f"{growth:.1f}%"

    with open(output_path, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute growth rate for average total short-duration advances.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()
    main(args.output)