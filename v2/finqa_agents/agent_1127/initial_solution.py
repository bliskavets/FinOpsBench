import argparse
import re

def parse_currency(value_str: str) -> float:
    """Convert a string like '$ 6406' or '-8701 ( 8701 )' into a numeric value (float)."""
    # Remove dollar sign, commas, parentheses and extra spaces
    value_str = value_str.replace("$", "")
    # For cases like '-8701 ( 8701 )' or '(8701)' keep the first number sign
    # Extract first valid numeric pattern possibly with a minus sign
    match = re.search(r"-?\d+[\d,]*", value_str)
    if not match:
        raise ValueError(f"Could not parse currency from: {value_str}")
    num_str = match.group(0).replace(",", "")
    return float(num_str)


def compute_percentage(other_assets: float, total_price: float) -> float:
    """Return the percentage rounded to one decimal place."""
    return round(other_assets / total_price * 100, 1)


def main(output_path: str):
    # The table values extracted from the scenario description
    table = {
        "cash": "$ 6406",
        "accounts receivable": "2139",
        "amortizable intangibles": "8330",
        "goodwill": "29405",
        "deferred tax assets net": "3410",
        "other assets including investment in tradehelm": "1429",
        "accounts payable accrued expenses and deferred revenue": "-8701 ( 8701 )",
        "total purchase price": "$ 42418",
    }

    other_assets_val = parse_currency(table["other assets including investment in tradehelm"])
    total_price_val = parse_currency(table["total purchase price"])

    percentage = compute_percentage(other_assets_val, total_price_val)
    answer = f"{percentage}%"

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the requested percentage and save the answer.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)