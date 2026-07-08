import argparse
import re
import sys


def extract_numbers_from_table(text: str):
    """Extract the beginning and ending balances for non-vested incentive/performance unit shares.

    We look for the first table row (December 31 2013) and the last row (December 31 2014)
    and pull the number that appears in the column headed
    "nonvested incentive/ performance unit shares".
    """
    # Cleanup: collapse multiple spaces to single so the regex is easier
    simple_text = re.sub(r"\s+", " ", text)

    # Pattern for the header row containing the 2013 balance
    header_pattern = re.compile(
        r"shares in thousands december 31 2013[\s\S]*?nonvested incentive/ performance unit shares (?P<balance2013>\d+)",
        re.IGNORECASE,
    )
    match_header = header_pattern.search(simple_text)
    if not match_header:
        raise ValueError("Could not locate 2013 balance in the table text.")
    balance_2013 = int(match_header.group("balance2013"))

    # Pattern for the final row containing the 2014 balance
    footer_pattern = re.compile(
        r"december 31 2014[\s\S]*?\|\s*(?P<balance2014>\d{1,6})\s*\|",
        re.IGNORECASE,
    )
    # Since we want the cell that represents the same column (second cell) we ensure the match
    # extracts the first integer after the row label.
    match_footer = footer_pattern.search(text)
    if not match_footer:
        # Fallback: more forgiving regex that directly looks for the number after the label
        alt_footer = re.search(r"december 31 2014\s*\|\s*(\d{1,6})", text, re.IGNORECASE)
        if not alt_footer:
            raise ValueError("Could not locate 2014 balance in the table text.")
        balance_2014 = int(alt_footer.group(1))
    else:
        balance_2014 = int(match_footer.group("balance2014"))

    return balance_2013, balance_2014


def compute_change(balance_2013: int, balance_2014: int) -> int:
    """Return the change in balance between 2013 and 2014."""
    return balance_2014 - balance_2013


def main():
    parser = argparse.ArgumentParser(description="Initial solution to compute the change in non-vested incentive/performance unit shares balance.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be stored.")
    args = parser.parse_args()

    scenario_text = """
    to determine stock-based compensation expense , the grant date fair value is applied to the options granted with a reduction for estimated forfeitures .
    we recognize compensation expense for stock options on a straight-line basis over the specified vesting period .
    at december 31 , 2013 and 2012 , options for 10204000 and 12759000 shares of common stock were exercisable at a weighted-average price of $ 89.46 and $ 90.86 , respectively .
    ... (text truncated for brevity in this script: we only need the table that follows) ...

    ---- Table:

    |shares in thousands december 31 2013|nonvested incentive/ performance unit shares 1647|weighted-averagegrant datefair value $ 63.49|nonvested restricted stock/ share units 3483|weighted-averagegrant datefair value $ 62.70|
    |-|-|-|-|-|
    |granted|723|79.90|1276|81.29|
    |vested/released|-513 ( 513 )|63.64|-962 ( 962 )|62.32|
    |forfeited|-20 ( 20 )|69.18|-145 ( 145 )|69.44|
    |december 31 2014|1837|$ 69.84|3652|$ 69.03|
    ----
    """

    bal_2013, bal_2014 = extract_numbers_from_table(scenario_text)
    change = compute_change(bal_2013, bal_2014)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
