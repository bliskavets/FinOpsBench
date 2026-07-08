import argparse
import re

# Scenario description with the markdown style table embedded. In a real setting this
# would probably be read from a file but for this initial solution we hard-code the
# snippet we need in order to extract the data programmatically.
SCENARIO = """
|( $ in millions except per share amounts )|year ended december 31 2013 1st qtr|year ended december 31 2013 2nd qtr|year ended december 31 2013 3rd qtr|year ended december 31 2013 4th qtr|
|-|-|-|-|-|
|sales and service revenues|$ 1562|$ 1683|$ 1637|$ 1938|
|operating income ( loss )|95|116|127|174|
|earnings ( loss ) before income taxes|65|87|99|143|
|net earnings ( loss )|44|57|69|91|
|dividends declared per share|$ 0.10|$ 0.10|$ 0.10|$ 0.20|
|basic earnings ( loss ) per share|$ 0.88|$ 1.14|$ 1.38|$ 1.86|
|diluted earnings ( loss ) per share|$ 0.87|$ 1.12|$ 1.36|$ 1.82|
"""


def _clean_numeric(cell: str) -> float:
    """Convert a table cell to a float, removing $ and commas."""
    cell = cell.replace("$", "").replace(",", "").strip()
    # Some cells like "$ 0.10" may still have leading/trailing spaces
    try:
        return float(cell)
    except ValueError:
        # In case the value is something unexpected, try extracting with regex
        match = re.search(r"[-+]?[0-9]*\.?[0-9]+", cell)
        if match:
            return float(match.group(0))
        raise


def extract_row_values(row_name: str):
    """Extract the list of quarterly values for the specified row."""
    for line in SCENARIO.splitlines():
        if row_name.lower() in line.lower():
            # Split the markdown table row on '|', drop empty cells after strip
            parts = [p.strip() for p in line.split('|') if p.strip()]
            # parts[0] is the descriptor, the remaining are the quarterly values
            values_raw = parts[1:]
            return [_clean_numeric(v) for v in values_raw]
    raise ValueError(f"Row '{row_name}' not found in scenario table.")


def calculate_net_margin_2nd_qtr() -> str:
    """Calculate the net (operating) margin for 2013 2nd quarter as a percentage string."""
    sales = extract_row_values("sales and service revenues")[1]  # 2nd quarter -> index 1
    operating_income = extract_row_values("operating income")[1]

    margin = operating_income / sales  # expressed as decimal
    margin_pct = round(margin * 100, 1)  # one decimal place per example (6.9%)
    return f"{margin_pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the requested financial metric.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = calculate_net_margin_2nd_qtr()

    # Write the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
