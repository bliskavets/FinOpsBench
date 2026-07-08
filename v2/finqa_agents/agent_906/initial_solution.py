import argparse
import re

# Embedded table extracted from the scenario description (markdown-like)
table_markdown = """
|2007|$ 130206|
|-|-|
|2008|33117|
|2009|372725|
|2010|265915|
|2011|273761|
|thereafter|1261265|
|total maturities|2336989|
|less unamortized commission fees and discounts|-7936 ( 7936 )|
|senior notes payable and other debt|$ 2329053|
"""

def clean_number(value: str) -> int:
    """Convert a textual number that may contain $, commas, spaces or parentheses into an int."""
    # Remove dollar signs & commas first
    value = value.replace("$", "").replace(",", "")

    # Drop any parenthesis that are used simply as annotations
    value = re.sub(r"[()]", "", value)

    # Trim leftover whitespace
    value = value.strip()

    # Extract the leading numeric part (handles potential trailing notes)
    m = re.match(r"-?\d+", value)
    if not m:
        raise ValueError(f"Cannot parse integer from '{value}'.")
    return int(m.group(0))

def parse_markdown_table(txt: str) -> dict:
    """Return a mapping from the first column (lower-cased) to the cleaned numeric value."""
    rows = {}
    for raw in txt.strip().split("\n"):
        raw = raw.strip()
        if not raw or not raw.startswith("|"):
            continue
        cells = [c.strip() for c in raw.strip("|").split("|")]
        if len(cells) < 2:
            continue

        label, value = cells[0].lower(), cells[1]
        # skip the markdown separator row (|-|-|)
        if label == "-":
            continue
        try:
            rows[label] = clean_number(value)
        except ValueError:
            # ignore rows without a clean numeric value
            pass
    return rows

def percentage(part: int, whole: int) -> float:
    return round(100 * part / whole, 1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    data = parse_markdown_table(table_markdown)

    part_2011 = data.get("2011")
    total = data.get("total maturities")
    if part_2011 is None or total is None:
        raise KeyError("Required fields ('2011' or 'total maturities') missing from parsed table.")

    answer = f"{percentage(part_2011, total)}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()