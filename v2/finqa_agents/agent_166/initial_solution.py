import argparse
import re


def extract_balance(table_text: str, year: str) -> int:
    """Extract the balance at December 31 of the given year from the table text.

    Returns the value as an integer number of dollars.
    """
    # Build a regex that matches a line starting with the balance description for the year
    # Example line: "|balance at december 31 2008|$ 1177978|"
    pattern = rf"balance at december 31\s+{year}\s*\|\s*\$?\s*([\d,]+)"
    match = re.search(pattern, table_text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Balance for year {year} not found in table text.")
    # Remove commas and convert to int
    value_str = match.group(1).replace(",", "")
    return int(value_str)


def calculate_percentage_change(old: int, new: int) -> float:
    """Return percentage change from old to new."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute percentage change.")
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file path to write the answer")
    args = parser.parse_args()

    # The relevant part of the scenario table is embedded here for parsing.
    table_text = """
    |balance at december 31 2008|$ 1177978|
    |-|-|
    |net income|25120|
    |distributions|-42451 ( 42451 )|
    |conversion of class a units into common shares at redemption value|-90955 ( 90955 )|
    |adjustment to carry redeemable class a units at redemption value|167049|
    |other net|14887|
    |balance at december 31 2009|$ 1251628|
    """

    balance_2008 = extract_balance(table_text, "2008")
    balance_2009 = extract_balance(table_text, "2009")

    percent_change = calculate_percentage_change(balance_2008, balance_2009)

    # Format to one decimal place followed by % sign as in the expected answer.
    answer = f"{percent_change:.1f}%"

    # Write to output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
