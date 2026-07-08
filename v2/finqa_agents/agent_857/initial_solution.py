import argparse
import re

# The scenario description and table as provided (truncated to the part that contains the table for easier parsing)
SCENARIO_TABLE = """
|north america|2001 $ 912 million|% (  % ) of revenue 25% ( 25 % )|2000 $ 844 million|% (  % ) of revenue 25% ( 25 % )|% (  % ) change 8% ( 8 % )|
|-|-|-|-|-|-|
|south america|$ 522 million|30% ( 30 % )|$ 416 million|36% ( 36 % )|25% ( 25 % )|
|caribbean*|$ 457 million|25% ( 25 % )|$ 226 million|21% ( 21 % )|102% ( 102 % )|
|europe/africa|$ 310 million|22% ( 22 % )|$ 371 million|29% ( 29 % )|( 16% ( 16 % ) )|
|asia|$ 101 million|15% ( 15 % )|$ 138 million|22% ( 22 % )|( 27% ( 27 % ) )|
"""


def extract_north_america_gross_and_margin(table_str: str):
    """Parse the markdown table row for north america and return gross_margin (float) and margin_percent (float)."""
    for line in table_str.splitlines():
        # target the row that starts with a table delimiter followed by 'north america'
        if line.lower().startswith("|north america"):
            # split by '|' while preserving empty first element, then strip spaces
            cells = [c.strip() for c in line.split("|")[1:-1]]  # ignore first empty and last empty due to leading/trailing |
            # Expected pattern after stripping:
            # cells[0] = 'north america'
            # cells[1] = '2001 $ 912 million'
            # cells[2] = '% (  % ) of revenue 25% ( 25 % )'
            gross_text = cells[1]
            percent_text = cells[2]
            # Extract the first number (could contain commas) from gross_text
            gross_match = re.search(r"(\d[\d,]*)", gross_text)
            if not gross_match:
                raise ValueError("Could not parse gross margin amount.")
            gross_margin = float(gross_match.group(1).replace(",", ""))

            # Extract percentage number from percent_text (the first number before the '%' symbol)
            percent_match = re.search(r"(\d+(?:\.\d*)?)\s*%", percent_text)
            if not percent_match:
                raise ValueError("Could not parse margin percent.")
            margin_percent = float(percent_match.group(1))
            return gross_margin, margin_percent
    raise ValueError("North America row not found in the provided table.")


def compute_revenue_from_margin(gross_margin: float, margin_percent: float) -> float:
    """Revenue = gross_margin / (margin_percent / 100)."""
    if margin_percent == 0:
        raise ZeroDivisionError("Margin percent cannot be zero.")
    return gross_margin / (margin_percent / 100.0)


def main():
    parser = argparse.ArgumentParser(description="Compute 2001 North American revenues in millions from the provided scenario table.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    gross_margin, margin_percent = extract_north_america_gross_and_margin(SCENARIO_TABLE)
    revenue_millions = compute_revenue_from_margin(gross_margin, margin_percent)

    # The expected answer is an integer, but we round to the nearest whole number for safety.
    answer = str(int(round(revenue_millions)))

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()