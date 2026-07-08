import argparse
import re
import sys

SCENARIO_TABLE = """
|2006 net revenue|$ 192.2|
|fuel recovery|42.6|
|volume/weather|25.6|
|rider revenue|8.5|
|net wholesale revenue|-41.2 ( 41.2 )|
|other|3.3|
|2007 net revenue|$ 231.0|
"""


def parse_amount(raw: str) -> float:
    """Convert a textual amount that may include $, commas, parentheses for negatives, etc. to float."""
    raw_clean = raw.strip()
    # Handle values like "-41.2 ( 41.2 )" – take the first numeric part which represents the amount.
    # Also handle parenthesis negative format, e.g., "(41.2)".

    # If there is space separated numbers, pick the first token that contains a digit and possibly minus/parentheses
    parts = [p for p in re.split(r"[\s,]+", raw_clean) if re.search(r"[0-9]", p)]
    if not parts:
        raise ValueError(f"Cannot parse amount from '{raw}'")
    token = parts[0]

    # Remove $ and commas
    token = token.replace("$", "").replace(",", "")

    # Parentheses indicate negative in accounting
    negative = False
    if token.startswith("(") and token.endswith(")"):
        negative = True
        token = token[1:-1]

    # Also handle explicit leading minus sign
    if token.startswith("-"):
        negative = True
        token = token[1:]

    try:
        value = float(token)
    except ValueError:
        raise ValueError(f"Failed to convert '{raw}' to float")

    return -value if negative else value


def extract_values(table_text: str):
    """Extract required financial values from the markdown-like table text."""
    # Regex to match rows like |Label|Amount|
    pattern = re.compile(r"\|([^|]+?)\|([^|]+?)\|")
    data = {}
    for match in pattern.finditer(table_text):
        label = match.group(1).strip().lower()
        amount_raw = match.group(2).strip()
        data[label] = parse_amount(amount_raw)
    return data


def compute_percentage_change(data: dict) -> str:
    """Compute the percentage of net change attributable to fuel recovery."""
    required_keys = ["2006 net revenue", "2007 net revenue", "fuel recovery"]
    for k in required_keys:
        if k not in data:
            raise KeyError(f"Required key '{k}' not found in data")

    net_change = data["2007 net revenue"] - data["2006 net revenue"]
    if net_change == 0:
        raise ZeroDivisionError("Net change in revenue is zero, cannot compute percentage")

    percent = (data["fuel recovery"] / net_change) * 100
    # Round to nearest whole percent as in the sample answer
    percent_rounded = round(percent)
    return f"{percent_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file for the answer")
    args = parser.parse_args()

    data = extract_values(SCENARIO_TABLE)
    answer = compute_percentage_change(data)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
