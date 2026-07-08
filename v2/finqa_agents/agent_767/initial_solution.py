import argparse
import re
import json

def extract_shares(scenario: str, month_keyword: str) -> int:
    """Find the number in the column `total shares purchased ( a )` for the given month_keyword."""
    # Build a regex that looks for a table row starting with |<month_keyword>
    pattern = rf"\|\s*{month_keyword}[^|]*\|\s*(\d+)\s*\|"
    match = re.search(pattern, scenario, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find shares for {month_keyword}")
    return int(match.group(1))


def extract_total_shares(scenario: str) -> int:
    """Extract the total shares value from the row that starts with |total|"""
    pattern = r"\|\s*total\s*\|\s*(\d+)\s*\|"
    match = re.search(pattern, scenario, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find total shares row")
    return int(match.group(1))


def calculate_percentage(part: int, whole: int) -> float:
    return round(part / whole * 100, 1)  # one decimal place as in sample answer 56.2%


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    # The scenario description including the table (truncated to the relevant part for simplicity)
    scenario = """
    details of our repurchases of pnc common stock during the fourth quarter of 2018 are included in the following table : in thousands , except per share data 2018 period total shares purchased ( a ) average price paid per share total shares purchased as part of publicly announced programs ( b ) maximum number of shares that may yet be purchased under the programs ( b ) .

    |2018 period|total shares purchased ( a )|average price paid per share|total shares purchased as part of publicly announced programs ( b )|maximum number of shares that may yet be purchased under the programs ( b )|
    |-|-|-|-|-|
    |october 1 2013 31|1204|$ 128.43|1189|25663|
    |november 1 2013 30|1491|$ 133.79|1491|24172|
    |december 1 2013 31|3458|$ 119.43|3458|20714|
    |total|6153|$ 124.67|||"""

    december_shares = extract_shares(scenario, "december")
    total_shares = extract_total_shares(scenario)

    percent = calculate_percentage(december_shares, total_shares)
    answer = f"{percent}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()