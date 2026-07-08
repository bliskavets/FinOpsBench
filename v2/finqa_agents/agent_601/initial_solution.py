import argparse
import re

SCENARIO_TEXT = """
|non-vested performance awards at beginning of year|509|$ 59.36|
|granted|180|77.33|
|vested|-306 ( 306 )|58.94|
|cancellations|-2 ( 2 )|69.23|
|non-vested performance awards at end of year|381|68.13|
"""

def extract_number(pattern: str, text: str) -> int:
    """Extract the integer value that appears in the second column of the markdown table
    row that matches the provided pattern.
    """
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find pattern: {pattern}")
    raw_number = match.group(1)
    # Remove everything except digits and minus sign
    clean_number = re.sub(r"[^0-9-]", "", raw_number)
    if clean_number == "":
        raise ValueError(f"No numeric value found for pattern: {pattern}")
    return int(clean_number)


def compute_percentage_change(start: int, end: int) -> float:
    """Compute percentage change from start to end, rounded to one decimal place."""
    change = (end - start) / start * 100.0
    return round(change, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in non-vested performance awards from 2012 to 2013.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # Patterns to locate the relevant numbers
    begin_pattern = r"\|non-vested performance awards at beginning of year\|\s*([^)\|]+)\|"
    end_pattern = r"\|non-vested performance awards at end of year\|\s*([^)\|]+)\|"

    begin_value = extract_number(begin_pattern, SCENARIO_TEXT)
    end_value = extract_number(end_pattern, SCENARIO_TEXT)

    pct_change = compute_percentage_change(begin_value, end_value)
    answer = f"{pct_change}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()
