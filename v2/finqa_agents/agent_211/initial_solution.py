import re
import argparse
import sys


def extract_high_price(text: str) -> float:
    """Extract the high price for quarter ended December 31, 2006."""
    # Look for the table row mentioning quarter ended december 31 followed by a dollar amount
    # Example segment: "quarter ended december 31|$ 38.74|$ 35.21"
    pattern = re.compile(r"quarter\s+ended\s+december\s+31[^\d$]*\$?\s*([0-9]+\.[0-9]{2})", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find high price for quarter ended December 31, 2006.")
    return float(match.group(1))


def extract_closing_price(text: str) -> float:
    """Extract the closing price on February 22, 2007."""
    # Example sentence: "on february 22 , 2007 , the closing price of our class a common stock was $ 40.38 per share"
    pattern = re.compile(r"february\s+22\s*,\s*2007[^$\d]*\$?\s*([0-9]+\.[0-9]{2})", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find closing price for February 22, 2007.")
    return float(match.group(1))


def compute_growth_rate(initial_price: float, final_price: float) -> float:
    """Compute percentage growth rate rounded to one decimal place."""
    growth = (final_price - initial_price) / initial_price * 100
    return round(growth, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute growth rate between two share prices.")
    parser.add_argument("--output", required=True, help="Path to output file.")
    args = parser.parse_args()

    # Scenario description containing the text and table (normally this would be provided externally)
    scenario_text = """
part ii item 5 .
market for registrant 2019s common equity , related stockholder matters and issuer purchases of equity securities the following table presents reported quarterly high and low per share sale prices of our class a common stock on the new york stock exchange ( nyse ) for the years 2006 and 2005. .

----
Table:

|2006|high|low|
|-|-|-|
|quarter ended march 31|$ 32.68|$ 26.66|
|quarter ended june 30|35.75|27.35|
|quarter ended september 30|36.92|29.98|
|quarter ended december 31|38.74|35.21|
|2005|high|low|
|quarter ended march 31|$ 19.28|$ 17.30|
|quarter ended june 30|21.16|16.28|
|quarter ended september 30|25.20|20.70|
|quarter ended december 31|28.33|22.73|
----

on february 22 , 2007 , the closing price of our class a common stock was $ 40.38 per share as reported on the nyse .
    """

    try:
        high_price_dec31_2006 = extract_high_price(scenario_text)
        closing_price_feb22_2007 = extract_closing_price(scenario_text)
        growth_rate = compute_growth_rate(high_price_dec31_2006, closing_price_feb22_2007)
        answer = f"{growth_rate}%"
    except ValueError as e:
        answer = f"Error: {str(e)}"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()