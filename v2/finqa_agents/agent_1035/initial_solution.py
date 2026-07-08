import argparse
import re


def parse_table(table_text: str):
    """Parses a markdown like table and returns a mapping of item -> numeric value (float)."""
    pattern = re.compile(r"\|([^|]+?)\|\s*\$?\s*([\d,]+)\s*\|")
    data = {}
    for line in table_text.splitlines():
        match = pattern.search(line)
        if match:
            key = match.group(1).strip().lower()
            value = float(match.group(2).replace(',', ''))
            data[key] = value
    return data


def calculate_percentage(data):
    # keys we expect in lower-case form
    total_key = "total purchase consideration"
    stock_key = "visa inc . common stock"

    if total_key not in data or stock_key not in data:
        raise ValueError("Required keys not found in table data")

    total = data[total_key]
    stock = data[stock_key]
    if total == 0:
        raise ZeroDivisionError("Total purchase consideration is zero")
    percentage = stock / total * 100
    return percentage


def main(output_path: str):
    # The table extracted from the disclosure (markdown-like format)
    table_text = """
|visa inc . common stock|$ 17935|
|visa europe put option|346|
|liability under framework agreement|132|
|total purchase consideration|$ 18413|
"""

    data = parse_table(table_text)
    percentage = calculate_percentage(data)

    answer = f"{percentage:.1f}%"  # one decimal place as in the expected answer

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute portion of purchase consideration allocated to Visa Inc. common stock.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()
    main(args.output)