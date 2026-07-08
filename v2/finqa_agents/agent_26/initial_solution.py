import argparse
import re
from decimal import Decimal, ROUND_HALF_UP

# Scenario table as given in the prompt (kept exactly to avoid hard-coding the numbers)
TABLE_DATA = """
|( dollars in billions )|2008 amount|2008 percent of total conduit assets|2008 amount|percent of total conduit assets|
|-|-|-|-|-|
|united states|$ 11.09|46% ( 46 % )|$ 12.14|42% ( 42 % )|
|australia|4.30|17|6.10|21|
|great britain|1.97|8|2.93|10|
|spain|1.71|7|1.90|7|
|italy|1.66|7|1.86|7|
|portugal|0.62|3|0.70|2|
|germany|0.57|3|0.70|2|
|netherlands|0.40|2|0.55|2|
|belgium|0.29|1|0.31|1|
|greece|0.27|1|0.31|1|
|other|1.01|5|1.26|5|
|total conduit assets|$ 23.89|100% ( 100 % )|$ 28.76|100% ( 100 % )|
"""


def extract_amounts(table_text):
    """Return 2008 and 2007 total conduit assets as Decimals"""
    # Locate the line that starts with |total conduit assets|
    pattern = re.compile(r"\|total conduit assets\|([^|]+)\|[^|]*\|([^|]+)\|", re.IGNORECASE)
    match = pattern.search(table_text)
    if not match:
        raise ValueError("Total conduit assets row not found in the table.")

    amt_2008_raw, amt_2007_raw = match.group(1).strip(), match.group(2).strip()

    # Clean the dollar signs, commas, and spaces
    def clean(amount_str):
        amount_str = amount_str.replace("$", "").replace(",", "").strip()
        return Decimal(amount_str)

    amt_2008 = clean(amt_2008_raw)
    amt_2007 = clean(amt_2007_raw)
    return amt_2008, amt_2007


def calculate_percentage_change(new, old):
    change = (new - old) / old * Decimal(100)
    # Round to one decimal place using bankers rounding to be consistent with typical financial rounding
    return change.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    amt_2008, amt_2007 = extract_amounts(TABLE_DATA)
    pct_change = calculate_percentage_change(amt_2008, amt_2007)

    answer = f"{pct_change}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
