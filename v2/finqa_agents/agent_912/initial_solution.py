import argparse
import re
from decimal import Decimal, ROUND_HALF_UP

# The raw scenario text including the small table that appears in the note
SCENARIO_TEXT = """
skyworks solutions , inc .
notes to consolidated financial statements 2014 ( continued ) maintained a valuation allowance of $ 47.0 million .
[...cut for brevity in this snippet...]
----
Table:

||unrecognized tax benefits|
|-|-|
|balance at september 30 2011|$ 32136|
|increases based on positions related to prior years|9004|
|increases based on positions related to current year|11265|
|decreases relating to settlements with taxing authorities|2014|
|decreases relating to lapses of applicable statutes of limitations|-25 ( 25 )|
|balance at september 28 2012|$ 52380|
----

page 114 annual report .
"""

def extract_amount(label: str) -> Decimal:
    """Extract the first numeric amount that appears on the line which contains
    the provided label (case‐insensitive). Returns the amount as Decimal."""
    pattern = re.compile(rf"{label}.*?([\d,]+)", re.IGNORECASE)
    match = pattern.search(SCENARIO_TEXT)
    if not match:
        raise ValueError(f"Could not find amount for label '{label}'.")
    # Remove commas and convert to Decimal
    raw_num = match.group(1).replace(",", "")
    return Decimal(raw_num)

def calculate_percentage_change(old: Decimal, new: Decimal) -> str:
    """Return the percentage change from old to new as a string like '63%'."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    change = (new - old) / old * Decimal(100)
    # We round to nearest whole number using standard half-up rule as is customary in
    # public financial reporting disclosures.
    rounded = change.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    return f"{int(rounded)}%"

def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in gross unrecognized tax benefits for 2012.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # Extract the opening and closing balances
    balance_2011 = extract_amount("balance at september 30 2011")
    balance_2012 = extract_amount("balance at september 28 2012")

    answer = calculate_percentage_change(balance_2011, balance_2012)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
