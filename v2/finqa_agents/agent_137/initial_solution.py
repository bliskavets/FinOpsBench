import argparse
import re

SCENARIO = r"""
management 2019s discussion and analysis 102 jpmorgan chase & co./2016 annual report derivative contracts in the normal course of business , the firm uses derivative instruments predominantly for market-making activities .
derivatives enable customers to manage exposures to fluctuations in interest rates , currencies and other markets .
...
----
Table:

|december 31 ( in millions )|2016|2015|
|-|-|-|
|interest rate|$ 28302|$ 26363|
|credit derivatives|1294|1423|
|foreign exchange|23271|17177|
|equity|4939|5529|
|commodity|6272|9185|
|total net of cash collateral|64078|59677|
|liquid securities and other cash collateral held against derivative receivables ( a )|-22705 ( 22705 )|-16580 ( 16580 )|
|total net of all collateral|$ 41373|$ 43097|
----
"""


def extract_values(table_text: str):
    """Extract the 2016 and 2015 numeric values for the 'foreign exchange' row."""
    # Find the line that starts with a vertical bar followed by 'foreign exchange'
    pattern = re.compile(r"^\|\s*foreign exchange\s*\|([^|]+)\|([^|]+)\|", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(table_text)
    if not match:
        raise ValueError("Could not find 'foreign exchange' row in the table text.")

    def _clean(num_str: str) -> float:
        # Remove dollar signs, commas, parentheses, and surrounding whitespace
        cleaned = re.sub(r"[,$()]", "", num_str).strip()
        return float(cleaned)

    val_2016 = _clean(match.group(1))
    val_2015 = _clean(match.group(2))
    return val_2016, val_2015


def compute_ratio(val_2016: float, val_2015: float) -> str:
    if val_2015 == 0:
        raise ZeroDivisionError("The 2015 value is zero; cannot compute ratio.")
    ratio = val_2016 / val_2015
    # Round to two decimal places as in the expected answer
    return f"{ratio:.2f}"


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of foreign exchange derivative receivables 2016/2015.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    val_2016, val_2015 = extract_values(SCENARIO)
    answer = compute_ratio(val_2016, val_2015)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()