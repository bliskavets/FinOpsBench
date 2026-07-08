import re
import argparse

scenario_text = """
changes in our performance retention awards during 2009 were as follows : shares ( thous. ) weighted-average grant-date fair value .

----
Table:

||shares ( thous. )|weighted-averagegrant-date fair value|
|-|-|-|
|nonvested at january 1 2009|873|$ 50.70|
|granted|449|47.28|
|vested|-240 ( 240 )|43.23|
|forfeited|-22 ( 22 )|53.86|
|nonvested at december 31 2009|1060|$ 50.88|
----

at december 31 , 2009 , there was $ 22 million of total unrecognized compensation expense related to nonvested performance retention awards , which is expected to be recognized over a weighted-average period of 1.3 years .
"""

def extract_unrecognized_compensation(text: str) -> float:
    """Extract total unrecognized compensation expense in dollars from the narrative."""
    # look for patterns like "$ 22 million" or "$22 million"
    m = re.search(r"\$\s*([\d,.]+)\s*million", text, re.IGNORECASE)
    if not m:
        raise ValueError("Could not find unrecognized compensation amount in narrative.")
    amount_millions = float(m.group(1).replace(',', ''))
    return amount_millions * 1_000_000  # convert to dollars


def extract_nonvested_shares(text: str) -> int:
    """Extract the number of nonvested shares (at December 31, 2009) from the markdown table.
    The table expresses the value in thousands of shares, so convert to absolute shares."""
    # Find the table row that contains "nonvested at december 31 2009"
    pattern = re.compile(r"nonvested at december 31 2009\|([^|]+)\|", re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not find nonvested shares row in table.")
    shares_thous_str = m.group(1).strip()
    # Remove any parentheses, spaces, commas
    shares_thous_str = re.sub(r"[(),]", "", shares_thous_str)
    shares_thous = float(shares_thous_str)
    return int(shares_thous * 1_000)  # convert thousands to individual shares


def compute_remaining_expense_per_share(total_unrec_comp: float, nonvested_shares: int) -> float:
    """Compute the remaining compensation expense per share."""
    return total_unrec_comp / nonvested_shares


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer string")
    args = parser.parse_args()

    total_unrec_comp = extract_unrecognized_compensation(scenario_text)
    nonvested_shares = extract_nonvested_shares(scenario_text)

    per_share = compute_remaining_expense_per_share(total_unrec_comp, nonvested_shares)

    # Round to two decimals as seen in financial reporting
    answer = f"{per_share:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()