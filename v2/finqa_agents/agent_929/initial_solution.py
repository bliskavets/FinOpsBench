import argparse
import re

SCENARIO_TEXT = """
the goldman sachs group , inc .
and subsidiaries management 2019s discussion and analysis equities .
includes client execution activities related to making markets in equity products and commissions and fees from executing and clearing institutional client transactions on major stock , options and futures exchanges worldwide , as well as otc transactions .
equities also includes our securities services business , which provides financing , securities lending and other prime brokerage services to institutional clients , including hedge funds , mutual funds , pension funds and foundations , and generates revenues primarily in the form of interest rate spreads or fees .
the table below presents the operating results of our institutional client services segment. .

----
Table:

|$ in millions|year ended december 2015|year ended december 2014|year ended december 2013|
|-|-|-|-|
|fixed income currency and commodities client execution|$ 7322|$ 8461|$ 8651|
|equities client execution1|3028|2079|2594|
|commissions and fees|3156|3153|3103|
|securities services|1645|1504|1373|
|total equities|7829|6736|7070|
|total net revenues|15151|15197|15721|
|operating expenses|13938|10880|11792|
|pre-tax earnings|$ 1213|$ 4317|$ 3929|
----
"""

def extract_amount(row_name: str, col_index: int) -> int:
    """Extract an integer amount from the markdown table for a given row name and column index
    (0-based after the row-title column).
    """
    # Build a regex that matches the row by its name (case-insensitive, allowing extra spaces)
    pattern = rf"\|\s*{re.escape(row_name)}\s*\|([^|]*)\|([^|]*)\|([^|]*)\|"
    match = re.search(pattern, SCENARIO_TEXT, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in the table.")
    # Get the desired column text, strip $, commas, spaces
    raw_value = match.group(col_index + 1)
    # Remove everything except digits
    cleaned = re.sub(r"[^0-9]", "", raw_value)
    if cleaned == "":
        raise ValueError(f"No numeric value found for row '{row_name}' column {col_index}.")
    return int(cleaned)

def compute_percentage() -> str:
    # Column index 1 corresponds to "year ended december 2014"
    ficc_2014 = extract_amount("fixed income currency and commodities client execution", 1)
    total_net_rev_2014 = extract_amount("total net revenues", 1)
    percentage = round((ficc_2014 / total_net_rev_2014) * 100)
    return f"{percentage}%"

def main(output_path: str):
    answer = compute_percentage()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required percentage from scenario table.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)