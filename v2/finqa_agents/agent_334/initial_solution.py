import argparse
import re

SCENARIO = """
management 2019s discussion and analysis sensitivity measures certain portfolios and individual positions are not included in var because var is not the most appropriate risk measure .
other sensitivity measures we use to analyze market risk are described below .
10% ( 10 % ) sensitivity measures .
... (truncated, not used for the calculation in this script) ...
"""

# The table reproduced from the scenario for programmatic access
RAW_TABLE = """
|asset categories|asset categories||
|-|-|-|
|in millions|2013|2012|
|equity1|$ 2256|$ 2471|
|debt|1522|1676|
|total|$ 3778|$ 4147|
"""

def parse_dollar(value: str) -> float:
    """Convert values like '$ 2256', '1522' or '-' into float.

    A dash ('-') that sometimes appears in markdown tables is interpreted as
    ``None`` here by returning ``None`` so that the calling code can decide to
    ignore such rows.
    """
    value = value.strip()
    if value in {"-", ""}:
        return None  # signify missing / separator data

    # remove dollar sign, commas, spaces
    cleaned = re.sub(r"[,$]", "", value).strip()
    if cleaned.startswith("$"):  # safety, although we removed $ already
        cleaned = cleaned[1:].strip()

    try:
        return float(cleaned)
    except ValueError:
        # If parsing fails, propagate a clearer error message
        raise ValueError(f"Cannot parse monetary value from '{value}'.")


def load_table(raw_table: str):
    """Parse the raw markdown table and return a dict mapping rows to 2013 values.

    Only rows that contain valid numeric data for 2013 are kept. Separator rows
    (e.g. '|-|-|-|') or header rows are ignored.
    """
    lines = [l.strip() for l in raw_table.splitlines() if l.strip()]
    mapping = {}

    for line in lines:
        if not line.startswith("|"):
            continue
        cols = line.split("|")[1:-1]  # discard the empty leading & trailing strings
        if len(cols) != 3:
            continue  # malformed line – skip

        asset_cat, val_2013, _ = [c.strip() for c in cols]
        # Skip header lines and separator lines
        if asset_cat.lower() in {"asset categories", "in millions", "-"}:
            continue
        # Attempt to parse the 2013 value; skip the row if it's not numeric
        numeric_val = parse_dollar(val_2013)
        if numeric_val is None:
            continue  # e.g. a separator row comprised of dashes

        mapping[asset_cat.lower()] = numeric_val
    return mapping


def calculate_equity_percentage(mapping: dict) -> str:
    """Calculate percentage of equity to total rounded to nearest integer."""
    equity_key = next((k for k in mapping.keys() if k.startswith("equity")), None)
    if equity_key is None:
        raise ValueError("Equity row not found in table.")

    equity_val = mapping[equity_key]
    total_val = mapping.get("total")
    if total_val is None:
        raise ValueError("Total row not found in table.")

    percentage = (equity_val / total_val) * 100.0
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    mapping = load_table(RAW_TABLE)
    answer = calculate_equity_percentage(mapping)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
