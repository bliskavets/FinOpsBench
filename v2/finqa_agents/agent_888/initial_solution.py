import argparse
import re

TABLE = """
||12/07|12/08|12/09|12/10|12/11|12/12|
|-|-|-|-|-|-|-|
|fidelity national information services inc .|100.00|70.08|101.93|120.01|117.34|157.38|
|s&p 500|100.00|63.00|79.67|91.67|93.61|108.59|
|s&p supercap data processing & outsourced services|100.00|68.26|99.41|97.33|118.68|151.90|
"""

def parse_table(table_str):
    """Parses the GitHub-style markdown table into a list of rows (lists)."""
    rows = []
    for line in table_str.strip().splitlines():
        line = line.strip()
        # We care only for lines that start with a pipe and have more than the separator row
        if not line.startswith("|"):
            continue
        if re.match(r"^\|[- ]+\|", line):  # skip separator like |-|-
            continue
        # Remove leading and trailing pipe then split
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows.append(cells)
    return rows


def find_return(rows, company_name, period):
    # First row is header
    header = rows[0]
    try:
        period_idx = header.index(period)
    except ValueError:
        raise ValueError(f"Period {period} not found in table header")

    for r in rows[1:]:
        if r[0].lower().startswith(company_name.lower()):
            try:
                value = float(r[period_idx])
            except (ValueError, IndexError):
                raise ValueError("Invalid data for company/period")
            return value
    raise ValueError(f"Company {company_name} not found")


def compute_cumulative_percentage(base_value, final_value):
    return final_value - base_value


def main(output_path):
    rows = parse_table(TABLE)
    final_value = find_return(rows, "fidelity national information services inc .", "12/12")
    cumulative_percentage = compute_cumulative_percentage(100.0, final_value)
    answer = f"{cumulative_percentage:.2f}%"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
