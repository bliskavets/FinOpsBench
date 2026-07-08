import argparse
import re

SCENARIO = r"""
page 59 of 94 notes to consolidated financial statements ball corporation and subsidiaries 13 .
......
|( $ in millions )|2007|2006|2005|
|-|-|-|-|
|interest costs before refinancing costs|$ 155.8|$ 142.5|$ 102.4|
|debt refinancing costs|2013|2013|19.3|
|total interest costs|155.8|142.5|121.7|
|amounts capitalized|-6.4 ( 6.4 )|-8.1 ( 8.1 )|-5.3 ( 5.3 )|
|interest expense|$ 149.4|$ 134.4|$ 116.4|
|interest paid during the year ( a )|$ 153.9|$ 125.4|$ 138.5|
"""


def extract_interest_expenses(text: str):
    """Extract interest expense for 2005 and 2006 from the markdown table in the scenario."""
    # Find the table row that contains "interest expense"
    for line in text.splitlines():
        if "interest expense" in line.lower() and "|" in line:
            # Split by pipe and remove any empty pieces
            parts = [p.strip() for p in line.split("|") if p.strip() != ""]
            # Expected layout after stripping empties:
            # 0: label, 1: 2007 value, 2: 2006 value, 3: 2005 value
            if len(parts) >= 4:
                def to_float(s):
                    # remove any non digit / dot / minus characters
                    cleaned = re.sub(r"[^0-9.-]", "", s)
                    return float(cleaned) if cleaned else 0.0

                val_2006 = to_float(parts[2])
                val_2005 = to_float(parts[3])
                return val_2005, val_2006
    raise ValueError("Interest expense row not found or malformed.")


def calculate_percentage_change(old: float, new: float) -> float:
    """Calculate percentage change from old to new value."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute percentage change.")
    return (new - old) / old * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    val_2005, val_2006 = extract_interest_expenses(SCENARIO)
    pct_change = calculate_percentage_change(val_2005, val_2006)
    # Round to one decimal place as in the expected answer format
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
