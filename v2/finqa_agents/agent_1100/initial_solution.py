import argparse
import re

SCENARIO = """
part ii item 5 .
market for registrant 2019s common equity , related stockholder matters and issuer purchases of equity securities the following table presents reported quarterly high and low per share sale prices of our class a common stock on the new york stock exchange ( nyse ) for the years 2006, 2005 and 2004.

|2006|high|low|
|quarter ended march 31|$ 35.28|$ 28.30|
|quarter ended june 30|37.16|30.28|
|quarter ended september 30|40.05|32.70|
|quarter ended december 31|42.33|34.73|
|2005|high|low|
|quarter ended march 31|$ 19.28|$ 17.30|
|quarter ended june 30|21.16|16.28|
|quarter ended september 30|25.20|20.70|
|quarter ended december 31|28.33|22.73|
|2004|high|low|
|quarter ended march 31|$ 13.12|$ 9.89|
|quarter ended june 30|16.00|11.13|
|quarter ended september 30|15.85|13.10|
|quarter ended december 31|18.75|15.19|
"""

def extract_high_price(scenario: str, year: str, quarter_keyword: str = "september") -> float:
    """Extracts the *high* price for the specified year and quarter keyword (e.g. 'september')."""
    current_year = None
    for line in scenario.splitlines():
        line = line.strip().lower()
        # detect year headers of the form |2006|high|low|
        year_header = re.match(r"\|(20\d{2})\|high\|low\|", line)
        if year_header:
            current_year = year_header.group(1)
            continue
        # process quarter rows only when we are inside the desired year section
        if current_year == year and line.startswith("|quarter ended ") and quarter_keyword in line:
            # cells are delimited by '|'
            parts = [p.strip() for p in line.split('|') if p.strip()]
            if len(parts) >= 3:
                # parts[1] should be the high price column
                high_raw = parts[1]
                # remove currency symbols and commas
                high_value = float(re.sub(r"[^0-9.]+", "", high_raw))
                return high_value
    raise ValueError(f"Could not find high price for {year} {quarter_keyword}.")

def main(output_path: str):
    high_2005 = extract_high_price(SCENARIO, "2005", "september")
    high_2006 = extract_high_price(SCENARIO, "2006", "september")

    growth_rate = (high_2006 - high_2005) / high_2005 * 100
    # round to one decimal place like '59.0%'
    answer = f"{growth_rate:.1f}%"

    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)