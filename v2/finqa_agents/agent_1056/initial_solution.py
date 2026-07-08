import argparse
import re

SCENARIO = """
adobe systems incorporated notes to consolidated financial statements ( continued ) we review our goodwill for impairment annually , or more frequently , if facts and circumstances warrant a review .
...
----
Table:

||weighted averageuseful life ( years )|
|-|-|
|purchased technology|6|
|customer contracts and relationships|10|
|trademarks|8|
|acquired rights to use technology|8|
|localization|1|
|other intangibles|3|
----
"""

def extract_useful_life_for_trademarks(text: str) -> float:
    """Parses the table embedded in the scenario text and returns the useful life (in years)
    for the row corresponding to trademarks. If not found, raises ValueError.
    The table rows are expected to be formatted in markdown style using pipe (|) delimiters.
    """
    table_section_match = re.search(r"Table:(.*?)----", text, re.S | re.I)
    if not table_section_match:
        raise ValueError("Table section not found in the scenario description.")

    table_section = table_section_match.group(1)
    # Split the section into individual lines, strip whitespace
    lines = [ln.strip() for ln in table_section.splitlines() if ln.strip()]

    # Iterate over lines that look like data rows (start with a single pipe)
    for line in lines:
        if not line.startswith("|"):
            continue  # Skip header separators like '||weighted...' or '|-|-|'
        # Remove leading and trailing pipe then split
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) < 2:
            continue  # malformed row – skip
        asset_name, life_str = cells[0].lower(), cells[1]
        if asset_name == 'trademarks':
            # Convert life_str to float (it might be int)
            try:
                return float(life_str)
            except ValueError:
                raise ValueError(f"Unable to convert useful life '{life_str}' to float.")

    raise ValueError("Row for trademarks not found in table.")

def compute_amortization_rate(useful_life_years: float) -> str:
    """Given useful life in years, compute yearly amortization rate as a percentage string."""
    rate = (1.0 / useful_life_years) * 100.0
    # Format with one decimal, drop trailing .0 if possible
    if rate.is_integer():
        return f"{int(rate)}%"
    return f"{rate:.1f}%".rstrip('0').rstrip('.') + '%'


def main(output_file: str):
    useful_life = extract_useful_life_for_trademarks(SCENARIO)
    answer = compute_amortization_rate(useful_life)
    with open(output_file, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the yearly amortization rate related to trademarks.")
    parser.add_argument("--output", required=True, help="File to write the answer.")
    args = parser.parse_args()
    main(args.output)
