import argparse
import re

data_table = """|2003 net revenue|$ 998.7|
|deferred fuel cost revisions|-16.9 ( 16.9 )|
|other|-3.4 ( 3.4 )|
|2004 net revenue|$ 978.4|"""


def extract_value(pattern: str, text: str) -> float:
    """Extract a float value that follows the given pattern inside the table text."""
    # Look for the row that starts with the pattern (e.g. "2003 net revenue")
    for line in text.splitlines():
        if line.startswith(f"|{pattern}"):
            # The value will be after the pipe and may contain a dollar sign
            # Example line: |2003 net revenue|$ 998.7|
            cells = line.strip().split("|")
            if len(cells) >= 3:
                raw_number = cells[2].strip().lstrip("$").strip()
                try:
                    return float(raw_number)
                except ValueError:
                    # The cell might contain additional text (like parentheses). Extract the first number.
                    match = re.search(r"-?\d+\.\d+", raw_number)
                    if match:
                        return float(match.group())
    raise ValueError(f"Pattern '{pattern}' not found in the table.")


def compute_net_change(table_text: str) -> float:
    """Compute 2004 net revenue minus 2003 net revenue."""
    revenue_2003 = extract_value("2003 net revenue", table_text)
    revenue_2004 = extract_value("2004 net revenue", table_text)
    return round(revenue_2004 - revenue_2003, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    net_change = compute_net_change(data_table)
    # Format with one decimal place, keeping the minus sign if present.
    answer = f"{net_change:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
