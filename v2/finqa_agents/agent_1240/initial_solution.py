import argparse, re, textwrap, json, sys, os

def extract_value(label: str, table_text: str) -> float:
    """Extract a numeric value from a markdown like table row matching the label."""
    # build regex like: |goodwill|61.0|
    pattern = rf"\|\s*{re.escape(label)}\s*\|\s*\$?\s*([\d\.]+)"
    match = re.search(pattern, table_text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Label '{label}' not found in table")
    return float(match.group(1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario snippet containing the markdown style table (trimmed for the essential rows)
    scenario_table = textwrap.dedent(
        """
        |current assets|$ 23.1|
        |property plant and equipment|4.5|
        |intangible assets subject to amortization:||
        |core technology ( 30 year useful life )|3.6|
        |developed technology ( 30 year useful life )|103.9|
        |other assets|14.4|
        |goodwill|61.0|
        |total assets acquired|210.5|
        |current liabilities|14.1|
        |deferred taxes|43.3|
        |total liabilities assumed|57.4|
        |net assets acquired|$ 153.1|
        """
    )

    goodwill = extract_value("goodwill", scenario_table)
    net_assets = extract_value("net assets acquired", scenario_table)

    percentage = round(goodwill / net_assets * 100, 1)  # one decimal as per expected answer
    answer = f"{percentage}%"

    # write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
