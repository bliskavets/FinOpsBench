import argparse
import re

# Scenario description and table (embedded for initial solution)
TABLE_BLOCK = """
|cost of sales|$ 20628|$ 18733|$ 12569|
|research and development|75305|81444|51258|
|selling marketing general and administrative|51829|50988|40361|
|special charges|2538|2014|2014|
|total stock-based compensation expense|$ 150300|$ 151165|$ 104188|
"""

def extract_numeric(token: str) -> float:
    """Extract numeric value from a token like '$ 20628' or '75305'."""
    # Remove anything that is not digit or dot or minus
    cleaned = re.sub(r"[^0-9.\-]", "", token)
    if cleaned == "":
        raise ValueError(f"No numeric value found in token: {token}")
    return float(cleaned)

def compute_growth_rate(table_block: str, row_identifier: str, year_current_idx: int = 1, year_prev_idx: int = 2) -> float:
    """Compute year-over-year growth rate from the table.

    Args:
        table_block: raw markdown-ish table text.
        row_identifier: the row name to locate (e.g., 'research and development').
        year_current_idx: column index for current year (default 1 for 2019).
        year_prev_idx: column index for previous year (default 2 for 2018).
    Returns:
        growth rate as a decimal fraction (e.g., 0.075 for 7.5%).
    """
    for line in table_block.splitlines():
        if row_identifier.lower() in line.lower():
            # Split by '|', ignore first empty due to leading '|'
            parts = [p.strip() for p in line.split('|') if p.strip() != ""]
            if len(parts) < max(year_current_idx, year_prev_idx) + 1:
                raise ValueError("Table row does not have enough columns.")
            current_val = extract_numeric(parts[year_current_idx])
            prev_val = extract_numeric(parts[year_prev_idx])
            return (current_val - prev_val) / prev_val
    raise ValueError(f"Row with identifier '{row_identifier}' not found.")

def format_percentage(value: float) -> str:
    """Format decimal fraction as percentage with one decimal place and sign."""
    return f"{value*100:.1f}%" if value < 0 else f"+{value*100:.1f}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    growth_rate = compute_growth_rate(TABLE_BLOCK, "research and development")
    answer = format_percentage(growth_rate)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()