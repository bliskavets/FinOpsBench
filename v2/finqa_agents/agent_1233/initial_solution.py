import argparse
import re

SCENARIO_TABLE = """
||2018|2017|2016|
|-|-|-|-|
|intrinsic value|$ 9|$ 10|$ 18|
|exercise proceeds|7|11|15|
|income tax benefit realized|2|3|6|
"""


def extract_intrinsic_values(table_str: str):
    """Parse the markdown-like table and return a list of intrinsic values as floats."""
    # Find the line that starts with "|intrinsic value" (case insensitive just in case)
    pattern = re.compile(r"^\|\s*intrinsic value\s*\|([^\n]+)", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(table_str)
    if not match:
        raise ValueError("Intrinsic value row not found in the provided table.")

    # The matched group contains the pipe-separated year values, e.g. "$ 9|$ 10|$ 18|"
    row_remainder = match.group(1)

    # Remove the trailing pipe if present and split by pipe
    cells = [cell.strip() for cell in row_remainder.strip('|').split('|')]

    values = []
    for cell in cells:
        # Remove $ and commas and whitespace
        cleaned = re.sub(r"[^0-9.]+", "", cell)
        if cleaned:
            values.append(float(cleaned))
    return values


def main(output_path: str):
    values = extract_intrinsic_values(SCENARIO_TABLE)
    if not values:
        raise ValueError("No intrinsic values extracted.")
    lowest_value = min(values)

    # The correct answer should be returned exactly as required. In the original data it is an integer.
    # We'll format without any decimal if it's effectively an int.
    answer = str(int(lowest_value) if lowest_value.is_integer() else lowest_value)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for intrinsic value question.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    main(args.output)