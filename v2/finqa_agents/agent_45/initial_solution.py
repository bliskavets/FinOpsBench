import argparse
import re

# Scenario Table as provided in the description (only the part we need)
TABLE_STR = """
|cash and short-term investments|$ 197.7|
|developed product technology ( cialis ) 1|1659.9|
|tax benefit of net operating losses|404.1|
|goodwill|646.7|
|long-term debt assumed|-275.6 ( 275.6 )|
|deferred taxes|-583.5 ( 583.5 )|
|other assets and liabilities 2014 net|-32.1 ( 32.1 )|
|acquired in-process research and development|303.5|
|total purchase price|$ 2320.7|
"""


def extract_numeric(value_str: str) -> float:
    """Extract the first occurring numeric value (possibly signed/with decimal) from a string."""
    match = re.search(r"-?\d+[\.,]?\d*", value_str.replace(",", ""))
    if not match:
        raise ValueError(f"No numeric value found in '{value_str}'")
    # Replace comma with dot if comma used as decimal separator, remove thousands separators
    num_str = match.group(0).replace(",", "")
    return float(num_str)


def parse_table(table: str):
    goodwill_val, total_purchase_price_val = None, None
    for raw_line in table.strip().split("\n"):
        line = raw_line.strip()
        if not line or not line.startswith("|"):
            continue
        # Split by '|' and ignore empty first and last caused by leading/trailing '|'
        parts = [p.strip() for p in line.split('|') if p.strip()]
        if len(parts) < 2:
            continue
        key, value = parts[0].lower(), parts[1]
        if "goodwill" == key:
            goodwill_val = extract_numeric(value)
        elif "total purchase price" == key:
            total_purchase_price_val = extract_numeric(value)
    if goodwill_val is None or total_purchase_price_val is None:
        raise ValueError("Could not find required values in the table.")
    return goodwill_val, total_purchase_price_val


def compute_percentage(goodwill: float, total: float) -> float:
    return round(goodwill / total * 100, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of goodwill to total purchase price.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    goodwill, total_purchase_price = parse_table(TABLE_STR)
    percentage = compute_percentage(goodwill, total_purchase_price)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(percentage))


if __name__ == "__main__":
    main()