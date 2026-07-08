import argparse, re, sys, json, textwrap

def extract_number(value_str: str) -> int:
    """Helper to convert strings like '$ 10657' or '35431' or '-7245 ( 7245 )' to int."""
    # remove $ , commas, parentheses etc.
    # First take first number (possibly preceded by -)
    match = re.search(r"-?\d[\d,]*", value_str)
    if not match:
        raise ValueError(f"No numeric value found in '{value_str}'")
    num_str = match.group(0).replace(",", "")
    return int(num_str)


def parse_table(table_str: str):
    rows = {}
    for line in table_str.strip().split("\n"):
        line=line.strip()
        if not line or line.startswith("|-"):
            continue
        # expect |key|value|
        parts = [p.strip() for p in line.split("|") if p.strip()]
        if len(parts) < 2:
            continue
        key = parts[0].lower()
        value = parts[1]
        rows[key] = extract_number(value)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    scenario_with_table = textwrap.dedent("""
    |total current assets|$ 10657|
    |-|-|
    |goodwill|35431|
    |customer-related intangible assets|16500|
    |trademark|3100|
    |property and equipment|19132|
    |other long-term assets|13101|
    |total assets acquired|97921|
    |current liabilities|-7245 ( 7245 )|
    |notes payable|-8227 ( 8227 )|
    |deferred income taxes and other long-term liabilities|-7449 ( 7449 )|
    |total liabilities assumed|-22921 ( 22921 )|
    |net assets acquired|$ 75000|
    """)

    rows = parse_table(scenario_with_table)

    try:
        goodwill = rows["goodwill"]
        total_assets = rows["total assets acquired"]
    except KeyError as e:
        raise ValueError(f"Required row missing: {e}")

    percentage = round(goodwill / total_assets * 100)
    answer = f"{percentage}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()