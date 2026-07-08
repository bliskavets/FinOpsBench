import argparse
import re


def extract_shares_and_value(table_text: str):
    """Extracts the granted shares and fair value per share from the markdown table text.

    Returns (shares:int, fair_value:float)
    """
    # Look for the line that starts with a pipe followed by the word "granted"
    pattern = re.compile(r"\|\s*granted\s*\|\s*([0-9,]+)\s*\|\s*\$?\s*([0-9]*\.?[0-9]+)", re.IGNORECASE)
    m = pattern.search(table_text)
    if not m:
        raise ValueError("Could not find the 'granted' row in the table text")
    shares_raw, fair_value_raw = m.groups()
    shares = int(shares_raw.replace(",", ""))  # remove thousands separators if any
    fair_value = float(fair_value_raw)
    return shares, fair_value


def compute_total_value_in_millions(shares: int, fair_value: float) -> float:
    total_value = shares * fair_value  # in dollars
    return round(total_value / 1_000_000, 1)  # convert to millions and round to 1 decimal place


def main():
    parser = argparse.ArgumentParser(description="Compute total value of granted shares during 2015 in millions.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # The relevant excerpt containing the markdown table
    table_text = """
|performance share unit awards|year ended december 31 2015 shares|year ended december 31 2015 weighted- average grant date fair value|
|-|-|-|
|outstanding at january 1,|-|$ -|
|granted|10705|178.84|
|vested|-|-|
|forfeited|-|-|
|outstanding at december 31,|10705|178.84|
"""

    shares, fair_value = extract_shares_and_value(table_text)
    answer = compute_total_value_in_millions(shares, fair_value)

    # The expected answer format is a number (string) like "1.9"
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()