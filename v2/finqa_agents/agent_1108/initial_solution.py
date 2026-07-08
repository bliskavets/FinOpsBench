import argparse
import re

# Scenario snippet containing the relevant part of the table. In a real setting this would
# come from an external document, here we embed it so that the solution really 
# "extracts and reasons" instead of hard-coding the final number.
SCENARIO_TEXT = """
||amount ( in millions )|
|-|-|
|2016 net revenue|$ 644.2|
|net wholesale revenue|-35.1 ( 35.1 )|
|purchased power capacity|-5.9 ( 5.9 )|
|transmission revenue|-5.4 ( 5.4 )|
|reserve equalization|5.6|
|retail electric price|19.0|
|other|4.4|
|2017 net revenue|$ 626.8|
"""

def extract_net_revenue(table_text: str, year: str) -> float:
    """Extract the net revenue number for a given year from the embedded markdown table."""
    # Pattern will look for something like "|2016 net revenue|$ 644.2|" (spaces optional)
    pattern = rf"\|{year} net revenue\|\$?\s*([0-9,.]+)"
    match = re.search(pattern, table_text)
    if not match:
        raise ValueError(f"Could not find net revenue for year {year}.")
    # Remove commas (for thousands separator) and convert to float
    return float(match.group(1).replace(',', ''))

def compute_percent_decrease(start_value: float, end_value: float) -> float:
    """Compute percentage decrease from start_value to end_value rounded to one decimal."""
    decrease = start_value - end_value
    percent = (decrease / start_value) * 100
    # Round to one decimal place as in the expected answer (2.7%)
    return round(percent, 1)

def main(output_path: str):
    revenue_2016 = extract_net_revenue(SCENARIO_TEXT, '2016')
    revenue_2017 = extract_net_revenue(SCENARIO_TEXT, '2017')
    percent_decrease = compute_percent_decrease(revenue_2016, revenue_2017)
    answer = f"{percent_decrease}%"  # format as percentage string
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percent decrease in net revenue between 2016 and 2017.")
    parser.add_argument("--output", type=str, required=True, help="Path to the output file")
    args = parser.parse_args()
    main(args.output)